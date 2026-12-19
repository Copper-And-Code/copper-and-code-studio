# Boards without LVGL, phase P1: the profile kind (18-19 December 2026)

Branch `work/plain-boards`. No board was used in this phase.

## What changed

- A board profile has a kind: `"kind": "plain"` with `"schemaVersion": 2` is a board without LVGL;
  every version 1 profile is `lvgl`, unchanged. `profile_diagnostics` forks at the top: a plain
  profile needs `id`, `name`, `adapter`, `revision`, `firmware.modules` (may be empty, and never
  `lvgl` or `display_driver`); `firmware.microPython`, `config.appRoot` and `config.mainPath` are
  optional. A plain profile with a display field is refused with `profile.plain.display`.
- Built-in `generic_micropython.json`, "Generic MicroPython board (no LVGL)", adapter `mpremote`,
  `appRoot` `/`. It is never the first built-in profile.
- A plain profile is never a project's board: `compatible()` is false, `generate_board`,
  `Project.from_dict`, MCP `create_project` and `set_board`, the run target, the resolution menu
  and Project Settings refuse it or do not list it, with "<board> has no LVGL: it runs programs,
  not projects with pages." `ProfileStore.display_profiles()` is the list of the others.
- Connecting with a plain profile is refused for now ("Boards without LVGL cannot be connected
  yet."): the session comes in P2.
- CLI `board list` prints `plain` in place of a size; MCP `list_boards` and `import_board` give
  `kind`, and the size and fonts only for `lvgl`.
- Board Profile Manager: a Kind column, "New without LVGL", the display rows hidden for a plain
  profile, which edits only name, adapter and revision.
- Italian texts in `it.json`.

## Verify items

- P1.2: `builtin_profiles()[0]` is read by `cli.py` (a comment) and by `ProfileStore.new_profile`,
  which now takes the first built-in profile of the kind asked. `NEW_PROJECT_BOARD` and
  `PROGRAM_BOARD` find their board by id: the generic board does not reach them.
- P1.3: every read of `logicalWidth`, `logicalHeight`, `fonts` and the other display fields
  outside `core/boards.py` was listed: `ui/project_settings.py`, `ui/resolution.py`,
  `ui/main_resolution.py`, `ui/main_files.py`, `ui/main_window.py`, `mcp_server.py`,
  `device/service.py`, `build/program.py`, `gen/components.py`. Each receives only `lvgl`
  profiles or refuses a plain one first. The suite found one that did not: Project Settings
  given every profile; it now leaves the plain ones out.

## Gate

- `tests/test_plain_boards.py`: 12 tests. Full suite: 1846 passed, 198 skipped, 1 failed:
  `test_program.py::test_the_driver_keeps_contract_1_and_every_ctrl_c_reaches_the_program`,
  which passed in the run before and 5 times of 5 alone (Ctrl-C timing in the simulator under
  load; P1 does not touch it).
- The suite ran with `os.sync` replaced by a function doing nothing inside the pytest process:
  a USB stick of the bench computer had hung, and `tools/board_sd.py` calls `os.sync()`, which
  waited on it. Nothing in the repository was changed for this.
- Self-test: 122 passed.
- The eight version 1 board files unchanged (`git diff` empty), so their exports and the
  generation goldens are the same.
- A plain profile exported and imported back is the same (test).
- The released AppImage of 0.9.11 refuses the version 2 file, exit 1: "The file is not a valid
  board definition: profile.required:colorFormat; profile.schema:schemaVersion; ..." (readable,
  a list of codes).
