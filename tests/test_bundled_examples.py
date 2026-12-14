import json
from pathlib import Path

import pytest
from PySide6.QtWidgets import QMessageBox

from copper_and_code_studio import __version__
from copper_and_code_studio.core import examples as bundled
from copper_and_code_studio.core.examples import BUNDLED, GROUPS, LICENSE_FILE, bundled_examples, copy_example, default_destination, example_files, left_out, more_examples_url, stage
from copper_and_code_studio.core.i18n import catalog
from copper_and_code_studio.core.model import Project

ROOT = Path(__file__).parents[1]


def test_the_set_is_in_the_repository_in_its_groups():
    assert [example.folder for example in bundled_examples(ROOT)] == [example.folder for example in BUNDLED]
    assert {example.group for example in BUNDLED} <= set(GROUPS)
    assert {example.name for example in BUNDLED} == {"Forecast", "Clock", "EIM-01", "Bricks", "Shell"}
    assert [example.folder for example in BUNDLED if example.is_program] == ["shell"]


def test_test_files_are_left_out_and_the_rest_travels():
    assert left_out("visual/1024x600/main.png") and left_out("build/board/x/ui.py") and left_out("dist/Bricks-web/index.html")
    assert left_out("demo.json") and left_out("showreel.toml") and left_out("showreel-short.toml")
    assert not left_out("project.json") and not left_out("README.md") and not left_out("OFL.txt") and not left_out("shell.py")
    assert [str(path) for path in example_files(ROOT / "examples/1024x600/eim-01")] == ["project.json"]
    shell = {str(path) for path in example_files(ROOT / "examples/shell")}
    assert {"shell.py", "OFL.txt", "README.md", "ansifont.py"} <= shell and "demo.json" not in shell


def test_stage_copies_the_set_with_the_licences(tmp_path):
    copied = stage(tmp_path / "examples", ROOT)
    assert (tmp_path / "examples" / LICENSE_FILE).read_text(encoding="utf-8") == (ROOT / LICENSE_FILE).read_text(encoding="utf-8")
    assert (tmp_path / "examples/shell/OFL.txt").is_file()
    assert not any(left_out(path) for path in copied)
    for example in BUNDLED:
        assert (tmp_path / "examples" / example.folder / example.entry).is_file()
    # A package reads its own set, and a copy made from it carries the MIT text too.
    assert [example.folder for example in bundled_examples(tmp_path)] == [example.folder for example in BUNDLED]
    entry = copy_example(BUNDLED[0], tmp_path / "copy", tmp_path)
    assert (tmp_path / "copy" / LICENSE_FILE).is_file() and Project.load(entry).projectName


def test_a_copy_never_goes_over_a_folder(tmp_path):
    (tmp_path / "Bricks").mkdir()
    bricks = next(example for example in BUNDLED if example.name == "Bricks")
    with pytest.raises(FileExistsError):
        copy_example(bricks, tmp_path / "Bricks", ROOT)
    entry = copy_example(bricks, tmp_path / "Bricks-1024x600", ROOT)
    assert sorted(path.name for path in entry.parent.iterdir()) == [LICENSE_FILE, "project.json"]


def test_destination_and_github_link():
    forecast = BUNDLED[0]
    assert default_destination(Path("/home/u/Documents"), forecast) == Path("/home/u/Documents/Copper and Code Studio/examples/Forecast-480x480")
    assert default_destination(Path("/d"), BUNDLED[-1]).name == "Shell"
    assert more_examples_url() == f"https://github.com/Copper-And-Code/copper-and-code-studio/tree/v{__version__}/examples"


def test_menu_texts_are_translated():
    texts = {example.description for example in BUNDLED} | set(GROUPS) | {"Open Example", "More Examples on GitHub", "Copy and Open"}
    assert not texts - set(catalog("it"))


def test_forecast_readmes_name_the_service_and_its_terms():
    for size in ("480x480", "1024x600"):
        text = (ROOT / "examples" / size / "forecast/README.md").read_text(encoding="utf-8")
        for words in ("api.open-meteo.com", "geocoding-api.open-meteo.com", "CC BY 4.0", "non-commercial", "https://open-meteo.com/en/terms", "weather/README.md"):
            assert words in text, (size, words)
    assert "forecast/README.md" in (ROOT / "examples/480x480/weather/README.md").read_text(encoding="utf-8")


def test_the_menu_lists_the_set_and_opens_a_copy(qtbot, tmp_path, monkeypatch):
    from copper_and_code_studio.ui.main_window import MainWindow

    window = MainWindow()
    qtbot.addWidget(window)
    window.examples_menu.aboutToShow.emit()
    actions = window.examples_menu.actions()
    sections = [action.text() for action in actions if action.isSeparator() and action.text()]
    assert sections == list(GROUPS)
    assert [action.data() for action in actions if action.data()] == [example.folder for example in BUNDLED]
    assert actions[-1].text() == "More Examples on GitHub"
    eim = next(example for example in BUNDLED if example.folder == "1024x600/eim-01")
    entry = window.open_example(eim, tmp_path / "EIM-01")
    assert entry == tmp_path / "EIM-01/project.json" and Path(window.document.path) == entry
    assert "Example EIM-01 copied to" in window.output.toPlainText()  # written after the project opened
    assert window.document.project.projectName == json.loads((ROOT / "examples/1024x600/eim-01/project.json").read_text(encoding="utf-8"))["projectName"]
    # Asked again: the folder is there, it is never written over; the answer Cancel leaves it as it is.
    before = entry.read_bytes()
    monkeypatch.setattr(QMessageBox, "question", lambda *arguments, **options: QMessageBox.Cancel)
    assert window.open_example(eim, tmp_path / "EIM-01") is None
    assert entry.read_bytes() == before


def test_the_shell_is_copied_and_offered_to_run(qtbot, tmp_path, monkeypatch):
    from copper_and_code_studio.ui.main_window import MainWindow

    window = MainWindow()
    qtbot.addWidget(window)
    runs = []
    monkeypatch.setattr(window, "run_program", lambda entry=None, upload=True: runs.append(entry))
    monkeypatch.setattr(QMessageBox, "question", lambda *arguments, **options: QMessageBox.Yes)
    monkeypatch.setattr(QMessageBox, "information", lambda *arguments, **options: QMessageBox.Ok)
    shell = next(example for example in BUNDLED if example.is_program)
    entry = window.open_example(shell, tmp_path / "Shell")
    assert entry == tmp_path / "Shell/shell.py" and (tmp_path / "Shell/OFL.txt").is_file()
    assert window.files_panel.folder == (tmp_path / "Shell").resolve()
    assert runs == ([] if bundled.sys.platform == "win32" else [entry])


def test_a_failed_copy_leaves_no_folder(tmp_path, monkeypatch):
    calls = []

    def copy_then_fail(source, target):
        calls.append(target)
        if len(calls) == 2:
            raise OSError("disk full")
        return bundled.shutil.copyfile(source, target)

    monkeypatch.setattr(bundled.shutil, "copy2", copy_then_fail)
    with pytest.raises(OSError):
        copy_example(BUNDLED[0], tmp_path / "Forecast", ROOT)
    assert not (tmp_path / "Forecast").exists()


def test_only_a_copy_of_the_example_is_opened_again(tmp_path):
    clock = next(example for example in BUNDLED if example.folder == "480x480/clock")
    forecast = BUNDLED[0]
    entry = copy_example(clock, tmp_path / "Clock", ROOT)
    assert bundled.is_copy_of(clock, entry, ROOT)
    assert not bundled.is_copy_of(forecast, entry, ROOT)  # another project in the folder chosen
    assert not bundled.is_copy_of(clock, tmp_path / "missing/project.json", ROOT)


def test_the_dialog_refuses_an_empty_folder(qtbot, monkeypatch):
    from copper_and_code_studio.ui.main_examples import CopyExampleDialog

    warnings = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *arguments, **options: warnings.append(arguments))
    dialog = CopyExampleDialog(None, BUNDLED[0], Path("/tmp/Forecast-480x480"))
    qtbot.addWidget(dialog)
    dialog.folder.setText("  ")
    dialog._accept()
    assert warnings and dialog.result() == 0
