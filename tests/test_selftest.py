import json
import subprocess
import sys

from copper_and_code_studio.selftest.report import FAILED, PASSED, SKIPPED, Report


def test_report_counts_and_fails_when_a_step_failed(tmp_path):
    lines = []
    report = Report(tmp_path / "ok", lines.append)
    report.scenario("One")
    report.add("One", "first", PASSED, 0.5)
    assert report.finish(["header"])
    assert "RESULT: PASSED" in lines and (tmp_path / "ok/report.txt").read_text().startswith("header\n")

    report = Report(tmp_path / "bad", lines.append)
    assert not report.succeeded  # a run without steps proved nothing
    report.add("One", "first", PASSED)
    report.add("One", "second", FAILED, 1, "expected 1, found 2", ["one-02-ide.png"])
    report.add("One", "the rest of this scenario", SKIPPED)
    assert not report.finish([])
    text = (tmp_path / "bad/report.txt").read_text()
    assert "FAILED    1.00 s  second" in text and "expected 1, found 2" in text and "picture: one-02-ide.png" in text
    assert "1 passed, 1 failed, 1 skipped" in text and "RESULT: FAILED" in text
    stored = json.loads((tmp_path / "bad/report.json").read_text())
    assert stored["result"] == FAILED and [step["outcome"] for step in stored["steps"]] == [PASSED, FAILED, SKIPPED]


def test_the_settings_of_the_person_are_not_touched(tmp_path):
    """The settings go in the folder of the run, on the systems that do not keep them in files too."""
    code = """if True:
        import sys
        from pathlib import Path
        from PySide6.QtCore import QSettings
        from copper_and_code_studio.selftest.runner import isolate_settings
        from copper_and_code_studio.ui.app_settings import app_settings
        before = app_settings()
        assert before.format() == QSettings.NativeFormat
        isolate_settings(sys.argv[1])
        during = app_settings()
        assert during.format() == QSettings.IniFormat and Path(sys.argv[1]) in Path(during.fileName()).parents
        """
    done = subprocess.run([sys.executable, "-c", code, str(tmp_path)], capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr


def run(tmp_path, *arguments):
    return subprocess.run([sys.executable, "-m", "copper_and_code_studio", "selftest", *arguments], cwd=tmp_path, capture_output=True, text=True, timeout=180)


def test_selftest_lists_and_refuses_unknown_scenarios(tmp_path):
    listed = run(tmp_path, "--list")
    assert listed.returncode == 0
    assert [line.split()[0] for line in listed.stdout.splitlines()] == ["tour", "save", "pages", "resolution", "assets", "modules", "components", "errors", "blocks", "files", "program", "board", "plain-board", "settings", "examples"]
    unknown = run(tmp_path, "nothing")
    assert unknown.returncode == 2 and "Unknown scenario: nothing" in unknown.stdout
    assert not list(tmp_path.iterdir())  # neither wrote a report


def test_selftest_runs_every_scenario_in_the_real_ide(tmp_path):
    result = run(tmp_path, "--output", "report")  # a relative folder, as a CI job gives
    text = (tmp_path / "report/report.txt").read_text()
    assert result.returncode == 0, result.stdout + result.stderr
    assert "RESULT: PASSED" in text and "0 failed, 0 skipped" in text
    assert "Touch the button in the simulator: the handler runs and the screen changes" in text
    assert text.count("\n== ") == 15  # every scenario ran
    assert "Device → Upload Files…: add a folder, upload it to /flash" in text  # on a board kept in memory
    assert "Run → Run Program…: the terminal alone, and no lvgl" in text or sys.platform.startswith("win")
    assert "1024×600, Bricks: it starts in the simulator" in text  # the bundled examples, read from the repository
    assert (tmp_path / "report/work/save/saved.json").exists()
    assert not list((tmp_path / "report").glob("*.png"))  # pictures are taken only of what failed
