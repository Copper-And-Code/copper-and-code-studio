# Boards without LVGL, phase P2: the session with the board (19 December 2026)

Branch `work/plain-boards`, code in 880c8c8. The owner was present for the two boards.

## Verify items

- P2.1: a session was always opened with the project's board, and closed when that changed. A
  session now has a profile of its own when Device > Connect to chose a board without LVGL; the
  project keeps its board. Choosing a board with LVGL there makes it the project's, as the run
  target menu does.
- P2.5: sending only the changed files exists for projects only. Upload Files copies every file on
  every board, so nothing is needed of `hashlib`; the probe reports whether it is there.
- P2.6: installing and removing autostart are refused in a session without LVGL, in the menu and in
  the service. The question before Upload Files replaces `main.py` or `boot.py` stays.
- P2.9: Install Firmware has no plan for the generic board and does not list it.

## RP2040 (Raspberry Pi Pico), MicroPython v1.19.1 of 2022-06-18

Driven by a script through the IDE's window, without a screen. The files were in `/p2`, deleted at
the end; the root was empty before and after.

| Check | Result |
|---|---|
| Connect | compatible, nothing missing, no message |
| Device Information | id, `_mpy` 4102, 186,736 bytes of memory free, 1,433,600 of flash, `hashlib` |
| Files: list, open, edit, save | the change read back from the board |
| Upload Files of a folder | three files |
| Run File, a program of three files printing in a loop; Ctrl-C | back to `>>>` 10 times of 10 |
| Stop while it prints | stopped; a module loaded before was forgotten after |
| Soft reset | a name set before was gone after |
| Disconnect, reconnect | compatible again |
| The cable pulled by the owner while printing | the console ended in about 1 s; the next operation gave `device.absent` at once; reconnected after the cable was back |

## ESP32-4848S040, MicroPython v1.29.0, LVGL 9.6.0: regression

By the same kind of script: connect compatible; a project with a button uploaded (4.7 s), uploaded
and run, its button on the screen as read from LVGL, stopped. The app's folder in `/lms_apps` was
deleted, the folders were as before, and the board restarted.

## Seen, not changed

With the cable pulled the status bar still says "Connected to ..." until Disconnect. The code is
the same for every board and was there before this work.

## Not done

Used by a person from the window; Run on the Board from its own menu entry on the RP2040 (Upload
Files and Run File, which it is made of, were run); Windows; other boards without LVGL.
