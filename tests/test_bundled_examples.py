import json
from pathlib import Path
import shutil
import subprocess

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
    assert [str(path) for path in example_files(ROOT / "examples/1024x600/eim-01")] == ["README.md", "project.json"]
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
    assert sorted(path.name for path in entry.parent.iterdir()) == [LICENSE_FILE, "README.md", "project.json"]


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
    sections = [action.text() for action in actions if action.text() and (action.isSeparator() or not action.isEnabled())]  # on a Mac an entry off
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


def test_every_example_of_the_set_has_a_readme():
    for example in BUNDLED:
        assert (ROOT / "examples" / example.folder / "README.md").is_file(), example.folder


def test_each_copy_is_a_project_of_its_own(tmp_path):
    """With the id of the example two copies would be one app on a board: Save As gives a new id for the same reason."""
    forecast = BUNDLED[0]
    source = ROOT / "examples" / forecast.folder / forecast.entry
    original = json.loads(source.read_text(encoding="utf-8"))["projectId"]
    first = copy_example(forecast, tmp_path / "one", ROOT)
    second = copy_example(forecast, tmp_path / "two", ROOT)
    ids = [json.loads(entry.read_text(encoding="utf-8"))["projectId"] for entry in (first, second)]
    assert len({original, *ids}) == 3 and all(len(value) == 32 for value in ids)
    # Only the id changed: with the old one back, the copy is the example byte for byte.
    assert first.read_bytes().replace(ids[0].encode(), original.encode()) == source.read_bytes()
    assert Project.load(first).projectId == ids[0]


def test_the_other_resolution_is_not_a_copy_of_the_example(tmp_path):
    """Forecast and Clock have one name at both resolutions: the display tells them apart."""
    for name in ("forecast", "clock"):
        small = next(example for example in BUNDLED if example.folder == f"480x480/{name}")
        large = next(example for example in BUNDLED if example.folder == f"1024x600/{name}")
        entry = copy_example(small, tmp_path / name, ROOT)
        assert bundled.is_copy_of(small, entry, ROOT) and not bundled.is_copy_of(large, entry, ROOT)


def test_readmes_of_a_copy_link_the_other_examples_on_github(tmp_path):
    base = f"https://github.com/Copper-And-Code/copper-and-code-studio/blob/v{__version__}/"
    forecast = BUNDLED[0]
    copy_example(forecast, tmp_path / "copy", ROOT)
    text = (tmp_path / "copy/README.md").read_text(encoding="utf-8")
    assert "](../" not in text
    assert f"]({base}examples/480x480/settings/README.md#the-home-menu-of-the-board)" in text
    assert f"]({base}examples/1024x600/forecast/README.md)" in text and "](https://open-meteo.com/)" in text
    # In the repository the links stay relative, and a package gets the same text as a copy.
    assert "](../settings/README.md)" in (ROOT / "examples/480x480/forecast/README.md").read_text(encoding="utf-8")
    stage(tmp_path / "package", ROOT)
    for readme in (tmp_path / "package").rglob("README.md"):
        assert "](../" not in readme.read_text(encoding="utf-8"), readme
    eim = (tmp_path / "package/480x480/eim-01/README.md").read_text(encoding="utf-8")
    assert f"]({base}docs/case-study-eim-01.md)" in eim
    assert bundled.portable_links("[up](../../../../outside.md) [in](notes.md)", "shell") == "[up](../../../../outside.md) [in](notes.md)"


@pytest.mark.skipif(shutil.which("git") is None, reason="git not installed")
def test_a_package_takes_only_the_files_git_tracks(tmp_path):
    """A note left in an example folder must not reach a package."""
    repository = tmp_path / "repository"
    stage(repository / "examples", ROOT)  # the set, as files of a new repository
    shutil.move(repository / "examples" / LICENSE_FILE, repository / LICENSE_FILE)
    subprocess.run(["git", "init", "-q", str(repository)], check=True)
    subprocess.run(["git", "-C", str(repository), "add", "-A"], check=True)
    (repository / "examples/shell/notes.txt").write_text("mine", encoding="utf-8")
    skipped = []
    copied = stage(tmp_path / "package", repository, skipped=skipped)
    assert skipped == [Path("shell/notes.txt")] and Path("shell/notes.txt") not in copied
    assert not (tmp_path / "package/shell/notes.txt").exists() and (tmp_path / "package/shell/shell.py").is_file()
    # An example whose file git does not track is an error, not a package without it.
    subprocess.run(["git", "-C", str(repository), "rm", "-q", "--cached", "examples/1024x600/bricks/project.json"], check=True)
    with pytest.raises(FileNotFoundError, match="not tracked by git"):
        stage(tmp_path / "untracked", repository)
    # Without a repository around it (a source archive) the folder is taken as it is.
    shutil.rmtree(repository / ".git")
    assert Path("shell/notes.txt") in stage(tmp_path / "archive", repository)
    # The same inside another repository, whose index knows nothing of these files.
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    assert Path("shell/notes.txt") in stage(tmp_path / "archive-in-a-repository", repository)


def test_unsaved_changes_are_asked_about_once(qtbot, tmp_path, monkeypatch):
    from copper_and_code_studio.ui.main_window import MainWindow

    window = MainWindow()
    qtbot.addWidget(window)
    window.add_page()
    assert window.document.modified
    questions = []

    def discard(*arguments, **options):
        questions.append(arguments[2])
        return QMessageBox.Discard

    monkeypatch.setattr(QMessageBox, "question", discard)
    eim = next(example for example in BUNDLED if example.folder == "1024x600/eim-01")
    entry = window.open_example(eim, tmp_path / "EIM-01")
    assert entry is not None and Path(window.document.path) == entry
    assert questions == ["Save changes?"]
    # Cancel there: nothing is copied and the project stays.
    window.add_page()
    monkeypatch.setattr(QMessageBox, "question", lambda *arguments, **options: QMessageBox.Cancel)
    assert window.open_example(eim, tmp_path / "again") is None
    assert not (tmp_path / "again").exists() and Path(window.document.path) == entry


def test_no_readme_of_the_examples_has_a_relative_link_to_nothing():
    """In the repository a relative link must reach a file; in a copy portable_links() turns them into addresses."""
    import re

    broken = []
    for readme in sorted((ROOT / "examples").rglob("README.md")):
        for match in re.finditer(r"\]\(([^)\s#]+)(#[^)\s]*)?\)", readme.read_text(encoding="utf-8")):
            target = match.group(1)
            if not re.match(r"[a-z]+:", target) and not (readme.parent / target).exists():
                broken.append(f"{readme.relative_to(ROOT)}: {target}")
    assert not broken


def test_the_dialog_refuses_a_relative_folder(qtbot, monkeypatch):
    from copper_and_code_studio.ui.main_examples import CopyExampleDialog

    warnings = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *arguments, **options: warnings.append(arguments[2]))
    dialog = CopyExampleDialog(None, BUNDLED[0], Path("/tmp/Forecast-480x480"))
    qtbot.addWidget(dialog)
    dialog.folder.setText("examples/Forecast")
    dialog._accept()
    assert len(warnings) == 1 and "examples/Forecast is not a full path" in warnings[0] and dialog.result() == 0
    dialog.folder.setText("~nobody-of-this-name-xyz/Forecast")  # pathlib raises for it: the warning comes instead
    dialog._accept()
    assert len(warnings) == 2 and dialog.result() == 0
    warnings.clear()
    dialog.folder.setText(str(Path.home() / "Forecast"))
    dialog._accept()
    assert not warnings and dialog.result() == 1


def test_eim_01_has_its_brand_in_english_at_both_resolutions():
    """The app translates its texts from English: an Italian text in the project stayed Italian in English too."""
    for size in ("480x480", "1024x600"):
        text = (ROOT / "examples" / size / "eim-01/project.json").read_text(encoding="utf-8")
        assert '"text": "ECOSYSTEM"' in text and '"text": "ECOSISTEMA"' not in text
        assert json.loads(text)["projectName"] == "EIM-01 — Ecosystem Industrial Monitor"
