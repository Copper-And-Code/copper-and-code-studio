import html
from pathlib import Path
import re
import tomllib

import pytest

from copper_and_code_studio.build.release import SINGLE_FILE_LICENSES, THIRD_PARTY_LICENSES as LICENSES, WEB_LICENSES, copy_licenses
from copper_and_code_studio.core.boards import builtin_profiles
from copper_and_code_studio.core.model import Project
from copper_and_code_studio.gen.board_gen import generate_board
from copper_and_code_studio.gen.project_gen import generate_project

ROOT = Path(__file__).parents[1]
NOTICE = "SPDX-License-Identifier: MIT"


def test_ide_license_is_the_full_gpl_text():
    text = (ROOT / "LICENSE").read_text(encoding="utf-8")
    assert "GNU GENERAL PUBLIC LICENSE" in text and "Version 3, 29 June 2007" in text
    assert "END OF TERMS AND CONDITIONS" in text


def test_project_metadata_declares_both_licenses():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert project["license"] == "GPL-3.0-or-later AND MIT"
    assert all((ROOT / name).exists() for name in project["license-files"])


def test_every_embedded_source_declares_mit():
    embedded = [*(ROOT / "native/lvsim").glob("*.[ch]"), *(ROOT / "copper_and_code_studio/gen/output").glob("*.py"), ROOT / "runtime/display_driver.py"]
    assert len(embedded) >= 12
    assert not [path for path in embedded if NOTICE not in path.read_text(encoding="utf-8")]


def buzzer_project():
    project = Project("licenza")
    project.set_display_size(240, 240)
    project.add_widget(project.pages[0], "buzzer", name="buzzer1")
    return project


def test_files_copied_into_a_project_keep_the_notice(tmp_path):
    generate_project(buzzer_project(), tmp_path)
    assert NOTICE in (tmp_path / "display_driver.py").read_text(encoding="utf-8")
    assert NOTICE in (tmp_path / "lms_buzzer.py").read_text(encoding="utf-8")


def test_board_buzzer_keeps_the_notice(tmp_path):
    project = buzzer_project()
    project.board = builtin_profiles()[0]
    generate_board(project, project.board, tmp_path)
    assert NOTICE in (tmp_path / "lms_buzzer.py").read_text(encoding="utf-8")


def test_third_party_license_texts_are_shipped():
    embedded = {path.name: path.read_text(encoding="utf-8") for path in (ROOT / "copper_and_code_studio/gen/output/licenses").iterdir()}
    inside = {"AnimatedGIF.txt", "code128.txt", "FontAwesome5.txt", "lodepng.txt", "Montserrat-OFL.txt", "printf.txt", "qrcodegen.txt", "re1.5.txt", "uzlib.txt"}
    assert set(embedded) == {"LVGL.txt", "MicroPython.txt", "SDL2.txt", "omnipython-lvgl.txt", "yuv2rgb.txt", *inside, *WEB_LICENSES}
    # The same texts elsewhere in the repository: a new version changes both.
    assert all(embedded[name] == (ROOT / "tools/kits/licenses/common" / name).read_text(encoding="utf-8") for name in inside)
    assert embedded["Emscripten.txt"].endswith((ROOT / "packaging/notices/emscripten-7.0.0.txt").read_text(encoding="utf-8"))
    assert embedded["musl.txt"].endswith((ROOT / "packaging/notices/musl-1.2.6-emscripten.txt").read_text(encoding="utf-8"))
    assert all(len(text) > 500 for text in embedded.values())
    kits = ROOT / "tools/kits/licenses"
    for name, folder in (("berkeley-db.txt", "esp32"), ("littlefs.txt", "common"), ("oofatfs.txt", "common")):
        assert (LICENSES.with_name("licenses-unix") / name).read_bytes() == (kits / folder / name).read_bytes()
    assert "Mbed TLS 3.6.6" in (LICENSES.with_name("licenses-unix") / "MbedTLS.txt").read_text(encoding="utf-8")
    assert (LICENSES.with_name("licenses-windows") / "mingw-w64.txt").read_bytes().endswith((ROOT / "packaging/notices/mingw-w64-runtime-11.0.1.txt").read_bytes())
    packaged = {path.name for path in (ROOT / "packaging/licenses").iterdir()}
    assert packaged == {"LGPL-2.1.txt", "LGPL-3.0.txt", "MaterialDesignIcons.txt", "Python-PSF.txt", "QtAwesome.txt", "QtPy.txt", "pyserial.txt", "GPL-2.0.txt", "intelhex.txt"}


def test_each_export_has_the_texts_of_what_it_holds(tmp_path):
    common = {path.name for path in LICENSES.iterdir()} - set(WEB_LICENSES)
    for system, own in (("unix", {"berkeley-db.txt", "littlefs.txt", "MbedTLS.txt", "oofatfs.txt"}), ("windows", {"mingw-w64.txt", "SunPro-libm.txt"}), (None, set())):
        copy_licenses(tmp_path / str(system), system)
        assert {path.name for path in (tmp_path / str(system)).iterdir()} == common | own
    assert set(SINGLE_FILE_LICENSES) <= {path.name for path in LICENSES.with_name("licenses-unix").iterdir()}


def test_the_texts_of_the_parts_of_sdl_are_those_of_its_files():
    sources = ROOT / ".reference/SDL/src"
    if not sources.is_dir():
        pytest.skip("the sources of SDL are not here")
    unix, windows = LICENSES.with_name("licenses-unix"), LICENSES.with_name("licenses-windows")
    libm = sorted(path for path in (sources / "libm").glob("*.[ch]") if "Sun Microsystems" in path.read_text(encoding="utf-8", errors="replace"))
    for text, files in ((unix / "imKStoUCS.txt", [sources / "events/imKStoUCS.c"]), (unix / "edid-parse.txt", [sources / "video/x11/edid-parse.c"]), (windows / "SunPro-libm.txt", libm)):
        shipped = " ".join(text.read_text(encoding="utf-8").split())
        assert files
        for path in files:
            head = next(comment for comment in re.findall(r"/\*(.*?)\*/", path.read_text(encoding="utf-8", errors="replace"), re.DOTALL) if "Copyright" in comment)
            assert " ".join(re.sub(r"^ ?\*", "", head, flags=re.MULTILINE).split()) in shipped, path
    assert ", ".join(path.name for path in libm) in (windows / "SunPro-libm.txt").read_text(encoding="utf-8")


def test_the_texts_of_wayland_follow_the_files_of_sdl():
    """The code made from these files is inside the single-file launcher for Linux: a new SDL can bring others."""
    protocols = ROOT / ".reference/SDL/wayland-protocols"
    if not protocols.is_dir():
        pytest.skip("the sources of SDL are not here")
    text = (LICENSES.with_name("licenses-unix") / "Wayland.txt").read_text(encoding="utf-8")
    assert sorted(re.findall(r"^[\w-]+\.xml$", text, re.MULTILINE)) == sorted(path.name for path in protocols.glob("*.xml"))
    for path in protocols.glob("*.xml"):
        written = html.unescape(path.read_text(encoding="utf-8").split("<copyright>")[1].split("</copyright>")[0])
        holders, terms = written.split("Permission", 1)
        assert all(" ".join(line.split()) in text for line in holders.splitlines()), path.name
        assert " ".join(("Permission" + terms).split()) in " ".join(text.split()), path.name


def test_packages_include_the_license_folders():
    for name in ("copper-and-code-studio.spec", "build_windows_portable.sh"):
        source = (ROOT / "packaging" / name).read_text(encoding="utf-8")
        assert "packaging/licenses" in source and "copper_and_code_studio/gen/output/licenses" in source and "LICENSE" in source
        assert "-unix" in source and "-windows" in source  # an app for Windows can be exported on Linux, and the other way round


def test_packages_carry_only_the_licensed_icon_font():
    spec = (ROOT / "packaging/copper-and-code-studio.spec").read_text(encoding="utf-8")
    assert '"materialdesignicons6" in item[0]' in spec and "analysis.datas = " in spec
    portable = (ROOT / "packaging/build_windows_portable.sh").read_text(encoding="utf-8")
    assert "qtawesome==1.4.2" in portable and "! -name 'materialdesignicons6*' -delete" in portable
    assert "Pictogrammers Free License" in (ROOT / "packaging/licenses/MaterialDesignIcons.txt").read_text(encoding="utf-8")


def test_packages_keep_the_lvgl_license_but_not_its_tests():
    spec = (ROOT / "packaging/copper-and-code-studio.spec").read_text(encoding="utf-8")
    assert '"LICENCE.txt"' in spec and '"COPYRIGHTS.md"' in spec
    assert 'omnipython-lvgl/lvgl"), ".reference' not in spec
