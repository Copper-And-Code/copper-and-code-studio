"""Device → Install Firmware: the firmware of each board, its download and checks, the commands, and
the dialog running them. No board and no real tool: esptool, dfu-util and the UF2 drive are stand-ins."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys

import pytest
from PySide6.QtWidgets import QMessageBox

from copper_and_code_studio.core.boards import builtin_profiles
from copper_and_code_studio.device import firmware
from copper_and_code_studio.ui import firmware_dialog
from copper_and_code_studio.ui.firmware_dialog import InstallFirmwareDialog

# The files of the release v0.1.16 of the board repository.
RELEASE_FILES = {
    "DEV190806042-v0.1.16.dfu", "ESP32_4848S040-v0.1.16.bin", "FK743M5-XIH6-v0.1.16.dfu", "JC1060P470-v0.1.16.bin",
    "STM32H7_CORE-V10-v0.1.16.dfu",
    "STM32H7_CORE-V13-v0.1.16.dfu", "WAVESHARE_RP2350_TOUCH_LCD_4-v0.1.16.uf2",
}
HEADS = {firmware.ESPTOOL: b"\xe9\x03\x02\x4f", firmware.DFU: b"DfuSe\x01", firmware.UF2: b"UF2\nWQ]\x9e"}


def image(folder, name, method, size=4096):
    path = Path(folder) / name
    path.write_bytes(HEADS[method] + bytes(size - len(HEADS[method])))
    return path


def test_every_board_with_a_firmware_is_a_board_of_the_ide_and_its_file_is_in_the_release():
    ids = {profile["id"] for profile in builtin_profiles()}
    assert set(firmware.BOARDS) <= ids
    assert {firmware.plan_for(profile_id)["file"] for profile_id in firmware.BOARDS} == RELEASE_FILES
    assert firmware.plan_for("stm32f769i_disco_800x480") is None      # no firmware in the releases yet
    assert firmware.plan_for("esp32_4848s040_480", "v0.2.0")["file"] == "ESP32_4848S040-v0.2.0.bin"


def test_the_download_is_checked_against_the_sums_of_the_release_and_kept(tmp_path):
    plan = firmware.plan_for("esp32_4848s040_480")
    data = HEADS[firmware.ESPTOOL] + b"firmware"
    asked = []

    def download(url, sums=f"{hashlib.sha256(data).hexdigest()}  {plan['file']}\n"):
        asked.append(url)
        return sums.encode() if url.endswith("SHA256SUMS") else data
    path = firmware.fetch(plan, tmp_path, download, say=lambda _text: None)
    assert path.read_bytes() == data and path.parent.name == plan["release"]
    assert asked == [firmware.release_url(plan, "SHA256SUMS"), firmware.release_url(plan)]
    assert firmware.fetch(plan, tmp_path, lambda _url: pytest.fail("downloaded again"), say=lambda _text: None) == path
    other = tmp_path / "other"
    with pytest.raises(firmware.FirmwareError, match="not the one of the release"):
        firmware.fetch(plan, other, lambda url: download(url, "0" * 64 + f"  {plan['file']}\n"), say=lambda _text: None)
    with pytest.raises(firmware.FirmwareError, match="not in the SHA256SUMS"):
        firmware.fetch(plan, other, lambda url: download(url, "0" * 64 + "  another.bin\n"), say=lambda _text: None)
    assert not list(other.rglob("*.bin")) and not list(other.rglob("*.part"))

    def offline(_url):
        raise OSError("no network")
    with pytest.raises(firmware.FirmwareError, match="download failed"):
        firmware.fetch(plan, other, offline, say=lambda _text: None)


def test_a_wrong_file_is_refused_before_the_board_is_touched(tmp_path):
    for method, suffix in firmware.SUFFIXES.items():
        firmware.check_file(image(tmp_path, f"good{suffix}", method), method)
    with pytest.raises(firmware.FirmwareError, match="takes a .dfu file"):
        firmware.check_file(image(tmp_path, "esp.bin", firmware.ESPTOOL), firmware.DFU)
    with pytest.raises(firmware.FirmwareError, match="not an ESP32 image"):
        firmware.check_file(image(tmp_path, "uf2.bin", firmware.UF2), firmware.ESPTOOL)
    with pytest.raises(firmware.FirmwareError, match="not a DfuSe file"):
        firmware.check_file(image(tmp_path, "plain.dfu", firmware.ESPTOOL), firmware.DFU)
    with pytest.raises(firmware.FirmwareError, match="not a UF2 file"):
        firmware.check_file(image(tmp_path, "plain.uf2", firmware.DFU), firmware.UF2)
    with pytest.raises(firmware.FirmwareError, match="not found"):
        firmware.check_file(tmp_path / "missing.uf2", firmware.UF2)


def test_the_commands_of_each_board():
    esp = firmware.plan_for("esp32_4848s040_480")
    tool = firmware.esptool_command()
    assert firmware.commands(esp, "fw.bin", "/dev/ttyUSB0") == [[*tool, "--chip", "esp32s3", "-p", "/dev/ttyUSB0", "-b", "460800", "write_flash", "0x0", "fw.bin"]]
    erased = firmware.commands(esp, "fw.bin", "COM3", erase=True)
    assert erased[0] == [*tool, "--chip", "esp32s3", "-p", "COM3", "erase_flash"] and erased[1][-2:] == ["0x0", "fw.bin"]
    p4 = firmware.commands(firmware.plan_for("jc1060p470_1024x600"), "fw.bin", "COM3")      # the image of an ESP32-P4 starts at 0x2000
    assert p4 == [[*tool, "--chip", "esp32p4", "-p", "COM3", "-b", "460800", "write_flash", "0x2000", "fw.bin"]]
    with pytest.raises(firmware.FirmwareError, match="serial port"):
        firmware.commands(esp, "fw.bin", "")
    dfu = firmware.plan_for("stm32h7_core_v1_0_1024x600")
    assert firmware.commands(dfu, "fw.dfu", dfu="/usr/bin/dfu-util") == [["/usr/bin/dfu-util", "-a", "0", "-d", "0483:df11", "-D", "fw.dfu"]]
    assert firmware.commands(firmware.plan_for("waveshare_rp2350_touch_lcd_4_480"), "fw.uf2") == []
    assert firmware.bootloader_command("/dev/ttyACM0")[-3:] == ["connect", "/dev/ttyACM0", "bootloader"]


def test_the_drive_of_the_uf2_bootloader_is_found_and_takes_the_file(tmp_path):
    rp2350, rp2040, plain = (tmp_path / name for name in ("RP2350", "RPI-RP2", "USB"))
    for folder in (rp2350, rp2040, plain):
        folder.mkdir()
    (rp2350 / "INFO_UF2.TXT").write_text("UF2 Bootloader v1.0\nModel: Raspberry Pi RP2350\nBoard-ID: RP2350\n")
    (rp2040 / "INFO_UF2.TXT").write_text("UF2 Bootloader v3.0\nModel: Raspberry Pi RP2\nBoard-ID: RPI-RP2\n")
    points = [rp2350, rp2040, plain]
    assert firmware.uf2_drives(mount_points=points) == [rp2350, rp2040]
    assert firmware.uf2_drives("RP2350", mount_points=points) == [rp2350]
    source = image(tmp_path, "fw.uf2", firmware.UF2)
    assert firmware.copy_uf2(source, rp2350).read_bytes() == source.read_bytes()


def test_the_ide_runs_esptool_with_its_own_executable():
    result = subprocess.run([sys.executable, "-m", "copper_and_code_studio", "_esptool", "version"], capture_output=True, text=True, timeout=60)
    assert result.returncode == 0 and "4.14.0" in result.stdout
    result = subprocess.run([sys.executable, "-m", "copper_and_code_studio", "_esptool", "--chip", "esp32s3", "-p", "/nonexistent/port", "chip_id"], capture_output=True, text=True, timeout=60)
    assert result.returncode != 0


# The dialog

def python(code):
    return [sys.executable, "-c", code]


@pytest.fixture
def boards(monkeypatch):
    monkeypatch.setattr(firmware_dialog, "serial_ports", lambda: [("/dev/ttyUSB7", "CH340")])
    monkeypatch.setattr(QMessageBox, "question", staticmethod(lambda *args, **kwargs: QMessageBox.Yes))
    return [(profile["id"], profile["name"]) for profile in builtin_profiles() if firmware.plan_for(profile["id"])]


def dialog_for(qtbot, boards, board, released=None):
    release = (lambda: released.append(True)) if released is not None else None
    dialog = InstallFirmwareDialog(boards, board, {board: "/dev/ttyUSB7"}, release)
    qtbot.addWidget(dialog)
    return dialog


def run(qtbot, dialog, start):
    assert start()
    qtbot.waitUntil(lambda: not dialog.busy(), timeout=20000)
    return dialog.log.toPlainText()


def test_esptool_writes_a_chosen_file_after_the_port_is_released(qtbot, boards, tmp_path, monkeypatch):
    commands = []
    progress = "import sys; [sys.stdout.write(f'Writing at 0x{n:05x}... ({n} %)\\r') for n in (10, 50, 100)]; print(); print(sys.argv[1:])"
    monkeypatch.setattr(firmware, "esptool_command", lambda: commands.append(1) or python(progress))
    released = []
    dialog = dialog_for(qtbot, boards, "esp32_4848s040_480", released)
    assert dialog.selected_port() == "/dev/ttyUSB7" and not dialog.erase.isHidden()
    dialog.from_file.setChecked(True)
    dialog.file.setText(str(image(tmp_path, "fw.bin", firmware.ESPTOOL)))
    dialog.erase.setChecked(True)
    log = run(qtbot, dialog, dialog.install)
    assert released == [True]
    assert "'erase_flash'" in log and "'write_flash', '0x0'" in log
    progress_lines = [line for line in log.splitlines() if line.startswith("Writing at")]
    assert progress_lines == ["Writing at 0x00064... (100 %)"] * 2     # one line per command: \r writes over it
    assert log.rstrip().endswith("Done. The board restarts with the new firmware.")
    assert dialog.install_button.isEnabled() and dialog.close_button.isEnabled()


def test_a_tool_that_fails_stops_the_installation(qtbot, boards, tmp_path, monkeypatch):
    monkeypatch.setattr(firmware, "esptool_command", lambda: python("import sys; print('A fatal error occurred: no answer'); sys.exit(2)"))
    dialog = dialog_for(qtbot, boards, "esp32_4848s040_480")
    dialog.from_file.setChecked(True)
    dialog.file.setText(str(image(tmp_path, "fw.bin", firmware.ESPTOOL)))
    dialog.erase.setChecked(True)
    log = run(qtbot, dialog, dialog.install)
    assert "no answer" in log and "ended with code 2" in log and "Done." not in log
    assert log.count("$ ") == 1                    # the write does not follow a failed erase


def test_a_wrong_file_or_a_refusal_writes_nothing(qtbot, boards, tmp_path, monkeypatch):
    monkeypatch.setattr(firmware, "esptool_command", lambda: pytest.fail("a tool ran"))
    warnings = []
    monkeypatch.setattr(QMessageBox, "warning", staticmethod(lambda *args, **kwargs: warnings.append(args[2])))
    dialog = dialog_for(qtbot, boards, "esp32_4848s040_480")
    dialog.from_file.setChecked(True)
    dialog.file.setText(str(image(tmp_path, "fw.bin", firmware.UF2)))
    assert not dialog.install() and "not an ESP32 image" in warnings[0]
    dialog.file.setText(str(image(tmp_path, "fw2.bin", firmware.ESPTOOL)))
    monkeypatch.setattr(QMessageBox, "question", staticmethod(lambda *args, **kwargs: QMessageBox.No))
    assert not dialog.install() and not dialog.busy()


@pytest.mark.skipif(os.name == "nt", reason="the stand-in for dfu-util is a script with a shebang")
def test_dfu_downloads_the_release_and_says_to_press_reset(qtbot, boards, tmp_path, monkeypatch):
    stand_in = tmp_path / "dfu-util"
    stand_in.write_text(f"#!{sys.executable}\nimport sys\nprint('Download done.', sys.argv[1:])\n")
    stand_in.chmod(0o755)
    monkeypatch.setattr(firmware, "dfu_util", lambda: str(stand_in))
    fetched = []

    def fetch(plan, say=print):
        fetched.append(plan["file"])
        say("downloaded")
        return image(tmp_path, plan["file"], firmware.DFU)
    monkeypatch.setattr(firmware, "fetch", fetch)
    dialog = dialog_for(qtbot, boards, "stm32h7_core_v1_0_1024x600")
    assert dialog.erase.isHidden() and str(stand_in) in dialog.state.text()
    log = run(qtbot, dialog, dialog.install)
    assert fetched == ["STM32H7_CORE-V10-v0.1.16.dfu"]
    assert "Download done." in log and "'-d', '0483:df11', '-D'" in log
    assert log.rstrip().endswith("Press RESET on the board to start the new firmware.")


def test_without_dfu_util_the_dialog_says_how_to_install_it(qtbot, boards, monkeypatch):
    monkeypatch.setattr(firmware, "dfu_util", lambda: None)
    dialog = dialog_for(qtbot, boards, "dev190806042_1024x600")
    assert "sudo apt install dfu-util" in dialog.state.text() and not dialog.install_button.isEnabled()


def test_uf2_is_copied_to_the_drive_of_the_bootloader(qtbot, boards, tmp_path, monkeypatch):
    drive = tmp_path / "RP2350"
    drive.mkdir()
    monkeypatch.setattr(firmware, "uf2_drives", lambda family=None, mount_points=None: [drive] if (drive / "INFO_UF2.TXT").exists() else [])
    monkeypatch.setattr(firmware, "fetch", lambda plan, say=print: image(tmp_path, plan["file"], firmware.UF2))
    dialog = dialog_for(qtbot, boards, "waveshare_rp2350_touch_lcd_4_480")
    assert "No RP2350 drive yet" in dialog.state.text()
    log = run(qtbot, dialog, dialog.install)
    assert "Not installed: no RP2350 drive" in log
    (drive / "INFO_UF2.TXT").write_text("Board-ID: RP2350\n")
    dialog.refresh()
    assert str(drive) in dialog.state.text()
    log = run(qtbot, dialog, dialog.install)
    assert (drive / "WAVESHARE_RP2350_TOUCH_LCD_4-v0.1.16.uf2").exists()
    assert log.rstrip().endswith("The board restarts with the new firmware.")


def test_restart_in_bootloader_runs_mpremote_on_the_port(qtbot, boards, monkeypatch):
    ran = []
    monkeypatch.setattr(firmware, "bootloader_command", lambda port: ran.append(port) or python("print('bootloader')"))
    dialog = dialog_for(qtbot, boards, "waveshare_rp2350_touch_lcd_4_480")
    assert not dialog.bootloader_button.isHidden()
    log = run(qtbot, dialog, dialog.restart_in_bootloader)
    assert ran == ["/dev/ttyUSB7"] and "restarts in its bootloader" in log
    assert dialog_for(qtbot, boards, "esp32_4848s040_480").bootloader_button.isHidden()   # esptool does it by itself


def test_the_device_menu_has_install_firmware(qtbot):
    from copper_and_code_studio.ui.main_window import MainWindow

    window = MainWindow()
    qtbot.addWidget(window)
    device = next(action.menu() for action in window.menuBar().actions() if action.menu().title().replace("&", "") == "Device")
    assert window.install_firmware_action in device.actions() and window.install_firmware_action.isEnabled()


def test_the_dialog_goes_when_it_is_closed(qtbot, monkeypatch):
    """With the processes of its tools, which it keeps until then."""
    from copper_and_code_studio.ui.main_window import MainWindow

    window = MainWindow()
    qtbot.addWidget(window)
    opened = []
    monkeypatch.setattr(InstallFirmwareDialog, "exec", lambda dialog: opened.append(dialog) or 0)
    assert window.install_firmware()
    qtbot.waitUntil(lambda: not window.findChildren(InstallFirmwareDialog), timeout=3000)
    assert len(opened) == 1
