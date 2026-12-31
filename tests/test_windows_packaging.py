from pathlib import Path

ROOT = Path(__file__).parents[1]


def test_windows_packaging_configuration():
    source = (ROOT / "packaging/build_windows_portable.sh").read_text(encoding="utf-8")
    for name in ("lvsim-runtime.exe", "lvsim-standalone.exe", "lvsim-onefile.exe", "mpy-cross.exe", "SDL2.dll", "liblvgl.a"):
        assert name in source
    assert "-mwindows" in source and "THIRD_PARTY.md" in source


def test_packages_carry_the_application_icon():
    portable = (ROOT / "packaging/build_windows_portable.sh").read_text(encoding="utf-8")
    assert "windres" in portable and "windows_launcher_icon.o" in portable
    assert (ROOT / "packaging/windows_launcher.rc").read_text(encoding="utf-8").startswith('1 ICON "icon.ico"')
    assert "copper_and_code_studio/icon.ico" in (ROOT / "packaging/copper-and-code-studio.spec").read_text(encoding="utf-8")


def test_windows_packages_leave_icu_to_windows():
    # Qt6Core imports unversioned names from the icuuc.dll of Windows: a bundled
    # ICU hides it and only exports versioned names, so Qt does not load.
    for name in ("build_windows_portable.sh", "windows-files.txt"):
        source = (ROOT / "packaging" / name).read_text(encoding="utf-8").lower()
        assert not any(word in source for word in ("icu4c", "icuuc72", "icuin", "icudt", "icu_archive")), name
    assert "ICU" not in (ROOT / "THIRD_PARTY.md").read_text(encoding="utf-8")


def test_windows_portable_bundles_msvc_runtime():
    source = (ROOT / "packaging/build_windows_portable.sh").read_text(encoding="utf-8")
    assert "vc_redist.x64.exe" in source
    assert "cabextract" in source
    assert "msvcp140.dll_amd64" in source
    assert '"$VC_RUNTIME"/*.dll_amd64' in source
    assert '"$OUT/python/$name"' in source


def test_packages_carry_the_runtime_of_programs_without_pages():
    """Run Program and Run in the Browser need runtime/program; the browser page needs runtime/web too."""
    portable = (ROOT / "packaging/build_windows_portable.sh").read_text(encoding="utf-8")
    assert 'runtime/program/*.py' in portable and 'cp -r "$ROOT/runtime/web"' in portable
    assert '"runtime/program"' in (ROOT / "packaging/copper-and-code-studio.spec").read_text(encoding="utf-8")
