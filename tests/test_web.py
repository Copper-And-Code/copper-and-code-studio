import glob
import os
from pathlib import Path
import subprocess
import urllib.request

import pytest

from copper_and_code_studio.build import web
from copper_and_code_studio.build.release import THIRD_PARTY_LICENSES
from copper_and_code_studio.cli import main
from copper_and_code_studio.core.model import Project

ROOT = Path(__file__).parents[1]
needs_web_runtime = pytest.mark.skipif(not (ROOT / "runtime/out-web/micropython.wasm").exists(), reason="browser runtime not built: runtime/build_web.sh")
CHROME = sorted(glob.glob(os.path.expanduser("~/.cache/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell")))


def project(name="Gioco <bello>"):
    result = Project(name)
    result.set_display_size(320, 240)
    result.add_widget(result.pages[0], "panel", {"x": 0, "y": 0, "width": 320, "height": 240, "bgColor": "#FF0000"}, name="sfondo")
    return result


@needs_web_runtime
def test_web_folder_has_the_page_runtime_and_game(tmp_path):
    folder = web.build_web(project(), tmp_path)
    assert folder.name == "Gioco-bello-web"
    names = {path.name for path in folder.iterdir()}
    assert {"index.html", "lms_web.js", "micropython.mjs", "micropython.wasm", "game", "licenses"} <= names
    assert {path.name for path in (folder / "licenses").iterdir()} == {path.name for path in THIRD_PARTY_LICENSES.iterdir()}
    page = (folder / "index.html").read_text(encoding="utf-8")
    assert '<html lang="en">' in page
    assert "<title>Gioco &lt;bello&gt;</title>" in page and 'width="320" height="240"' in page and "{" + "width}" not in page
    game = sorted(path.name for path in (folder / "game").iterdir())
    assert "main.mpy" in game and "display_driver.mpy" in game and "files.json" in game
    assert not list(tmp_path.glob(".*"))
    htaccess = (folder / ".htaccess").read_text(encoding="utf-8")
    assert "AddType application/wasm .wasm" in htaccess and "AddType text/javascript .js .mjs" in htaccess


@needs_web_runtime
def test_web_build_replaces_only_its_own_folder(tmp_path):
    folder = web.build_web(project(), tmp_path)
    (folder / "vecchio.txt").write_text("x", encoding="utf-8")
    assert not (web.build_web(project(), tmp_path) / "vecchio.txt").exists()
    other = tmp_path / "Altro-web"
    other.mkdir()
    with pytest.raises(ValueError, match="Altro-web"):
        web.build_web(project("Altro"), tmp_path)


@needs_web_runtime
def test_web_build_replaces_a_folder_written_under_the_old_name(tmp_path):
    old = tmp_path / f"{web.project_name(project())}-web"
    old.mkdir()
    (old / ".lvgl-mpy-studio-web").write_text("", encoding="utf-8")
    (old / "vecchio.txt").write_text("x", encoding="utf-8")
    folder = web.build_web(project(), tmp_path)
    assert folder == old and not (folder / "vecchio.txt").exists() and (folder / web.MARKER).exists()


def test_the_local_server_asks_nothing_of_the_network(tmp_path, monkeypatch):
    """Asked the name of 127.0.0.1, a Mac waited half a minute and wanted a permission from the person."""
    import socket
    from urllib.request import urlopen

    monkeypatch.setattr(socket, "getfqdn", lambda *arguments: pytest.fail("the name of the computer was asked"))
    (tmp_path / "index.html").write_text("here", encoding="utf-8")
    server, url = web.serve(tmp_path)
    try:
        assert urlopen(url, timeout=5).read() == b"here"
    finally:
        server.shutdown()
        server.server_close()


def test_web_build_without_runtime_says_how_to_get_it(tmp_path, monkeypatch):
    monkeypatch.setattr(web, "web_runtime", lambda: tmp_path / "missing")
    with pytest.raises(FileNotFoundError, match="build_web.sh"):
        web.build_web(project(), tmp_path)


def test_server_gives_webassembly_its_type(tmp_path):
    (tmp_path / "a.wasm").write_bytes(b"\0asm")
    (tmp_path / "b.mjs").write_text("export {}", encoding="utf-8")
    server, url = web.serve(tmp_path)
    try:
        with urllib.request.urlopen(url + "a.wasm") as response:
            assert response.headers["Content-Type"] == "application/wasm"
        with urllib.request.urlopen(url + "b.mjs") as response:
            assert response.headers["Content-Type"].startswith("text/javascript")
    finally:
        server.shutdown()


@needs_web_runtime
def test_cli_builds_the_web_version(tmp_path, capsys):
    path = tmp_path / "progetto.json"
    project("Cli").save(path)
    assert main(["build", str(path), "--web", "--output", str(tmp_path / "dist")]) == 0
    assert (tmp_path / "dist" / "Cli-web" / "index.html").exists()
    assert capsys.readouterr().out.strip().endswith("index.html")


@needs_web_runtime
@pytest.mark.skipif(not CHROME, reason="headless Chromium not available")
def test_game_draws_in_a_real_browser(tmp_path):
    from PySide6.QtGui import QImage

    folder = web.build_web(project(), tmp_path)
    server, url = web.serve(folder)
    try:
        shot = tmp_path / "shot.png"
        subprocess.run([CHROME[-1], "--no-sandbox", "--window-size=400,320", "--virtual-time-budget=8000", f"--screenshot={shot}", url], capture_output=True, timeout=120)
    finally:
        server.shutdown()
    image = QImage(str(shot))
    assert not image.isNull()
    red = sum(1 for x in range(0, image.width(), 4) for y in range(0, image.height(), 4) if image.pixelColor(x, y).red() > 200 and image.pixelColor(x, y).green() < 60)
    assert red > 500, "the canvas does not show the red background of the game"


def test_a_program_without_pages_builds_for_the_browser(tmp_path):
    import json

    from copper_and_code_studio.build.web import RUNTIME_FILES, build_program_web, web_runtime

    if not all((web_runtime() / name).exists() for name in RUNTIME_FILES):
        pytest.skip("browser runtime not built")
    folder = tmp_path / "prog"
    (folder / "lib").mkdir(parents=True)
    (folder / "main.py").write_text("print('hi')\n", encoding="utf-8")
    (folder / "lib" / "util.py").write_text("", encoding="utf-8")
    (folder / "__pycache__").mkdir()
    (folder / "__pycache__" / "x.pyc").write_bytes(b"x")
    target = build_program_web(folder / "main.py", tmp_path / "dist")
    assert target.name == "prog-web"
    assert json.loads((target / "flash" / "files.json").read_text()) == ["lib/util.py", "main.py"]
    assert sorted(path.name for path in (target / "system").iterdir()) == ["display_driver.py", "lms_sandbox.py", "lms_web_boot.py"]
    page = (target / "index.html").read_text(encoding="utf-8")
    assert 'data-width="1024" data-height="600"' in page and 'data-entry="main.py"' in page
    assert 'src="lms_program.js"' in page
    assert (target / "lms_program.js").exists() and (target / "micropython.wasm").exists()
    with pytest.raises(ValueError):  # a folder made elsewhere is not replaced
        (tmp_path / "dist" / "other-web").mkdir()
        (tmp_path / "other" ).mkdir()
        (tmp_path / "other" / "main.py").write_text("", encoding="utf-8")
        build_program_web(tmp_path / "other" / "main.py", tmp_path / "dist")


HOSTED_FRAME = """<!DOCTYPE html><html><body>
<canvas id="canvas" width="320" height="240"></canvas><div id="status"></div>
<script type="module">
window.addEventListener("message", async ({ data }) => {
    const blob = (text) => URL.createObjectURL(new Blob([text], { type: "text/javascript" }));
    window.lmsFiles = async (name) => {
        if (!(name in data.files)) throw new Error("no file " + name);
        return data.files[name];
    };
    window.lmsRuntime = { module: await import(blob(data.micropython)), wasm: data.wasm };
    await import(blob(data.loader));
}, { once: true });
</script></body></html>"""

HOST_PAGE = """<!DOCTYPE html><html><body>
<iframe id="game" sandbox="allow-scripts" width="340" height="300"></iframe>
<script type="module">
const bytes = async (name) => new Uint8Array(await (await fetch(name)).arrayBuffer());
const text = async (name) => (await fetch(name)).text();
const names = await (await fetch("game/files.json")).json();
const files = { "game/files.json": await bytes("game/files.json") };
for (const name of names) files["game/" + name] = await bytes("game/" + name);
const message = { files, micropython: await text("micropython.mjs"), wasm: await bytes("micropython.wasm"), loader: await text("lms_web.js") };
const frame = document.getElementById("game");
frame.addEventListener("load", () => frame.contentWindow.postMessage(message, "*"), { once: true });
frame.srcdoc = %s;
</script></body></html>"""


@needs_web_runtime
@pytest.mark.skipif(not CHROME, reason="headless Chromium not available")
def test_a_game_runs_in_a_sandboxed_frame_from_the_files_its_page_hands_over(tmp_path):
    import json

    sync_playwright = pytest.importorskip("playwright.sync_api").sync_playwright
    folder = web.build_web(project(), tmp_path)
    (folder / "host.html").write_text(HOST_PAGE % json.dumps(HOSTED_FRAME).replace("</", "<\\/"), encoding="utf-8")
    server, url = web.serve(folder)
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=CHROME[-1], headless=True, args=["--no-sandbox"])
            page = browser.new_page()
            errors = []
            page.on("console", lambda message: errors.append(message.text) if message.type == "error" else None)
            page.goto(url + "host.html")
            game = next(f for f in page.frames if f != page.main_frame)
            assert game.evaluate("origin") == "null"        # opaque: nothing of the page within reach
            game.wait_for_function("() => window.lms && window.lms.running", timeout=60000)
            page.wait_for_timeout(1500)
            shot = tmp_path / "shot.png"
            page.screenshot(path=str(shot))
            browser.close()
    finally:
        server.shutdown()
    from PySide6.QtGui import QImage

    image = QImage(str(shot))
    red = sum(1 for x in range(0, image.width(), 4) for y in range(0, image.height(), 4) if image.pixelColor(x, y).red() > 200 and image.pixelColor(x, y).green() < 60)
    assert red > 1000, f"the canvas does not show the red background of the game; errors: {errors}"
