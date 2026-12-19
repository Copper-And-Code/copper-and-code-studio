# Boards without LVGL, phase P3: the simulator without the display (19 December 2026)

Branch `work/plain-boards`. No board was used, and no runtime was built again.

## What changed

- Run Program while a board without LVGL is chosen (Device > Connect to) runs the program as that
  board: `LMS_DISPLAY=0`, no size, no window. The simulator tab shows the terminal alone, with no
  sound, and Stop ends the program at once. `machine.reset()` starts it again as the same board.
  Without such a session a program runs as the STM32H7_CORE V1.3, as before.
- `lms_web_boot.py` takes the same condition from `DISPLAY` in `lms_board.py`, which
  `lms_program.js` writes from `data-display="0"`. The page of this repository has no terminal, so
  the IDE's Run in the Browser refuses during such a session and says why.

## Verify items

- P3.2, `lvgl` not importable: solved, with no second runtime (decision P-D4 is not needed).
  MicroPython calls `builtins.__import__` for every import, so `lms_sandbox.hide()` replaces it:
  `import lvgl`, `from lvgl import obj`, `__import__("lvgl")` and an import inside an imported file
  all give `no module named 'lvgl'`, the text of a board without it. The same for `lvsim`;
  `display_driver` is not in the program's path.
- P3.3: `lvsim.keys()` works without a window. Ctrl-C 30 times of 30, in `stdin.read()`, in
  `sleep_ms` and in an empty loop; after `kbd_intr(-1)` it is a key, after `kbd_intr(3)` it
  interrupts again.
- P3.5: in the browser `lvsim.wait` returns at once when no window was ever opened, so a waiting
  program froze the page. The boot opens a window of 1x1 and never draws on it; the page must have
  a canvas. The cleaner place is `lvsim_wait` in C, at the next build of the runtime.
- `os.uname()` is the simulator's: sysname `simulator`, machine `<board id> (simulator)`.

## Limits

- No hardware: `from machine import Pin` gives `can't import name Pin`.
- The heap is 32 MB, where an RP2040 has 264 kB of RAM in all.
- Linux only on the desktop.
- The program runs as such a board only while it is the chosen one: Disconnect goes back to the
  board with a display.

## Seen, not changed

`test_the_driver_keeps_contract_1_and_every_ctrl_c_reaches_the_program`, a program **with** a
display, fails at times on a busy computer: a Ctrl-C ends in the display service (`_service`,
`_task` of `display_driver.py`) and not in the program. On the code before P3, 20 at a time: 5
failures of 60. Alone: 8 of 8 passed, before and after P3.

## Gate

- `tests/test_plain_program.py`: 7 tests, one of them in headless Chromium. Full suite in 12
  parallel parts: 1862 passed, 0 failed (`tests/manual` left out).
- Self-test: 127 passed, with a new scenario `plain-board`.
- The shell example with `edit`, and the other programs with a display, pass as before.
- The eight version 1 board files unchanged.
