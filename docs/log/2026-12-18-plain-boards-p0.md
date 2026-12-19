# Boards without LVGL, phase P0: the facts (2026-12-18)

Phase P0 of the plan for boards without LVGL ("plain" boards): what Studio 0.9.11 (`main` at
`aeb5f29`) does today with a board whose firmware has no LVGL. No code was changed.

## The board

A Raspberry Pi Pico (RP2040), on the bench with the author, USB port
`usb-MicroPython_Board_in_FS_mode_5044466228c1261c-if00`. Firmware of micropython.org, kept as it
was found, at the author's choice.

| | |
|---|---|
| `os.uname()` | `sysname='rp2'`, `release='1.19.1'`, `version='v1.19.1 on 2022-06-18 (GNU 11.2.0 MinSizeRel)'`, `machine='Raspberry Pi Pico with RP2040'` |
| `sys.implementation._mpy` | 4102: `.mpy` version 6, sub-version 0, architecture 4 |
| `machine.freq()` | 125000000 |
| `gc.mem_free()` | 187248 after `gc.collect()`, 4816 allocated |
| `os.statvfs("/")` | blocks of 4096 bytes, 352 in all, 350 free (about 1.4 MB) |
| `machine.unique_id()` | `5044466228c1261c` |
| `hashlib.sha256` | present |
| `lvgl`, `display_driver` | absent |
| Files | `/` empty before the tests and after them |

## P0.3: plain mpremote

The tests wrote only in `/p0`, which was deleted at the end.

- `mpremote connect <port> fs mkdir :p0 + fs cp main_p0.py helper_p0.py m_p0.mpy :p0/ + fs ls :p0`:
  the three files listed with their sizes.
- `exec "import sys; sys.path.append('/p0')" + run main_p0.py`: the program printed its three
  lines and `done`; the helper module came from `/p0`.
- `import m_p0` of a `.mpy` made by the bundled `mpy-cross` (MicroPython v1.29.0, "emitting mpy
  v6.3"): `mpy loaded`. The file starts with `4d 06 00 1f`: version 6, and sub-version 0 for
  bytecode without native code, which v1.19.1 loads.

## P0.4: verify

- **The break-in does not reset the board.** Two `mpremote exec` one after the other read
  `time.ticks_ms()` 28924 then 29068.
- **`mpy-cross` makes bytecode this firmware loads**: see P0.3, and `upload_files` with
  `compile_python` below.
- Ctrl-C into a running program was not tried in P0: it is in gate P2.

## P0.2: Studio 0.9.11 with an existing profile

Run through `DeviceSession` of `copper_and_code_studio/device/service.py`, the layer under the
IDE's actions, with the profile `esp32_4848s040_480` (adapter `mpremote`). The IDE's windows were
not opened; what they show is read from `ui/main_device.py`.

| Action | Result |
|---|---|
| Connect | Succeeds, and the session stays connected (`state` ready). The probe reports `compatibilityStatus: incompatible`, `missingModules` `lvgl`, `display_driver`, `gt911`, and `missingRequirements` `lvgl, display_driver, gt911, resolution, touch, lvgl` (`lvgl` twice). `version` is `"3.4.0; MicroPython v1.19.1 on 2022-06-18"`. Free memory 184976, free flash 1417216 |
| In the IDE | `_connect` writes the probe to the Device Console and "Firmware or resolution is incompatible with the profile." to the Output panel, and does not run the action that asked for the connection. The port stays open, so `_with_connection` runs the next action without a new probe |
| Files: list | `list_dir("/")` and `list_dir("/p0")`: names, folders and sizes right |
| Files: open | `read_file` gave the same text as the file sent |
| Files: save | `write_file("/p0/written.py", …)`: written, 27 bytes |
| Upload Files | Two files into `/p0/studio`: 153 bytes, no warnings |
| Upload Files, compiled | `/p0/compiled/helper_p0.mpy`, 53 bytes, no warnings |
| Run File on Board | The line of `run_line("/p0/studio/main_p0.py")` (`os.chdir` to the folder, then `exec` as `__main__`) printed the program's lines; sent here with `evaluate`, in the IDE it is typed into the console |
| Stop | Fails: `device.command`, `ImportError: no module named 'display_driver'` at line 7 of the stop script |
| Disconnect | Succeeds |

Run on the Board (`run_program_on_board`) uploads the folder with Upload Files and then runs the
entry with Run File: both parts worked above. Its default destination comes from
`_board_program_root()`, which was not called here.

## The plan's section 2, corrected

Everything in the table holds, with these changes:

- In the simulator `display_driver` is a file, `runtime/program/display_driver.py`, not a module
  compiled into the runtime. `lvgl` and `lvsim` are compiled in.
- `connect()` does not refuse an incompatible board: the session is open, and only the action that
  asked for the connection is dropped.
- `builtin_profiles()[0]` is `waveshare_rp2350_touch_lcd_4_240`, used by `cli.py:71` and
  `core/boards.py:258`. `NEW_PROJECT_BOARD` and `PROGRAM_BOARD` are both
  `stm32h7_core_v1_3_1024x600`.

## Answers for phase P3, found on the PC

Run with `runtime/out/lvsim-runtime`, the runtime of the simulator:

- `lvsim.keys()` works with no window opened.
- `sys.modules['lvgl'] = None` makes `import lvgl` give `None`. An object whose `__getattr__`
  raises `ImportError("this board has no LVGL")` makes `from lvgl import obj` and `lvgl.obj` raise
  it; `import lvgl` alone succeeds. A built-in module cannot be replaced by a file, and
  `type(sys)('lvgl')` is refused ("can't create 'module' instances").
- The runtime's `machine` has `PinBase`, `Signal`, `idle`, `mem8/16/32`, `soft_reset`,
  `time_pulse_us`: no `Pin`, `I2C`, `ADC` or `PWM`.
- `runtime/program/os.py` gives `os.uname()` with `sysname` "simulator" and the board's name in
  `machine`.

## Not done in P0

- The IDE's windows with the Pico: menus, Files panel and dialogs seen by a person.
- Ctrl-C into a running program, soft reset, the cable pulled: gate P2.
- A firmware newer than v1.19.1.
