"""Programs for a board without LVGL through the MCP server: in the simulator, and on the virtual board."""
import json
import time

import pytest

from copper_and_code_studio import mcp_server
from copper_and_code_studio.device.service import DeviceSession

from virtual_board import VirtualBoard, available

pytestmark = pytest.mark.skipif(not available(), reason="needs pseudo-terminals and the runtime: runtime/build.sh")
USER_MAIN = b"print('the user main')\n"


@pytest.fixture(autouse=True)
def server(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    mcp_server.set_enabled(True)


@pytest.fixture
def board(tmp_path, monkeypatch):
    monkeypatch.setattr(mcp_server, "_session", DeviceSession(interrupt=lambda port: None))
    with VirtualBoard(tmp_path / "board", {"/main.py": USER_MAIN}, plain=True) as board:
        ask("device_connect", port=board.port, board="generic_micropython")
        yield board
        mcp_server._session.disconnect()


def call(name, **arguments):
    return mcp_server.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": arguments}})["result"]


def ask(name, **arguments):
    result = call(name, **arguments)
    assert not result.get("isError"), result
    return json.loads(result["content"][0]["text"])


def refused(name, **arguments):
    result = call(name, **arguments)
    assert result.get("isError"), result
    return result["content"][0]["text"]


def test_a_program_runs_in_the_simulator_without_a_display(tmp_path):
    files = {"main.py": "import tool\nprint(tool.VALUE)\nopen('kept.txt', 'w').close()\nimport os\nprint(sorted(os.listdir()))\n", "tool.py": "VALUE = 7\n"}
    first = ask("run_program", files=files)
    assert first["ended"] and first["output"].split("\n")[:2] == ["7", "['kept.txt', 'main.py', 'tool.py']"] and first["seconds"] < 5
    assert "lvgl" in ask("run_program", files={"main.py": "import lvgl\n"})["output"]
    error = ask("run_program", files={"a.py": "x = 1\n1/0\n"}, entry="a.py")
    assert "line 2" in error["output"] and "ZeroDivisionError" in error["output"]
    assert "got hi" in ask("run_program", files={"main.py": "print('got', input())\n"}, keys="hi\r")["output"]
    (tmp_path / "own").mkdir()
    (tmp_path / "own" / "blink.py").write_text("open('log', 'w').write('x')\nprint('from a path')\n")
    assert "from a path" in ask("run_program", path=str(tmp_path / "own" / "blink.py"))["output"]
    assert [path.name for path in (tmp_path / "own").iterdir()] == ["blink.py"]   # the folder is never changed


def test_a_program_that_never_ends_is_stopped_and_its_output_is_cut():
    started = time.monotonic()
    result = ask("run_program", files={"main.py": "while True:\n    print('line of a long output')\n"}, seconds=1)
    assert result["ended"] is False and len(result["output"]) == mcp_server.MAX_OUTPUT and result["truncated"] > 0
    assert time.monotonic() - started < 10


@pytest.mark.parametrize("name", ["../x.py", "/x.py", "a/../../x.py", "./x.py", "a//x.py", "C:x.py", "a\\x.py"])
def test_file_names_stay_in_their_folder(name):
    assert "relative file name" in refused("run_program", files={name: "print(1)"}, entry=name)


def test_wrong_arguments_are_explained(tmp_path):
    assert "Give one of" in refused("run_program")
    assert "Give one of" in refused("run_program", path="a.py", files={"main.py": ""})
    assert "entry" in refused("run_program", files={"a.py": "print(1)"})
    assert "Not a Python file" in refused("run_program", path=str(tmp_path / "none.py"))


def test_an_agent_uploads_runs_reads_and_stops_a_program(board):
    sent = ask("device_upload_files", files={"count/count.py": "import time\nfrom step import STEP\nn = 0\nwhile True:\n    print('n', n)\n    n += STEP\n    time.sleep_ms(50)\n", "count/step.py": "STEP = 2\n"})
    assert sent["files"] == ["/count/count.py", "/count/step.py"] and sent["destination"] == "/"
    assert {entry["name"]: entry["dir"] for entry in ask("device_list_files")} == {"count": True, "main.py": False}
    run = ask("device_run_program", path="/count/count.py", seconds=1)
    assert run["running"] is True and run["output"].startswith("n 0\nn 2\n")
    later = ask("device_read_console", seconds=0.5)["output"]
    assert "n " in later and "n 0\r" not in later                                 # it went on, it did not start again
    assert "LMS_STOPPED" in ask("device_stop")["output"]
    assert ask("device_read_console", seconds=0.3)["output"] == ""
    assert "STEP = 2" in ask("device_read_file", path="/count/step.py")["text"]
    assert "recursive" in refused("device_delete_file", path="/count")
    assert ask("device_delete_file", path="/count", recursive=True) == {"deleted": "/count"}
    assert [entry["name"] for entry in ask("device_list_files")] == ["main.py"]
    assert b"lvgl" not in board.received and board.resets == 0


def test_code_runs_from_memory_and_its_error_names_the_line(board):
    assert ask("device_run_program", code="for i in range(3):\n    print('è', i)\n") == {"output": "è 0\nè 1\nè 2\n", "running": False}
    failed = ask("device_run_program", code="x = 1\nraise ValueError('why')\n")
    assert failed["running"] is False and "line 2" in failed["output"] and "ValueError: why" in failed["output"]
    assert sorted(path.name for path in board.flash.iterdir()) == ["main.py"]


def test_power_on_files_and_the_root_are_protected(board, tmp_path):
    for destination, name in (("/", "main.py"), ("/./", "main.py"), ("/x/.", "boot.py"), ("/", "boot.py")):
        assert "power-on" in refused("device_upload_files", files={name: "print(1)"}, destination=destination)
    assert board.file("/main.py") == USER_MAIN
    assert refused("device_upload_files", files={"a.py": ""}, destination="/a/../..")
    assert refused("device_delete_file", path="/", recursive=True)
    assert "not on the board" in refused("device_delete_file", path="/none.py")
    ask("device_upload_files", files={"main.py": "print('new')\n"}, replace_startup=True)
    assert board.file("/main.py") == b"print('new')\n"


def test_files_of_the_computer_go_and_come_back(board, tmp_path):
    folder = tmp_path / "tool"
    folder.mkdir()
    (folder / "data.bin").write_bytes(bytes(range(256)))
    (folder / ".hidden").write_text("no")
    assert ask("device_upload_files", source=str(folder), destination="/lib")["files"] == ["/lib/tool/data.bin"]
    assert "save_to" in refused("device_read_file", path="/lib/tool/data.bin")
    copy = tmp_path / "copy.bin"
    assert ask("device_read_file", path="/lib/tool/data.bin", save_to=str(copy))["bytes"] == 256
    assert copy.read_bytes() == bytes(range(256))
    assert "exists" in refused("device_read_file", path="/lib/tool/data.bin", save_to=str(copy))
    ask("device_upload_files", files={"tool.py": "X = 1\n"}, destination="/lib")
    assert "import finds the folder" in ask("device_upload_files", files={"tool.py": "X = 1\n"}, destination="/lib")["warnings"][0]
