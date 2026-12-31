"""packaging/loaded_libraries.py: what the loader did not find while the AppImage ran on a bare Ubuntu."""

import importlib.util
from pathlib import Path
import re

import pytest

ROOT = Path(__file__).parents[1]
# By its path: "packaging" is also the name of a package of PyPI.
spec = importlib.util.spec_from_file_location("loaded_libraries", ROOT / "packaging/loaded_libraries.py")
loaded = importlib.util.module_from_spec(spec)
spec.loader.exec_module(loaded)


def log(program, *libraries):
    """What LD_DEBUG=libs writes: each library, and the files tried for it."""
    lines = []
    for library in libraries:
        lines += [f"find library={library} [0]; searching", " search path=/package/tls:/package\t\t(LD_LIBRARY_PATH)", f"  trying file=/package/tls/{library}", f"  trying file=/package/{library}", ""]
    lines.insert(5, f"initialize program: /package/{program}")
    return "".join(f"       42:\t{line}\n" for line in lines)


def test_a_library_is_found_when_one_of_the_files_tried_is_there():
    program, found, missing = loaded.read_log(log("studio", "liba", "libgone", "libb"), {"/package/liba", "/package/libb"})
    assert (program, found, missing) == ("studio", {"liba", "libb"}, {"libgone"})


def test_a_library_looked_for_twice_and_found_once_is_not_missing():
    text = log("studio", "liba") + log("studio", "liba").replace("/package/", "/elsewhere/")
    assert loaded.read_log(text, {"/elsewhere/liba"})[1:] == ({"liba"}, set())


def test_a_search_cut_short_says_nothing():
    """The self-test stopped a simulator while it was loading: the library is in the package."""
    whole = log("lvsim-runtime", "liba", "libcut")
    cut = whole[: whole.index("trying file=/package/tls/libcut")]
    assert loaded.read_log(cut, {"/package/liba"}) == ("lvsim-runtime", {"liba"}, set())
    # Without the library the loader gives up after the last file, and the search is whole.
    assert loaded.read_log(whole, {"/package/liba"})[2] == {"libcut"}


@pytest.fixture
def results(tmp_path):
    """The results of a trial in which everything went well."""
    for run in loaded.RUNS:
        (tmp_path / run / "log").mkdir(parents=True)
        (tmp_path / run / "result").write_text("passed\n")
        (tmp_path / run / "log/of.1").write_text(log("copper-and-code-studio", *sorted(loaded.LIBRARIES)))
    (tmp_path / "hidden/log/of.2").write_text(log("lvsim-runtime", "libSDL2-2.0.so.0"))
    (tmp_path / "there.txt").write_text("".join(f"/package/{name}\n" for name in loaded.LIBRARIES))
    (tmp_path / "desk").mkdir()
    (tmp_path / "desk/sound.raw").write_bytes(b"\0\0\x10\x20\0")
    return tmp_path


def test_a_trial_that_went_well_has_no_problems(results):
    assert loaded.problems(results, {}) == ([], [])


def test_a_library_not_found_is_a_problem_unless_it_is_optional(results):
    (results / "x11/log/of.3").write_text(log("copper-and-code-studio", "libpipewire-0.3.so.0", "libgone.so.1"))
    assert loaded.problems(results, {"libpipewire-0.3.so.0": "the reason"}) == (["not found: libgone.so.1  asked by copper-and-code-studio"], ["libpipewire-0.3.so.0"])


@pytest.mark.parametrize(
    "file, content, problem",
    [
        ("wayland/result", "failed: 1", "the IDE on Wayland did not pass"),
        ("desk/sound.raw", "\0\0\0\0", "no sound of the simulator"),
        ("hidden/log/of.2", "", "never started, so the log proves nothing: lvsim-runtime"),
    ],
)
def test_a_trial_that_did_not_try_what_it_should_proves_nothing(results, file, content, problem):
    (results / file).write_text(content)
    assert [line for line in loaded.problems(results, {})[0] if line.startswith(problem)]


def test_no_results_are_not_a_success(tmp_path):
    assert len(loaded.problems(tmp_path, {})[0]) == len(loaded.RUNS) + len(loaded.PROGRAMS) + len(loaded.LIBRARIES) + 1


def test_every_optional_library_has_a_reason_and_is_not_in_the_package():
    optional = loaded.read_list(loaded.OPTIONAL)
    carried = {Path(name).name for name in loaded.read_list(ROOT / "packaging/linux-files.txt")}
    assert [name for name, reason in optional.items() if len(reason) < 20 or name in carried] == []


def test_the_bare_ubuntu_is_the_one_of_the_build_and_has_nothing_that_would_hide_a_missing_library():
    script = (ROOT / "packaging/check_appimage.sh").read_text(encoding="utf-8")
    assert "s/^IMAGE=//p" in script and "LD_DEBUG=libs" in script
    bare = re.search(r"^BARE=\((.*)\)$", script, re.MULTILINE).group(1)
    assert not re.search(r"gtk|qt|sdl|wayland|pulse|pipewire|asound|desktop", bare)
