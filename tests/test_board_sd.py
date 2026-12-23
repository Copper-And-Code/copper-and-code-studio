"""tools/board_sd.py: the SD card of the ESP32-4848S040, filled and brought up to date."""
import json
from pathlib import Path

import pytest

from tools import board_sd

ROOT = Path(__file__).parents[1]
PLAN = {
    "board": "esp32_4848s040_480",
    "start": "Settings",
    "boardFiles": {"lib/home.py": "examples/home/home.py"},
    "menu": [
        {"name": "Settings", "example": "settings"},
        {"name": "Mine", "path": "/sd/mine/main.py"},
        {"name": "Games", "apps": [{"name": "Snake", "program": "examples/snake.py"}, {"name": "Star Guard", "example": "star-guard"}]},
    ],
}


@pytest.fixture
def boards(tmp_path):
    """A stand-in for the board repository: the two files the plan of these tests takes from it."""
    folder = tmp_path / "boards"
    (folder / "examples" / "home").mkdir(parents=True)
    (folder / "examples" / "home" / "home.py").write_text("# the home\n")
    (folder / "examples" / "snake.py").write_text("print('snake')\n")
    return folder


def fill(tmp_path, boards, plan=PLAN, name="staging"):
    staging = tmp_path / name
    said = []
    files, folders = board_sd.build_card(plan, boards, staging, board_sd.local_bytecode_version(tmp_path), said.append)
    return files, folders, said


def test_the_card_has_the_home_the_programs_and_each_app_in_a_folder(tmp_path, boards):
    files, folders, _said = fill(tmp_path, boards)
    assert folders == ["apps/settings", "apps/star-guard"]
    assert {"home.json", "lib/home.py", "apps/snake.py", "apps/settings/app_main.py", "apps/star-guard/app_main.py"} <= set(files)
    assert all(source.is_file() for source in files.values())
    # an app is what an upload puts on the board: bytecode where the IDE's compiler makes it, its modules, its manifest
    assert "apps/settings/manifest.json" in files and any(name.startswith("apps/settings/cac_settings.") for name in files)
    if board_sd.local_bytecode_version(tmp_path) is not None:
        assert "apps/settings/ui.mpy" in files and "apps/settings/ui.py" not in files
    menu = json.loads(files["home.json"].read_text())
    assert menu == {"start": "/sd/apps/settings/app_main.py", "apps": [
        {"name": "Settings", "path": "/sd/apps/settings/app_main.py"},
        {"name": "Mine", "path": "/sd/mine/main.py"},   # something already on the card: listed, nothing copied
        {"name": "Games", "apps": [{"name": "Snake", "path": "/sd/apps/snake.py"}, {"name": "Star Guard", "path": "/sd/apps/star-guard/app_main.py"}]},
    ]}


def test_a_second_run_writes_only_what_changed_and_leaves_the_rest_of_the_card(tmp_path, boards):
    card = tmp_path / "card"
    (card / "photos").mkdir(parents=True)
    (card / "photos" / "one.bin").write_bytes(b"a photo")
    (card / "weather.json").write_text("{}")
    (card / "home.json").write_text('{"apps": []}\n')
    (card / "apps" / "old").mkdir(parents=True)
    (card / "apps" / "old" / "app_main.py").write_text("# an app that is no longer in the list\n")
    files, folders, _said = fill(tmp_path, boards)
    target = board_sd.Folder(card)
    assert board_sd.update_card(files, folders, target, say=lambda line: None) == (len(files), 0, 0)
    assert (card / "home.json.previous").read_text() == '{"apps": []}\n'   # the menu it replaced
    for path, source in files.items():
        assert (card / path).read_bytes() == source.read_bytes(), path
    assert board_sd.update_card(files, folders, target, say=lambda line: None) == (0, 0, len(files))

    (boards / "examples" / "snake.py").write_text("print('snake, changed')\n")
    (card / "apps" / "settings" / "lms_font_old.bin").write_bytes(b"a font the app no longer has")
    files, folders, _said = fill(tmp_path, boards, name="again")
    said = []
    assert board_sd.update_card(files, folders, target, dry_run=True, say=said.append) == (1, 1, len(files) - 1)
    assert said == ["  write   apps/snake.py", "  remove  apps/settings/lms_font_old.bin"]
    assert (card / "apps" / "snake.py").read_text() == "print('snake')\n"   # a dry run only says
    assert board_sd.update_card(files, folders, target, say=lambda line: None) == (1, 1, len(files) - 1)
    assert (card / "apps" / "snake.py").read_text() == "print('snake, changed')\n"
    assert not (card / "apps" / "settings" / "lms_font_old.bin").exists()
    # nothing else is touched: photos, settings, an app that left the list
    assert (card / "photos" / "one.bin").read_bytes() == b"a photo" and (card / "weather.json").read_text() == "{}"
    assert (card / "apps" / "old" / "app_main.py").is_file()
    assert not list(card.rglob("*.part"))


def test_what_is_wrong_is_said_in_one_line(tmp_path, boards, capsys):
    said = []
    assert board_sd.main(["--boards", str(boards)], said.append) == 1 and "one of the three" in said[-1]
    assert board_sd.main([str(tmp_path / "nowhere"), "--boards", str(boards)], said.append) == 1 and "not a folder" in said[-1]
    card = tmp_path / "card"
    card.mkdir()
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps({**PLAN, "start": None, "menu": [{"name": "Snake", "program": "examples/missing.py"}]}))
    assert board_sd.main([str(card), "--boards", str(boards), "--plan", str(plan)], said.append) == 1 and "not found" in said[-1]
    plan.write_text(json.dumps({**PLAN, "start": None, "menu": [{"name": "Sysmon", "example": "sysmon"}]}))   # made for 1024x600 only
    assert board_sd.main([str(card), "--boards", str(boards), "--plan", str(plan)], said.append) == 1
    assert "examples/480x480/sysmon: there is no such example" in said[-1]
    plan.write_text(json.dumps({**PLAN, "start": None, "menu": [{"name": "Snake", "program": "examples/snake.py"}, {"name": "Snake too", "example": "snake"}]}))
    assert board_sd.main([str(card), "--boards", str(boards), "--plan", str(plan)], said.append) == 1 and "same name" in said[-1]
    plan.write_text(json.dumps({**PLAN, "start": "Star Guard"}))   # in the folder Games: not an app of power-on
    assert board_sd.main([str(card), "--boards", str(boards), "--plan", str(plan)], said.append) == 1 and "first level" in said[-1]
    assert not list(card.iterdir())   # nothing was written before the mistake was found


def test_the_script_run_as_a_command_fills_a_folder(tmp_path, boards):
    card = tmp_path / "card"
    card.mkdir()
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps(PLAN))
    said = []
    assert board_sd.main([str(card), "--boards", str(boards), "--plan", str(plan), "--dry-run"], said.append) == 0
    assert not list(card.iterdir()) and "to write" in said[-1]
    assert board_sd.main([str(card), "--boards", str(boards), "--plan", str(plan), "--source"], said.append) == 0
    assert (card / "apps" / "settings" / "ui.py").is_file() and not (card / "apps" / "settings" / "ui.mpy").exists()   # --source: no bytecode
    assert json.loads((card / "home.json").read_text())["apps"][0]["path"] == "/sd/apps/settings/app_main.py"
    plan.write_text(json.dumps({key: value for key, value in PLAN.items() if key != "start"}))
    assert board_sd.main([str(card), "--boards", str(boards), "--plan", str(plan)], said.append) == 0
    assert "start" not in json.loads((card / "home.json").read_text())   # without a start the shell starts


def test_a_plan_is_found_by_its_name_and_says_where_the_board_has_its_card(tmp_path, boards):
    assert board_sd.load_plan()["board"] == "esp32_4848s040_480"
    assert board_sd.load_plan("stm32h7-core")["board"] == "stm32h7_core_v1_3_1024x600"
    assert board_sd.load_plan("rp2350-touch-lcd-4")["board"] == "waveshare_rp2350_touch_lcd_4_480"
    said = []
    assert board_sd.main([str(tmp_path), "--boards", str(boards), "--plan", "nothing-like-it"], said.append) == 1
    assert "no such plan; the plans are esp32-4848s040, jc1060p470, rp2350-touch-lcd-4, stm32h7-core" in said[-1]
    plan = dict(PLAN, card="/media")
    files, _folders, _said = fill(tmp_path, boards, plan)
    menu = json.loads(files["home.json"].read_text())
    assert menu["start"] == "/media/apps/settings/app_main.py" and menu["apps"][2]["apps"][0]["path"] == "/media/apps/snake.py"


def test_the_list_in_the_repository_names_examples_for_this_board():
    plan = board_sd.load_plan()
    board_sd.check_plan(plan)
    profile = board_sd.profile_of(plan)
    from copper_and_code_studio.core.boards import compatible
    from copper_and_code_studio.core.model import Project

    examples = [entry["example"] for entry in board_sd.entries(plan["menu"]) if "example" in entry]
    assert len(examples) >= 8
    for example in examples:
        project = Project.load(ROOT / "examples" / board_sd.example_folder(profile) / example / "project.json")
        assert compatible(project, profile), example


def test_a_card_in_the_board_is_brought_up_to_date_through_the_serial_port(tmp_path, boards):
    """On a virtual board, with the real mpremote: the same files as on a card in the computer."""
    import sys

    sys.path.insert(0, str(Path(__file__).parent))
    from virtual_board import ROOT as REPOSITORY, VirtualBoard, available

    if not available():
        pytest.skip("needs pseudo-terminals and the runtime: runtime/build.sh")
    from copper_and_code_studio.device.service import DeviceSession

    driver = (REPOSITORY / "runtime/program/display_driver.py").read_text()
    with VirtualBoard(tmp_path / "board", {"/flash/display_driver.py": driver, "/flash/gt911.py": "", "/sd/photos/one.bin": "a photo", "/sd/home.json": "{}"}, size=(480, 480)) as virtual:
        profile = board_sd.profile_of(PLAN)
        # mounted: on the virtual board the card is a folder of the same disk, there is nothing to tell them apart
        board = board_sd.Board(virtual.port, profile, mounted=True, session=DeviceSession(interrupt=lambda port: None))
        staging = tmp_path / "staging"
        files, folders = board_sd.build_card(PLAN, boards, staging, board.bytecode(), lambda line: None)
        said = []
        assert board_sd.update_card(files, folders, board, say=said.append) == (len(files), 0, 0)
        for path, source in files.items():
            assert virtual.file("/sd/" + path) == source.read_bytes(), path
        assert virtual.file("/sd/home.json.previous") == b"{}" and virtual.file("/sd/photos/one.bin") == b"a photo"
        assert board_sd.update_card(files, folders, board, say=said.append) == (0, 0, len(files))
        (virtual.flash / "sd" / "apps" / "settings" / "lms_image_old.png").write_bytes(b"old")
        (virtual.flash / "sd" / "apps" / "snake.py").write_text("print('changed on the card')\n")
        assert board_sd.update_card(files, folders, board, say=said.append) == (1, 1, len(files) - 1)
        assert virtual.file("/sd/apps/snake.py") == b"print('snake')\n" and not virtual.exists("/sd/apps/settings/lms_image_old.png")
        board.session.disconnect()


@pytest.fixture
def ftp_board(tmp_path):
    """The FTP Server app of the board, its server run in CPython: a folder with the flash and the card."""
    import threading
    import time

    from test_ftp_server_example import free_port, load_server

    board = tmp_path / "board"
    (board / "flash").mkdir(parents=True)
    (board / "sd").mkdir()
    servers = []

    def serve(root):
        port = free_port()
        instance = load_server().Server(root=str(root), user="mpy", password="123456", port=port, note=lambda who, what: None)
        instance.start()
        stop = threading.Event()

        def run():
            while not stop.is_set():
                instance.poll(10)
                time.sleep(0.002)

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        servers.append((instance, stop, thread))
        return f"127.0.0.1:{port}"

    yield board, serve
    for instance, stop, thread in servers:
        stop.set()
        thread.join(2)
        instance.stop()


def test_a_card_in_the_board_is_brought_up_to_date_through_its_ftp_server(tmp_path, boards, ftp_board):
    board, serve = ftp_board
    card = board / "sd"
    (card / "photos").mkdir()
    (card / "photos" / "one.bin").write_bytes(b"a photo")
    (card / "home.json").write_text('{"apps": []}\n')
    address = serve(board)                     # the clients see the flash and the card
    files, folders, _said = fill(tmp_path, boards)

    def run(**options):
        target = board_sd.Ftp(address, "123456")
        try:
            return board_sd.update_card(files, folders, target, say=lambda line: None, **options)
        finally:
            target.close(True)

    assert run() == (len(files), 0, 0)
    for path, source in files.items():
        assert (card / path).read_bytes() == source.read_bytes(), path
    assert (card / "home.json.previous").read_text() == '{"apps": []}\n'
    assert run() == (0, 0, len(files))         # read back and compared: nothing to write

    (boards / "examples" / "snake.py").write_text("print('snake, changed')\n")
    (card / "apps" / "settings" / "lms_font_old.bin").write_bytes(b"a font the app no longer has")
    files, folders, _said = fill(tmp_path, boards, name="again")
    assert run(dry_run=True) == (1, 1, len(files) - 1)
    assert run() == (1, 1, len(files) - 1)
    assert (card / "apps" / "snake.py").read_text() == "print('snake, changed')\n"
    assert not (card / "apps" / "settings" / "lms_font_old.bin").exists()
    assert (card / "photos" / "one.bin").read_bytes() == b"a photo"
    assert not list(board.rglob("*.part")) and not list((board / "flash").iterdir())


def test_through_ftp_the_card_alone_works_and_the_apps_alone_are_refused(tmp_path, boards, ftp_board):
    board, serve = ftp_board
    (board / "sd" / "apps").mkdir()
    (board / "sd" / "lib").mkdir()
    address = serve(board / "sd")              # the clients see the card alone
    target = board_sd.Ftp(address, "123456")
    assert target.root == "" and "ftp://" in target.describe()
    target.close(False)
    with pytest.raises(board_sd.Problem, match="neither the card"):
        board_sd.Ftp(serve(board / "sd" / "apps"), "123456")
    with pytest.raises(board_sd.Problem, match="FTP Server app open"):
        board_sd.Ftp(address, "wrong")


def test_the_script_takes_the_card_through_ftp(tmp_path, boards, ftp_board, monkeypatch):
    board, serve = ftp_board
    address = serve(board)
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps(dict(PLAN, start=None, menu=[{"name": "Mine", "path": "/sd/mine/main.py"}])))
    monkeypatch.setenv("CAC_FTP_PASSWORD", "123456")
    said = []
    assert board_sd.main(["--boards", str(boards), "--plan", str(plan), "--source", "--ftp", "ftp://" + address], said.append) == 0, said
    assert (board / "sd" / "home.json").is_file() and (board / "sd" / "lib" / "home.py").read_text() == "# the home\n"
    assert said[-1].endswith("0 removed, 0 already there.")
    said.clear()
    assert board_sd.main(["--boards", str(boards), "--plan", str(plan), "--ftp", address, "/media/card"], said.append) == 1
    assert "one of the three" in said[-1]


def test_on_a_board_whose_home_is_in_the_flash_the_menu_and_the_apps_go_there(tmp_path, boards, ftp_board):
    """The ESP32-4848S040: "card" is "" in its plan, the home and the apps in the flash; through the
    FTP Server only when its clients see the flash, which has the home's main.py."""
    board, serve = ftp_board
    flash = board / "flash"
    (flash / "main.py").write_text("# the home's main.py\n")
    (flash / "sd" / "photos").mkdir(parents=True)          # a card with the photos, left alone
    (flash / "sd" / "photos" / "one.bin").write_bytes(b"a photo")
    plan = dict(PLAN, card="")
    files, folders = board_sd.build_card(plan, boards, tmp_path / "staging", None, lambda line: None)
    menu = json.loads(files["home.json"].read_text())
    assert menu["start"] == "/apps/settings/app_main.py"
    assert board_sd.card_path({"example": "clock"}, "") == "/apps/clock/app_main.py"
    target = board_sd.Ftp(serve(flash), "123456", card="")
    assert target.describe().startswith("the flash of the board")
    try:
        assert board_sd.update_card(files, folders, target, say=lambda line: None) == (len(files), 0, 0)
    finally:
        target.close(True)
    for path, source in files.items():
        assert (flash / path).read_bytes() == source.read_bytes(), path
    assert (flash / "sd" / "photos" / "one.bin").read_bytes() == b"a photo" and (flash / "main.py").is_file()
    with pytest.raises(board_sd.Problem, match="does not show the flash"):
        board_sd.Ftp(serve(flash / "sd"), "123456", card="")   # the clients see the card alone


# ---- programs shipped under another name (kits/retired.json) ----

RETIRED = {"apps/breakout.py": {"now": "apps/bricks.py", "sha256": [board_sd.digest(b"print('breakout')\n")]}}


def renamed_plan(card="/sd"):
    return dict(PLAN, card=card, start=None, menu=[{"name": "Bricks", "program": "examples/bricks.py"}])


def test_a_retired_program_as_shipped_is_removed_and_a_changed_one_stays(tmp_path, boards):
    (boards / "examples" / "bricks.py").write_text("print('bricks')\n")
    plan = renamed_plan(card="")
    files, _folders = board_sd.build_card(plan, boards, tmp_path / "staging", None, lambda line: None)
    shipped, changed = tmp_path / "shipped", tmp_path / "changed"
    for card, text in ((shipped, "print('breakout')\n"), (changed, "print('my breakout')\n")):
        (card / "apps").mkdir(parents=True)
        (card / "apps" / "breakout.py").write_text(text)
    said = []
    assert board_sd.retire(plan, files, board_sd.Folder(shipped, card=""), RETIRED, say=said.append) == 1
    assert not (shipped / "apps" / "breakout.py").exists() and any("remove  apps/breakout.py" in line for line in said)
    said = []
    assert board_sd.retire(plan, files, board_sd.Folder(changed, card=""), RETIRED, say=said.append) == 0
    assert (changed / "apps" / "breakout.py").read_text() == "print('my breakout')\n"
    assert any(line.startswith("  keep    apps/breakout.py") for line in said)


def test_a_retired_program_that_was_the_app_of_power_on_moves_to_its_new_name(tmp_path, boards):
    (boards / "examples" / "bricks.py").write_text("print('bricks')\n")
    plan = renamed_plan(card="")
    files, _folders = board_sd.build_card(plan, boards, tmp_path / "staging", None, lambda line: None)
    flash = tmp_path / "flash"
    (flash / "apps").mkdir(parents=True)
    (flash / "apps" / "breakout.py").write_text("print('breakout')\n")
    (flash / "cac_settings.json").write_text(json.dumps({"home": {"start": "/apps/breakout.py"}, "general": {"language": "it"}}))
    said = []
    target = board_sd.Folder(flash, card="")
    assert board_sd.retire(plan, files, target, RETIRED, dry_run=True, say=said.append) == 1   # a dry run says it, does nothing
    assert (flash / "apps" / "breakout.py").exists() and "/apps/breakout.py" in (flash / "cac_settings.json").read_text()
    said = []
    assert board_sd.retire(plan, files, target, RETIRED, say=said.append) == 1
    settings = json.loads((flash / "cac_settings.json").read_text())
    assert settings == {"home": {"start": "/apps/bricks.py"}, "general": {"language": "it"}}
    assert "  app of power-on: /apps/breakout.py -> /apps/bricks.py" in said


def test_a_card_in_this_computer_says_that_the_app_of_power_on_is_not_reached(tmp_path, boards):
    """An STM32 board: the card in a reader, the settings in the flash of the board."""
    (boards / "examples" / "bricks.py").write_text("print('bricks')\n")
    plan = renamed_plan()
    files, _folders = board_sd.build_card(plan, boards, tmp_path / "staging", None, lambda line: None)
    card = tmp_path / "card"
    (card / "apps").mkdir(parents=True)
    (card / "apps" / "breakout.py").write_text("print('breakout')\n")
    said = []
    assert board_sd.retire(plan, files, board_sd.Folder(card), RETIRED, say=said.append) == 1
    assert any("not reached from here" in line for line in said)


def test_through_ftp_the_app_of_power_on_in_the_flash_of_an_stm32_moves_too(tmp_path, boards, ftp_board):
    board, serve = ftp_board
    (boards / "examples" / "bricks.py").write_text("print('bricks')\n")
    plan = renamed_plan()
    files, _folders = board_sd.build_card(plan, boards, tmp_path / "staging", None, lambda line: None)
    (board / "sd" / "apps").mkdir(parents=True)
    (board / "sd" / "apps" / "breakout.py").write_text("print('breakout')\n")
    (board / "flash" / "cac_settings.json").write_text(json.dumps({"home": {"start": "/sd/apps/breakout.py"}}))
    target = board_sd.Ftp(serve(board), "123456")
    try:
        assert board_sd.retire(plan, files, target, RETIRED, say=lambda line: None) == 1
    finally:
        target.close(True)
    assert not (board / "sd" / "apps" / "breakout.py").exists()
    assert json.loads((board / "flash" / "cac_settings.json").read_text()) == {"home": {"start": "/sd/apps/bricks.py"}}


def test_the_retired_programs_name_the_new_ones_of_the_plans_and_the_released_hashes():
    retired = board_sd.load_retired()
    assert set(retired) == {"apps/breakout.py", "apps/pong.py", "apps/simon.py"}
    programs = set()
    for name in ("esp32-4848s040", "jc1060p470", "rp2350-touch-lcd-4", "stm32h7-core"):
        programs |= {f"apps/{Path(entry['program']).name}" for entry in board_sd.entries(board_sd.load_plan(name)["menu"]) if "program" in entry}
    for old, item in retired.items():
        assert item["now"] in programs and old not in programs
        assert item["sha256"] and all(len(value) == 64 for value in item["sha256"])
