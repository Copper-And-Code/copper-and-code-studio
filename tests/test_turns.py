"""Who has the turn on a project: the notes, and what the MCP server does with them."""
import json
import os
import subprocess
import sys
import time

import pytest

from copper_and_code_studio import mcp_server
from copper_and_code_studio.core import turns
from copper_and_code_studio.core.model import Project, file_revision
from copper_and_code_studio.platform import process_alive


@pytest.fixture(autouse=True)
def enabled(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setattr(mcp_server, "is_enabled", lambda: True)
    yield
    mcp_server._noted.clear()


@pytest.fixture
def path(tmp_path):
    path = tmp_path / "game.json"
    Project().save(path)
    return path


def call(name, /, **arguments):
    return mcp_server._call_tool({"name": name, "arguments": arguments})


def write(path):
    return call("add_page", project=str(path), name="second")


def dead_pid():
    process = subprocess.Popen([sys.executable, "-c", ""])
    process.wait()
    return process.pid


def rewrite(path, role, **changes):
    note = turns._note_path(path, role)
    data = {**json.loads(note.read_text()), **changes}
    note.unlink()
    note.with_name(note.name.replace(str(os.getpid()), str(data["pid"]))).write_text(json.dumps(data))


def test_a_process_that_ended_is_not_alive():
    assert process_alive(os.getpid())
    assert not process_alive(dead_pid())
    assert not process_alive(0) and not process_alive(-1)


@pytest.mark.skipif(sys.platform != "linux", reason="reads /proc")
def test_a_killed_process_nobody_collected_is_not_alive():
    process = subprocess.Popen([sys.executable, "-c", "input()"], stdin=subprocess.PIPE)
    assert process_alive(process.pid)
    process.kill()
    deadline = time.monotonic() + 5
    while process_alive(process.pid) and time.monotonic() < deadline:
        time.sleep(0.01)
    assert not process_alive(process.pid)
    process.wait()


def test_a_call_that_names_the_project_leaves_a_note_with_the_client(path):
    mcp_server._initialize({"clientInfo": {"name": "some-agent"}})
    assert turns.agent_with_turn(path) is None
    call("project_info", project=str(path))
    note = turns.agent_with_turn(path)
    assert note["client"] == "some-agent" and note["pid"] == os.getpid() and note["busy"] is False
    assert sorted(item.name for item in path.parent.iterdir()) == ["config", "game.json"], "nothing beside the project"
    mcp_server._remove_notes()
    assert turns.agent_with_turn(path) is None


def test_calls_that_name_no_project_leave_no_note(path):
    call("list_boards")
    call("project_info", project=str(path.with_name("missing.json")))
    call("project_info", project=None)
    mcp_server._call_tool({"name": "project_info", "arguments": ["wrong"]})
    assert not turns.notes_folder().exists()


def test_during_a_call_the_note_says_busy(path, monkeypatch):
    seen = []
    function, *spec = mcp_server.TOOLS["project_info"]
    monkeypatch.setitem(mcp_server.TOOLS, "project_info", (lambda arguments: seen.append(turns.agent_with_turn(path)["busy"]) or {}, *spec))
    call("project_info", project=str(path))
    assert seen == [True]


def test_the_turn_ends_after_a_time_without_calls_but_not_in_the_middle_of_one(path):
    turns.write_note(path, turns.AGENT, busy=False)
    rewrite(path, turns.AGENT, time=time.time() - turns.TURN_SECONDS - 1)
    assert turns.agent_with_turn(path) is None and turns.agents(path), "still connected, no longer at work"
    rewrite(path, turns.AGENT, busy=True)
    assert turns.agent_with_turn(path)
    rewrite(path, turns.AGENT, time=time.time() - turns.BUSY_SECONDS - 1)
    assert turns.agent_with_turn(path) is None


def test_the_note_of_a_dead_process_does_not_count_and_goes_away(path):
    for role, question in ((turns.AGENT, turns.agent_with_turn), (turns.PERSON, turns.person_with_turn)):
        turns.write_note(path, role, busy=True)
        assert question(path)
        rewrite(path, role, pid=dead_pid())
        assert question(path) is None
    assert not list(turns.notes_folder().iterdir())


def test_what_a_crash_left_on_any_project_is_swept(path, tmp_path):
    turns.write_note(path, turns.AGENT, busy=True)
    rewrite(path, turns.AGENT, pid=dead_pid())
    turns.write_note(tmp_path / "other.json", turns.AGENT)
    turns.sweep()
    assert [json.loads(note.read_text())["pid"] for note in turns.notes_folder().iterdir()] == [os.getpid()]


def test_an_ide_that_stopped_writing_its_note_does_not_hold_the_project(path):
    turns.write_note(path, turns.PERSON, reason="unsaved")
    rewrite(path, turns.PERSON, time=time.time() - turns.STALE_SECONDS - 1)
    assert turns.person_with_turn(path) is None
    assert "isError" not in write(path)


def test_a_broken_note_or_a_folder_that_cannot_be_written_stops_nothing(path, monkeypatch, tmp_path):
    turns.write_note(path, turns.PERSON, reason="taken")
    turns._note_path(path, turns.PERSON).write_text("{")
    assert "isError" not in write(path)
    blocked = tmp_path / "file"
    blocked.write_text("")
    monkeypatch.setattr(turns, "config_dir", lambda: blocked)
    assert turns.write_note(path, turns.AGENT) is False
    assert "isError" not in call("project_info", project=str(path))


@pytest.mark.skipif(sys.platform == "win32", reason="links need a privilege")
def test_the_same_file_through_a_link_is_the_same_project(path, tmp_path):
    link = tmp_path / "link.json"
    link.symlink_to(path)
    turns.write_note(link, turns.AGENT)
    assert turns.agent_with_turn(path)
    assert turns.agent_with_turn(tmp_path / "other.json") is None


@pytest.mark.parametrize("reason, words", [("unsaved", "The project has unsaved changes in the IDE. Ask the person to save them."), ("taken", "taken over")])
def test_the_agent_does_not_write_while_the_person_has_the_turn(path, reason, words):
    before = file_revision(path)
    turns.write_note(path, turns.PERSON, reason=reason)
    answer = write(path)
    assert answer["isError"] and answer["structuredContent"]["error"] == "person_editing"
    assert answer["structuredContent"]["reason"] == reason and words in answer["structuredContent"]["message"]
    assert "Do not write the project file another way" in answer["content"][0]["text"]
    assert file_revision(path) == before
    turns.remove_note(path, turns.PERSON)
    assert "isError" not in write(path) and file_revision(path) != before


def test_reading_works_and_says_that_it_is_the_saved_version(path):
    turns.write_note(path, turns.PERSON, reason="unsaved")
    answer = call("project_info", project=str(path))
    assert "isError" not in answer and json.loads(answer["content"][0]["text"])["revision"] == file_revision(path)
    assert "saved version" in answer["content"][1]["text"]
    turns.write_note(path, turns.PERSON, reason="taken")
    assert len(call("project_info", project=str(path))["content"]) == 1


def test_two_agents_are_told_apart_by_the_revision_not_by_the_turn(path):
    revision = file_revision(path)
    turns.write_note(path, turns.AGENT, client="first")
    assert "isError" not in call("add_page", project=str(path), name="one", expected_revision=revision)
    late = call("add_page", project=str(path), name="two", expected_revision=revision)
    assert late["structuredContent"]["error"] == "revision_conflict"


def test_the_note_goes_away_with_the_server_ended_or_killed(path):
    mcp = "from copper_and_code_studio import mcp_server as m; m.is_enabled = lambda: True; m.serve()"
    request = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "project_info", "arguments": {"project": str(path)}}}) + "\n"
    for kill in (False, True):
        server = subprocess.Popen([sys.executable, "-c", mcp], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        server.stdin.write(request)
        server.stdin.flush()
        assert "revision" in server.stdout.readline()
        assert turns.agent_with_turn(path)["pid"] == server.pid
        if kill:
            server.kill()
        server.communicate()
        assert kill or not list(turns.notes_folder().iterdir())
        assert turns.agent_with_turn(path) is None


def test_the_instructions_explain_the_refusal():
    assert "person_editing" in mcp_server.INSTRUCTIONS
