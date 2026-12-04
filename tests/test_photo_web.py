"""The web server of examples/480x480/photo-frame (photo_web), run in CPython on localhost."""
import glob
import json
import os
import struct
import threading
import time
import urllib.error
import urllib.request
import zlib
from pathlib import Path

import pytest

from test_ftp_server_example import _without_sockets, micropython_os, micropython_time

PROJECT = Path(__file__).parents[1] / "examples" / "480x480" / "photo-frame" / "project.json"


def load_module():
    import types

    modules = {m["name"]: m["source"] for m in json.loads(PROJECT.read_text(encoding="utf-8"))["modules"]}
    module = types.ModuleType("photo_web_under_test")
    exec(compile(modules["photo_web"], "photo_web.py", "exec"), module.__dict__)
    module.time = micropython_time()
    module.os = micropython_os()
    return module


@pytest.fixture
def server(tmp_path):
    module = load_module()
    notes = []
    server = module.Server(folder=str(tmp_path / "photos"), pin="4821", port=0, language="it", note=notes.append)
    server.port = 0
    server.start()
    port = server._listener.getsockname()[1]
    running = True

    def serve():
        while running:
            server.poll(15)
            time.sleep(0.002)

    thread = threading.Thread(target=serve, daemon=True)
    thread.start()
    yield module, server, port, notes, tmp_path / "photos"
    running = False
    thread.join(2)
    server.stop()


def request(port, method, path, data=None, pin="4821"):
    headers = {"X-Pin": pin} if pin is not None else {}
    try:
        with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=data, method=method, headers=headers), timeout=10) as reply:
            return reply.status, reply.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()


def photo(module, value=0):
    return struct.pack("<BBHHHHH", 0x19, 0x12, 0, module.WIDTH, module.HEIGHT, module.WIDTH * 2, 0) + bytes([value]) * (module.WIDTH * module.HEIGHT * 2)


def test_the_page_is_open_and_the_rest_asks_the_pin(server):
    _module, _server, port, _notes, _folder = server
    status, page = request(port, "GET", "/", pin=None)
    assert status == 200 and b"<title>Photo Frame</title>" in page and b'LANG = "it"' in page and b"W = 480" in page
    assert request(port, "GET", "/list", pin=None)[0] == 403 and request(port, "GET", "/list", pin="0000")[0] == 403
    assert request(port, "GET", "/list?pin=4821", pin=None)[0] == 200   # the PIN of the QR code, in the address


def test_a_photo_is_written_whole_listed_and_deleted(server):
    module, served, port, notes, folder = server
    data = photo(module, 7)
    assert request(port, "PUT", "/photo/beach.bin", data) == (201, b'{"name": "beach.bin"}')
    assert (folder / "beach.bin").read_bytes() == data and not list(folder.glob("*.part"))
    assert served.count == 1 and notes == ["received beach.bin"]
    listed = json.loads(request(port, "GET", "/list")[1])
    assert listed["photos"] == [{"name": "beach.bin", "size": module.PHOTO_BYTES}] and listed["free"] > 0
    assert request(port, "PUT", "/photo/beach.bin", photo(module, 9))[0] == 201   # the same name replaces it
    assert (folder / "beach.bin").read_bytes() == photo(module, 9)
    assert request(port, "DELETE", "/photo/beach.bin")[0] == 200 and not (folder / "beach.bin").exists()
    assert request(port, "DELETE", "/photo/beach.bin")[0] == 404


def test_what_is_not_a_photo_of_the_display_is_refused(server):
    module, _served, port, _notes, folder = server
    assert request(port, "PUT", "/photo/small.bin", b"12345")[0] == 413
    wrong = bytearray(photo(module))
    wrong[4] = 0x40                                         # 320 wide
    assert request(port, "PUT", "/photo/wrong.bin", bytes(wrong))[0] == 400
    assert request(port, "PUT", "/photo/..%2F..%2Fboot.bin", photo(module))[0] == 201   # the name keeps letters and digits only
    assert sorted(p.name for p in folder.iterdir()) == ["2f2fboot.bin"]   # inside the folder, whatever the name
    assert request(port, "GET", "/nowhere")[0] == 404 and request(port, "POST", "/photo/x.bin")[0] == 405


def test_a_photo_cut_half_way_is_not_kept(server):
    import socket

    module, _served, port, _notes, folder = server
    with socket.create_connection(("127.0.0.1", port)) as link:
        link.sendall(b"PUT /photo/half.bin HTTP/1.0\r\nX-Pin: 4821\r\nContent-Length: %d\r\n\r\n" % module.PHOTO_BYTES + photo(module)[:100000])
        time.sleep(0.3)
    deadline = time.time() + 3
    while list(folder.glob("half*")) and time.time() < deadline:
        time.sleep(0.05)
    assert not list(folder.glob("half*"))


def test_safe_names():
    module = load_module()
    assert module.safe_name("Beach Day.bin") == "beachday.bin" and module.safe_name("IMG_2024-01.BIN") == "img_2024-01.bin"
    assert module.safe_name("../..") is None and module.safe_name("x" * 60 + ".bin") == "x" * 40 + ".bin"


def test_without_sockets_the_module_loads_and_the_server_does_not_start(tmp_path, monkeypatch):
    module = _without_sockets(monkeypatch, load_module)
    assert module.socket is None
    server = module.Server(folder=str(tmp_path / "photos"), pin="4821", port=0, language="en")
    with pytest.raises(OSError):
        server.start()
    assert server._listener is None


def test_size_takes_photos_of_the_display_of_a_wider_screen(server):
    module, _server, port, _notes, folder = server
    module.size(1024, 600)
    assert (module.WIDTH, module.HEIGHT, module.PHOTO_BYTES) == (1024, 600, 12 + 1024 * 600 * 2)
    status, page = request(port, "GET", "/", pin=None)
    assert status == 200 and b"W = 1024, H = 600" in page
    status, _body = request(port, "PUT", "/photo/wide.bin", photo(module, 7))
    assert status in (200, 201) and (folder / "wide.bin").stat().st_size == module.PHOTO_BYTES
    status, _body = request(port, "GET", "/list")
    assert json.loads(_body)["width"] == 1024


def test_the_photo_frame_at_1024x600_has_the_same_web_server():
    wide = Path(__file__).parents[1] / "examples" / "1024x600" / "photo-frame" / "project.json"
    sources = [{m["name"]: m["source"] for m in json.loads(path.read_text(encoding="utf-8"))["modules"]}["photo_web"]
               for path in (PROJECT, wide)]
    assert sources[0] == sources[1]


CHROME = sorted(glob.glob(os.path.expanduser("~/.cache/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell")))


def png(width, height, colour_of_row):
    """A PNG of `width` x `height` whose row y is all of colour_of_row(y), an (r, g, b)."""
    rows = b"".join(b"\0" + bytes(colour_of_row(y)) * width for y in range(height))
    chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


def colour_at(path, width, x, y):
    """'red', 'blue' or 'black' for the pixel x, y of a photo the page sent."""
    value = struct.unpack_from("<H", path.read_bytes(), 12 + (y * width + x) * 2)[0]
    red, blue = value >> 11, value & 31
    return "red" if red > 25 and blue < 6 else "blue" if blue > 25 and red < 6 else "black" if red < 3 and blue < 3 else hex(value)


@pytest.mark.skipif(not CHROME, reason="headless Chromium not available")
def test_the_page_frames_turns_and_sends_photos_in_a_browser(server):
    sync_playwright = pytest.importorskip("playwright.sync_api").sync_playwright
    module, _server, port, _notes, folder = server
    module.size(1024, 600)
    # Upright, 600 x 1000: red above, blue below. Filling the 1024 x 600 frame shows its middle.
    portrait = png(600, 1000, lambda y: (255, 0, 0) if y < 500 else (0, 0, 255))
    files = [{"name": name + ".png", "mimeType": "image/png", "buffer": portrait} for name in "abcde"]
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=CHROME[-1], headless=True, args=["--no-sandbox"])
        try:
            page = browser.new_page(viewport={"width": 400, "height": 800})
            page.goto(f"http://127.0.0.1:{port}/?pin=4821")
            page.set_input_files("#files", files)
            page.wait_for_selector("#editor.on")
            assert page.text_content("#count") == "Foto 1 di 5"
            page.click("#send")                        # a: as it comes, the middle of the photo
            page.wait_for_function("document.getElementById('count').textContent == 'Foto 2 di 5'")
            page.click("#right")                       # b: a quarter turn clockwise, red on the right
            page.click("#send")
            page.wait_for_function("document.getElementById('count').textContent == 'Foto 3 di 5'")
            box = page.locator("#frame").bounding_box()   # c: dragged down as far as it goes, its top
            page.mouse.move(box["x"] + box["width"] / 2, box["y"] + 10)
            page.mouse.down()
            page.mouse.move(box["x"] + box["width"] / 2, box["y"] + 700, steps=5)
            page.mouse.up()
            page.click("#send")
            page.wait_for_function("document.getElementById('count').textContent == 'Foto 4 di 5'")
            page.click("#rest")                        # d and e: as they come
            deadline = time.monotonic() + 20
            while time.monotonic() < deadline and len([p for p in folder.glob("*.bin") if p.stat().st_size == module.PHOTO_BYTES]) < 5:
                time.sleep(0.1)
            assert not page.is_visible("#editor")
        finally:
            browser.close()
    assert sorted(p.name for p in folder.glob("*.bin")) == ["a.bin", "b.bin", "c.bin", "d.bin", "e.bin"]
    at = lambda name, x, y: colour_at(folder / name, 1024, x, y)
    for name in ("a.bin", "d.bin", "e.bin"):
        assert (at(name, 512, 10), at(name, 512, 590)) == ("red", "blue")
    assert (at("b.bin", 10, 300), at("b.bin", 1013, 300)) == ("blue", "red")
    assert (at("c.bin", 512, 10), at("c.bin", 512, 590)) == ("red", "red")
