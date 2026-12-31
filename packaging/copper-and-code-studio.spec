from pathlib import Path
import re
import shutil
import sys

from PyInstaller.depend.bindepend import resolve_library_path
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

root = Path(SPECPATH).parent

# The examples of File → Open Example, without the files of the tests: see copper_and_code_studio/core/examples.py.
sys.path.insert(0, str(root))
from copper_and_code_studio.core.examples import stage  # noqa: E402

examples = root / "build/examples-bundle"
shutil.rmtree(examples, ignore_errors=True)
skipped = []
stage(examples, root, skipped=skipped)
for path in skipped:
    print(f"left out, not tracked by git: examples/{path.as_posix()}")

datas = [
    (str(root / "copper_and_code_studio/gen/widgets.json"), "copper_and_code_studio/gen"),
    (str(root / "copper_and_code_studio/gen/completion.json"), "copper_and_code_studio/gen"),
    (str(root / "copper_and_code_studio/translations"), "copper_and_code_studio/translations"),
    (str(root / "copper_and_code_studio/boards"), "copper_and_code_studio/boards"),
    (str(root / "copper_and_code_studio/blocks"), "copper_and_code_studio/blocks"),
    (str(root / "copper_and_code_studio/icon.ico"), "copper_and_code_studio"),
    (str(root / "runtime/out/lvsim-runtime"), "runtime/out"),
    (str(root / "runtime/out/mpy-cross"), "runtime/out"),
    (str(root / "runtime/out-web/micropython.mjs"), "runtime/out-web"),
    (str(root / "runtime/out-web/micropython.wasm"), "runtime/out-web"),
    (str(root / "runtime/web"), "runtime/web"),
    (str(root / "runtime/out/lvsim-onefile"), "runtime/out"),
    (str(root / "runtime/out-win64/lvsim-onefile.exe"), "runtime/out-win64"),  # games for Windows built on Linux
    (str(root / "runtime/display_driver.py"), "runtime"),
    (str(root / "runtime/program"), "runtime/program"),  # programs without pages in the simulator
    (str(root / "native/lvsim"), "native/lvsim"),
    # Only what is needed to build the C target: no tests, demos, documentation or scripts.
    (str(root / ".reference/omnipython-lvgl/lvgl/src"), ".reference/omnipython-lvgl/lvgl/src"),
    (str(root / ".reference/omnipython-lvgl/lvgl/include"), ".reference/omnipython-lvgl/lvgl/include"),  # the headers, since LVGL 9.6
    *[(str(root / ".reference/omnipython-lvgl/lvgl" / name), ".reference/omnipython-lvgl/lvgl") for name in ("lvgl.h", "lvgl_private.h", "lv_version.h", "LICENCE.txt", "COPYRIGHTS.md")],
    (str(root / ".reference/omnipython-lvgl/lv_conf.h"), ".reference/omnipython-lvgl"),
    (str(root / "docs/target.md"), "docs"),
    (str(root / "docs/boards.md"), "docs"),
    (str(root / "docs/boards.it.md"), "docs"),
    (str(root / "packaging/NOTICE.txt"), "share/doc/copper-and-code-studio"),
    (str(root / "LICENSE"), "share/doc/copper-and-code-studio"),
    (str(root / "LICENSE-MIT.txt"), "share/doc/copper-and-code-studio"),
    (str(root / "LICENSING.md"), "share/doc/copper-and-code-studio"),
    (str(root / "packaging/licenses"), "share/doc/copper-and-code-studio/licenses"),
    (str(root / "copper_and_code_studio/gen/output/licenses"), "copper_and_code_studio/gen/output/licenses"),
    (str(root / "copper_and_code_studio/gen/output/licenses-unix"), "copper_and_code_studio/gen/output/licenses-unix"),
    (str(root / "copper_and_code_studio/gen/output/licenses-windows"), "copper_and_code_studio/gen/output/licenses-windows"),
    (str(root / "THIRD_PARTY.md"), "share/doc/copper-and-code-studio"),
    (str(examples), "examples"),
]

analysis = Analysis(
    [str(root / "packaging/launcher.py")],
    pathex=[str(root)],
    binaries=[],
    datas=datas + collect_data_files("esptool"),  # the stub flashers esptool sends to the chip
    hiddenimports=collect_submodules("mpremote") + collect_submodules("qtawesome") + collect_submodules("esptool"),  # esptool: Device → Install Firmware
    hookspath=[],
    runtime_hooks=[],
    excludes=["pytest", "hypothesis", "freetype", "uharfbuzz"],  # the last two: fontconv.py uses them on a Mac only
    noarchive=False,
)
# The PyInstaller hook adds every QtAwesome font: the others have different licences and are not needed.
analysis.datas = [item for item in analysis.datas if "qtawesome/fonts" not in item[0].replace("\\", "/") or "materialdesignicons6" in item[0]]
# Qt modules and plugins Studio does not use, with the libraries only they need: PyInstaller's hooks and the
# optional imports of QtPy bring them. What remains is written in linux-files.txt. The GTK 3 plugin stays, it
# says whether the desktop is light or dark, and so does CUPS, for printing. libQt6Concurrent stays without its
# Python module: libQt6Multimedia, the sound of the simulator, does not load without it.
unused = re.compile(r"""(^|/)(
    Qt(Concurrent|DataVisualization|MultimediaWidgets|OpenGL|OpenGLWidgets)\.abi3\.so
  | libQt6(DataVisualization|EglFSDeviceIntegration|EglFsKms\w*|MultimediaWidgets|OpenGLWidgets|Pdf|Qml\w*|Quick|VirtualKeyboard\w*)\.so\.6
  | plugins/(egldeviceintegrations|generic|networkinformation)/.*
  | plugins/imageformats/libqpdf\.so | plugins/platforminputcontexts/libqtvirtualkeyboardplugin\.so
  | plugins/platforms/libq(eglfs|linuxfb|minimal|minimalegl|vkkhrdisplay|vnc)\.so
    # FFmpeg: Studio plays its tones with QAudioSink, which does not need it. libbz2.so.1 is a second copy, for FFmpeg.
  | plugins/multimedia/libffmpegmediaplugin\.so | lib(avcodec|avformat|avutil|swresample|swscale)\.so\.\d+ | libQt6FFmpegStub.* | libbz2\.so\.1
    # Of the system's libxcb, which PyInstaller leaves to the system: nothing in the package uses them.
  | libXau\.so\.6 | libXdmcp\.so\.6 | libbsd\.so\.0 | libmd\.so\.0
)$""", re.VERBOSE)
analysis.binaries = [item for item in analysis.binaries if not unused.search(item[0])]
analysis.datas = [item for item in analysis.datas if not unused.search(item[0])]
# PyInstaller leaves the whole of libwayland to the system. The client has to be the system's, because it goes with
# the graphics driver. These two only help SDL2, GTK and Qt, and a computer can be without them: there the simulator
# did not start, nor the IDE on Wayland.
analysis.binaries += [(name, resolve_library_path(name), "BINARY") for name in ("libwayland-cursor.so.0", "libwayland-egl.so.1")]
pyz = PYZ(analysis.pure)
exe = EXE(pyz, analysis.scripts, [], exclude_binaries=True, name="copper-and-code-studio", console=False)
collection = COLLECT(exe, analysis.binaries, analysis.datas, name="copper-and-code-studio")
