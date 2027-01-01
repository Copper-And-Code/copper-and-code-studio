import glob
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from copper_and_code_studio.build.web import serve
from copper_and_code_studio.gen.project_gen import generate_project
from tools.build_site import THIRD_PARTY_LICENSES, check_demos, check_internal_links, load_demos, translate_anchors

ROOT = Path(__file__).parents[1]
CHROME = sorted(glob.glob(os.path.expanduser("~/.cache/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell")))
needs_browser = pytest.mark.skipif(not CHROME or not (ROOT / "runtime/out-web/micropython.wasm").exists(), reason="browser runtime or headless Chromium not available")


def test_demo_metadata_is_valid_and_projects_generate(tmp_path):
    demos = load_demos(ROOT)
    assert {"fifteen", "bricks", "repeat", "eim-01"} <= {metadata["id"] for metadata, _project in demos}
    for metadata, project in demos:
        if metadata["kind"] == "program":  # no pages to generate: the program runs as it is
            assert project.entry.is_file() and (project.display.width, project.display.height) == (1024, 600)
            continue
        assert metadata["id"] == project.projectName.lower().replace(" ", "-") or metadata["id"] in {"eim-01", "meteo", "weather", "sysmon"}
        target = tmp_path / metadata["id"]
        generate_project(project, target)
        assert (target / "main.py").is_file()


def test_link_checker_rejects_missing_and_absolute_targets(tmp_path):
    (tmp_path / "index.html").write_text('<a href="missing/">Missing</a><img src="/absolute.png">', encoding="utf-8")
    with pytest.raises(RuntimeError) as error:
        check_internal_links(tmp_path)
    assert "missing/" in str(error.value) and "absolute path" in str(error.value)


def test_link_checker_rejects_missing_sections(tmp_path):
    (tmp_path / "other").mkdir()
    (tmp_path / "other/index.html").write_text('<h2 id="here">Here</h2>', encoding="utf-8")
    page = tmp_path / "index.html"
    page.write_text('<a id="top"></a><a href="#top">Top</a><a href="other/#here">Here</a>', encoding="utf-8")
    check_internal_links(tmp_path)
    page.write_text('<a href="#gone">Gone</a><a href="other/#away">Away</a>', encoding="utf-8")
    with pytest.raises(RuntimeError) as error:
        check_internal_links(tmp_path)
    assert "missing section #gone" in str(error.value) and "missing section other/#away" in str(error.value)


def test_demos_with_the_folder_of_the_build_or_without_a_licence_text_are_not_published(tmp_path):
    """build_site.py stops on them. The site had both up to 0.10.1."""
    game, licenses = tmp_path / "demos/orbit/game", tmp_path / "demos/licenses"
    game.mkdir(parents=True)
    shutil.copytree(THIRD_PARTY_LICENSES, licenses)
    with pytest.raises(RuntimeError, match="no .mpy file"):
        check_demos(tmp_path)
    (game / "main.mpy").write_bytes(b"M\x06\x00\x1f\x0emain.py")
    check_demos(tmp_path)
    for folder in ("/opt/devel/studio", "/home/someone", str(ROOT)):
        (game / "ui.mpy").write_bytes(b"M\x06\x00\x1f" + os.fsencode(folder) + b"/build/ui.py")
        with pytest.raises(RuntimeError, match="demos/orbit/game/ui.mpy: holds "):
            check_demos(tmp_path)
    (game / "ui.mpy").unlink()
    (licenses / "musl.txt").unlink()
    (licenses / "LVGL.txt").write_text("another text", encoding="utf-8")
    with pytest.raises(RuntimeError) as error:
        check_demos(tmp_path)
    assert "musl.txt" in str(error.value) and "LVGL.txt" in str(error.value) and "uzlib.txt" not in str(error.value)


def test_links_of_a_translated_page_reach_the_translated_section(tmp_path):
    pages = {
        "boards/index.html": '<h1 id="boards">Boards</h1><h2 id="first">First</h2><h2 id="second">Second</h2>',
        "it/boards/index.html": '<h1 id="board">Board</h1><h2 id="prima">Prima</h2><h2 id="seconda">Seconda</h2><a href="#first">Prima</a>',
        "it/manual/index.html": '<a href="../boards/#second">A</a><a href="../boards/#prima">B</a><a href="../../boards/#second">C</a><a href="https://example.com/#second">D</a>',
    }
    for name, text in pages.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(text, encoding="utf-8")
    translate_anchors(tmp_path, "it")
    assert (tmp_path / "it/manual/index.html").read_text(encoding="utf-8") == (
        '<a href="../boards/#seconda">A</a><a href="../boards/#prima">B</a><a href="../../boards/#second">C</a><a href="https://example.com/#second">D</a>')
    assert '<a href="#prima">Prima</a>' in (tmp_path / "it/boards/index.html").read_text(encoding="utf-8")
    assert (tmp_path / "boards/index.html").read_text(encoding="utf-8") == pages["boards/index.html"]
    check_internal_links(tmp_path)


@pytest.fixture(scope="session")
def built_site():
    environment = os.environ.copy()
    environment["NO_MKDOCS_2_WARNING"] = "1"
    subprocess.run([sys.executable, str(ROOT / "tools/build_site.py")], cwd=ROOT, env=environment, check=True, timeout=300)
    return ROOT / "build/site"


@needs_browser
def test_gallery_and_demos_in_chromium_under_a_subpath(built_site, tmp_path):
    sync_playwright = pytest.importorskip("playwright.sync_api").sync_playwright
    (tmp_path / "copper-and-code-studio").symlink_to(built_site, target_is_directory=True)
    server, server_url = serve(tmp_path)
    base_url = server_url + "copper-and-code-studio/"
    external_requests = []
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=CHROME[-1], headless=True, args=["--no-sandbox"])
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            page.on("request", lambda request: external_requests.append(request.url) if not request.url.startswith(server_url) else None)
            page.goto(base_url + "demos/", wait_until="networkidle")
            demos = load_demos(ROOT)
            assert page.locator(".demo-card").count() == len(demos)
            for metadata, _project in demos:
                card = page.locator(f"#{metadata['id']}")
                assert card.locator("img").evaluate("image => image.complete && image.naturalWidth > 0")
                response = page.request.get(base_url + f"demos/{metadata['id']}/")
                assert response.ok
            screenshots = ROOT / "build/site-screenshots"
            screenshots.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(screenshots / "gallery-desktop.png"), full_page=True)
            page.set_viewport_size({"width": 390, "height": 844})
            page.screenshot(path=str(screenshots / "gallery-mobile.png"), full_page=True)
            page.set_viewport_size({"width": 1280, "height": 900})

            for metadata, _project in demos:
                page.goto(base_url + f"demos/{metadata['id']}/", wait_until="networkidle")
                page.wait_for_function("window.lms && window.lms.running", timeout=60000)
                if metadata["kind"] == "program":  # it answers what is typed, and fills the screen
                    page.wait_for_timeout(1500)
                    page.locator("#canvas").click()
                    page.keyboard.type("help")
                    page.keyboard.press("Enter")
                    page.wait_for_function("window.lms.output.join('\\n').includes('rmdir')", timeout=20000)
                from PySide6.QtGui import QImage

                image = QImage.fromData(page.locator("#canvas").screenshot())
                assert not image.isNull()
                step = 3 if metadata["kind"] == "program" else None  # thin text on black: a sparse grid misses it
                non_black = sum(
                    1
                    for x in range(0, image.width(), step or max(1, image.width() // 64))
                    for y in range(0, image.height() // (3 if step else 1), step or max(1, image.height() // 64))
                    if sum(image.pixelColor(x, y).getRgb()[:3]) > 72
                )
                assert non_black > 20, f"{metadata['id']}: canvas is black"
                assert "failed" not in (page.locator("#status").get_attribute("class") or "")
                if metadata["id"] == "eim-01":
                    page.screenshot(path=str(screenshots / "demo-desktop.png"), full_page=True)
                    page.set_viewport_size({"width": 390, "height": 844})
                    page.screenshot(path=str(screenshots / "demo-mobile.png"), full_page=True)
                    page.set_viewport_size({"width": 1280, "height": 900})

            page.goto(base_url + "demos/fifteen/", wait_until="networkidle")
            page.wait_for_function("window.lms && window.lms.running", timeout=60000)
            canvas = page.locator("#canvas")
            before = canvas.screenshot()
            canvas.click(position={"x": 240, "y": 318}, delay=150)
            page.wait_for_timeout(1500)
            assert canvas.screenshot() != before, "a touch on Play did not change the screen"
            assert not external_requests, f"external network requests: {external_requests}"
            browser.close()
    finally:
        server.shutdown()


def outline(path):
    """The headings levels and the code blocks of a page, in order: what a translation must keep."""
    parts, fenced = [], False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.lstrip().startswith("```"):
            if not fenced:
                parts.append("code")
            fenced = not fenced
        elif not fenced and line.startswith("#"):
            parts.append(line.split(" ", 1)[0])
    return parts


def test_translations_keep_the_outline_of_the_english_page():
    """A section added to an English page and not to its translation shows up here."""
    docs = ROOT / "docs"
    pairs = [(path, docs / (path.name.split(".")[0] + ".md")) for path in docs.glob("*.it.md")]
    pairs.append((docs / "ha-panel-de.md", docs / "ha-panel.md"))
    assert len(pairs) >= 8
    for translated, english in pairs:
        assert outline(translated) == outline(english), f"{translated.name} does not follow {english.name}"
