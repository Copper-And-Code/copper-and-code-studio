"""tools/board_kit.py: firmware, flash and SD card of a board in one zip."""
import hashlib
import json
from pathlib import Path
import re
import zipfile

import pytest

from tools import board_kit, board_sd

ROOT = Path(__file__).parents[1]
FIRMWARE = b"\xe9 not really a firmware"
PLAN = {
    "board": "esp32_4848s040_480",
    "card": "",
    "start": "Settings",
    "boardFiles": {"main.py": "examples/home/main.py", "lib/home.py": "examples/home/home.py"},
    "studioFiles": {"boot.py": "examples/480x480/settings/boot.py", "cac_settings.py": "examples/480x480/settings/cac_settings.py"},
    "kit": {
        "firmware": {"release": "v9.9.9", "file": "ESP32_4848S040-v9.9.9.bin"},
        "cardFolders": ["photos"],
        "texts": ["esp32-4848s040/README.md", "esp32-4848s040/LEGGIMI.md", "esp32-4848s040/GUIDE.md", "esp32-4848s040/GUIDA.md"],
        "licenses": {"groups": ["common"], "boardFiles": {"copper-and-code-mcu-boards.txt": "LICENSE"},
                     "studioFiles": {"MicroPython.txt": "copper_and_code_studio/gen/output/licenses/MicroPython.txt"},
                     "readme": "esp32-4848s040/LICENSES.md"},
    },
    "menu": [{"name": "Settings", "example": "settings"}, {"name": "Snake", "program": "examples/snake.py"}],
}


@pytest.fixture
def boards(tmp_path):
    folder = tmp_path / "boards"
    (folder / "examples" / "home").mkdir(parents=True)
    (folder / "examples" / "home" / "home.py").write_text("# the home\n")
    (folder / "examples" / "home" / "main.py").write_text("# main.py of the flash\n")
    (folder / "examples" / "snake.py").write_text("print('snake')\n")
    (folder / "LICENSE").write_text("MIT License of the boards\n")
    return folder


def release(asked, sums=None):
    """A stand-in for the release of the board repository, which notes the addresses asked for.
    Each firmware is FIRMWARE followed by its name."""
    def download(url):
        asked.append(url)
        if url.endswith("/SHA256SUMS"):
            names = ("ESP32_4848S040-v9.9.9.bin", "BOARD-V10-v9.9.9.dfu", "BOARD-V13-v9.9.9.dfu")
            return (sums or "".join(f"{hashlib.sha256(FIRMWARE + name.encode()).hexdigest()}  {name}\n" for name in names) + "0000  OTHER.bin\n").encode()
        return FIRMWARE + url.rsplit("/", 1)[1].encode()
    return download


def make(tmp_path, boards, download, plan=PLAN):
    tmp_path.mkdir(parents=True, exist_ok=True)
    plan_file = tmp_path / "plan.json"
    plan_file.write_text(json.dumps(plan))
    said = []
    code = board_kit.main([str(tmp_path / "out" / "kit-test.zip"), "--boards", str(boards), "--plan", str(plan_file)], said.append, download)
    return code, said, tmp_path / "out" / "kit-test.zip"


def test_the_kit_has_firmware_flash_card_and_texts_under_one_folder(tmp_path, boards):
    asked = []
    code, said, kit = make(tmp_path, boards, release(asked))
    assert code == 0, said
    assert asked == [f"{board_sd.BOARDS_REPOSITORY}/releases/download/v9.9.9/SHA256SUMS",
                     f"{board_sd.BOARDS_REPOSITORY}/releases/download/v9.9.9/ESP32_4848S040-v9.9.9.bin"]
    with zipfile.ZipFile(kit) as archive:
        names = archive.namelist()
        assert all(name.startswith("kit-test/") for name in names)   # one folder when extracted
        inside = {name[len("kit-test/"):]: name for name in names}
        assert archive.read(inside["firmware/ESP32_4848S040-v9.9.9.bin"]) == FIRMWARE + b"ESP32_4848S040-v9.9.9.bin"
        assert archive.read(inside["flash/main.py"]) == b"# main.py of the flash\n"
        assert archive.read(inside["flash/cac_settings.py"]) == (ROOT / "examples/480x480/settings/cac_settings.py").read_bytes()
        assert archive.read(inside["flash/boot.py"]) == (ROOT / "examples/480x480/settings/boot.py").read_bytes()
        # the home, its menu and the apps in the flash; on the card only a folder for the photos
        assert {"flash/home.json", "flash/lib/home.py", "flash/apps/snake.py", "flash/apps/settings/app_main.py", "sd/photos/"} <= set(inside)
        assert [name for name in inside if name.startswith("sd/")] == ["sd/photos/"]
        assert json.loads(archive.read(inside["flash/home.json"]))["start"] == "/apps/settings/app_main.py"
        for text in ("README.md", "LEGGIMI.md", "GUIDE.md", "GUIDA.md"):
            assert archive.read(inside[text]) == (ROOT / "tools/kits/esp32-4848s040" / text).read_bytes()
        # the licenses: a group of tools/kits/licenses, a text of the board repository, one of Studio, the README
        licenses = {name[len("licenses/"):] for name in inside if name.startswith("licenses/")}
        assert licenses == {path.name for path in (ROOT / "tools/kits/licenses/common").iterdir()} | {"copper-and-code-mcu-boards.txt", "MicroPython.txt", "README.md"}
        assert archive.read(inside["licenses/copper-and-code-mcu-boards.txt"]) == b"MIT License of the boards\n"
        assert archive.read(inside["licenses/README.md"]) == (ROOT / "tools/kits/esp32-4848s040/LICENSES.md").read_bytes()


def test_the_same_kit_twice_is_the_same_zip(tmp_path, boards):
    first = make(tmp_path / "a", boards, release([]))[2].read_bytes()
    second = make(tmp_path / "b", boards, release([]))[2].read_bytes()
    assert first == second


def test_a_firmware_that_is_not_the_one_of_the_release_stops_the_kit(tmp_path, boards):
    code, said, kit = make(tmp_path, boards, release([], sums="0123  ESP32_4848S040-v9.9.9.bin\n"))
    assert code == 1 and not kit.exists()
    assert "is not the one of the release v9.9.9" in said[-1]
    code, said, _kit = make(tmp_path, boards, release([], sums="0123  ANOTHER.bin\n"))
    assert code == 1 and "not in the SHA256SUMS" in said[-1]


def test_a_kit_can_have_a_firmware_for_each_version_of_the_board_and_says_it_is_a_draft(tmp_path, boards):
    plan = dict(PLAN, draft="the home does not run yet", start=None, card="/sd")
    plan["kit"] = dict(PLAN["kit"], firmware=[{"release": "v9.9.9", "file": "BOARD-V10-v9.9.9.dfu"}, {"release": "v9.9.9", "file": "BOARD-V13-v9.9.9.dfu"}],
                       texts=["stm32h7-core/README.md"], cardFolders=[])
    asked = []
    code, said, kit = make(tmp_path, boards, release(asked), plan)
    assert code == 0, said
    assert "A draft: the home does not run yet" in said
    assert [url.rsplit("/", 1)[1] for url in asked] == ["SHA256SUMS", "BOARD-V10-v9.9.9.dfu", "SHA256SUMS", "BOARD-V13-v9.9.9.dfu"]
    with zipfile.ZipFile(kit) as archive:
        inside = {name[len("kit-test/"):]: name for name in archive.namelist()}
        for name in ("BOARD-V10-v9.9.9.dfu", "BOARD-V13-v9.9.9.dfu"):
            assert archive.read(inside[f"firmware/{name}"]) == FIRMWARE + name.encode()
        assert "README.md" in inside and "GUIDE.md" not in inside and "sd/photos/" not in inside


def test_the_kit_of_the_repository_names_files_that_exist():
    plan = board_sd.load_plan("esp32-4848s040")
    kit = plan["kit"]
    assert kit["firmware"]["file"].startswith("ESP32_4848S040-") and kit["firmware"]["release"] in kit["firmware"]["file"]
    # the home and its apps in the flash, which has room for them: main.py, boot.py, cac_settings.py with them
    assert plan["card"] == "" and "flashBoardFiles" not in kit and "flashStudioFiles" not in kit
    assert plan["boardFiles"]["main.py"] == "examples/home/main.py" and {"boot.py", "cac_settings.py"} <= set(plan["studioFiles"])
    for relative in plan["studioFiles"].values():
        assert (ROOT / relative).is_file()
    # the texts name the firmware of the list, and the guides the names of the menu
    for text in ("README.md", "LEGGIMI.md"):
        assert kit["firmware"]["file"] in (ROOT / "tools/kits/esp32-4848s040" / text).read_text()
    english, italian = (" ".join((ROOT / "tools/kits/esp32-4848s040" / name).read_text().split()) for name in ("GUIDE.md", "GUIDA.md"))
    for entry in board_sd.entries(plan["menu"]):
        assert entry["name"] in english, entry["name"]
        assert entry.get("name_it", entry["name"]) in italian, entry["name"]


def test_the_kit_of_the_stm32h7_core_names_files_that_exist():
    """A draft for now: the firmware of both versions, the files of the flash and of the card, its texts,
    the home with the Bluetooth keyboard and gamepad, and the apps of Studio that have a 1024x600 page."""
    plan = board_sd.load_plan("stm32h7-core")
    board_sd.check_plan(plan)
    profile = board_sd.profile_of(plan)
    assert (profile["logicalWidth"], profile["logicalHeight"]) == (1024, 600) and plan.get("draft")
    kit = plan["kit"]
    names = [item["file"] for item in board_kit.firmwares(kit)]
    assert names == ["STM32H7_CORE-V10-v0.1.15.dfu", "STM32H7_CORE-V13-v0.1.15.dfu"]
    assert all(item["release"] in item["file"] for item in board_kit.firmwares(kit))
    # with a card in, an STM32 runs boot.py and main.py from the card: the card has them too
    assert plan["boardFiles"]["main.py"] == kit["flashBoardFiles"]["main.py"] and "boot.py" in plan["studioFiles"]
    for relative in list(plan["studioFiles"].values()) + list(kit["flashStudioFiles"].values()):
        assert (ROOT / relative).is_file()
    for text in kit["texts"]:
        assert names[0] in (board_sd.KITS / text).read_text()
    assert plan["boardFiles"]["lib/keynav.py"] == "examples/home/keynav.py"
    assert [entry["example"] for entry in board_sd.entries(plan["menu"]) if "example" in entry] == ["settings", "forecast", "clock", "eim-01", "ftp-server", "photo-frame", "ha-panel", "block-drop", "crossword", "fifteen"]


def test_the_kit_of_the_rp2350_touch_lcd_4_names_files_that_exist():
    """A draft for a board with a PSRAM on U9, at 480x480: everything in the flash, as on the ESP32-4848S040
    (the firmware does not use the SD card), the menu of the ESP32's kit, and no app at power-on (no network)."""
    plan = board_sd.load_plan("rp2350-touch-lcd-4")
    board_sd.check_plan(plan)
    profile = board_sd.profile_of(plan)
    assert (profile["logicalWidth"], profile["logicalHeight"]) == (480, 480) and plan.get("draft")
    kit = plan["kit"]
    assert [item["file"] for item in board_kit.firmwares(kit)] == ["WAVESHARE_RP2350_TOUCH_LCD_4-v0.1.15.uf2"]
    assert plan["card"] == "" and "start" not in plan and "flashBoardFiles" not in kit and kit["cardFolders"] == []
    assert plan["boardFiles"]["main.py"] == "examples/home/main.py" and {"boot.py", "cac_settings.py"} <= set(plan["studioFiles"])
    for relative in plan["studioFiles"].values():
        assert (ROOT / relative).is_file()
    for text in kit["texts"]:
        assert kit["firmware"]["file"] in (board_sd.KITS / text).read_text()
    assert plan["menu"] == board_sd.load_plan("esp32-4848s040")["menu"]


def test_the_kit_of_the_jc1060p470_names_files_that_exist():
    """The ESP32-P4 board at 1024x600: everything in the flash, as on the ESP32-4848S040 (12 MB
    of file system), Forecast at power-on, the menu of the STM32H7_CORE's kit (its apps have a 1024x600
    page), and the firmware at 0x2000."""
    plan = board_sd.load_plan("jc1060p470")
    board_sd.check_plan(plan)
    profile = board_sd.profile_of(plan)
    assert (profile["logicalWidth"], profile["logicalHeight"]) == (1024, 600) and "draft" not in plan
    kit = plan["kit"]
    assert [item["file"] for item in board_kit.firmwares(kit)] == ["JC1060P470-v0.1.16.bin"]
    assert plan["card"] == "" and plan["start"] == "Forecast" and "flashBoardFiles" not in kit and kit["cardFolders"] == ["photos"]
    assert plan["boardFiles"]["main.py"] == "examples/home/main.py" and {"boot.py", "cac_settings.py"} <= set(plan["studioFiles"])
    for relative in plan["studioFiles"].values():
        assert (ROOT / relative).is_file()
    for text in kit["texts"]:
        assert kit["firmware"]["file"] in (board_sd.KITS / text).read_text()
        assert "write_flash 0x2000 " in (board_sd.KITS / text).read_text()
    assert plan["menu"] == board_sd.load_plan("stm32h7-core")["menu"]


@pytest.mark.parametrize("name", ["esp32-4848s040", "rp2350-touch-lcd-4", "jc1060p470"])
def test_the_texts_of_a_kit_in_the_flash_copy_everything_its_flash_folder_has(name):
    """The mpremote line of README and LEGGIMI names each file and folder at the top of flash/."""
    plan = board_sd.load_plan(name)
    tops = {path.split("/")[0] for path in plan["boardFiles"]} | {path.split("/")[0] for path in plan["studioFiles"]} | {"home.json", "apps"}
    for text in ("README.md", "LEGGIMI.md"):
        line = next(line for line in (ROOT / "tools/kits" / name / text).read_text().splitlines() if " cp -r " in line)
        assert set(line.split(" cp -r ")[1].rstrip(" :").split()) == tops, text


def test_a_kit_with_a_missing_or_twice_named_license_is_not_made(tmp_path, boards):
    for licenses, problem in (({}, "the plan names no licenses"), ({"groups": ["nowhere"]}, "no such group of licenses"),
                              ({"boardFiles": {"x.txt": "NOT-THERE"}}, "not found"),
                              ({"groups": ["common"], "studioFiles": {"lodepng.txt": "LICENSE-MIT.txt"}}, "two texts with the same name")):
        plan = dict(PLAN, kit=dict(PLAN["kit"], licenses=licenses))
        code, said, kit = make(tmp_path / problem.replace(" ", "-"), boards, release([]), plan)
        assert code == 1 and problem in said[-1] and not kit.exists(), said


@pytest.mark.parametrize("name", ["esp32-4848s040", "rp2350-touch-lcd-4", "stm32h7-core", "jc1060p470"])
def test_the_licenses_of_each_kit_are_there_and_its_readme_names_them_all(name):
    """The README of licenses/ names each text the kit has, and no other, and the firmware it is about:
    a new firmware asks to look at the licenses again."""
    kit = board_sd.load_plan(name)["kit"]
    licenses = kit["licenses"]
    texts = board_kit.license_files(dict(licenses, boardFiles={}), ROOT)        # the board repository is not here
    names = {path[len("licenses/"):] for path in texts} | set(licenses["boardFiles"])
    readme = (board_sd.KITS / licenses["readme"]).read_text(encoding="utf-8")
    named = set(re.findall(r"`([A-Za-z0-9_.-]+\.txt)`", readme))
    assert named == names - {"README.md"}
    assert all(source.is_file() for source in texts.values())          # the groups and the texts of Studio
    for item in board_kit.firmwares(kit):
        assert f"{item['release']} from" in readme, item["release"]
    assert "copper-and-code-mcu-boards.txt" in licenses["boardFiles"] and licenses["boardFiles"]["copper-and-code-mcu-boards.txt"] == "LICENSE"
