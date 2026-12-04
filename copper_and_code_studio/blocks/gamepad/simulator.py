# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Nunzio Raciti
# In the simulator the computer's keyboard is the gamepad: arrows, Z or Space = A, X = B,
# A = X, S = Y, Q = L, W = R, Enter = Start, Tab or Backspace = Select. The simulator gives
# the last key event with each poll of its display driver: Qt's key codes inside the IDE,
# SDL's in a window of its own; both are known here.
import lvgl as lv

import display_driver

PERIOD_MS = 10
BUTTONS = ("up", "down", "left", "right", "a", "b", "x", "y", "l", "r", "select", "start")
_KEYS = {
    # Qt
    0x01000013: "up", 0x01000015: "down", 0x01000012: "left", 0x01000014: "right",
    0x01000004: "start", 0x01000005: "start", 0x01000001: "select", 0x01000003: "select",
    # SDL
    0x40000052: "up", 0x40000051: "down", 0x40000050: "left", 0x4000004F: "right",
    0x0D: "start", 0x09: "select", 0x08: "select",
    # letters: Qt sends capitals, SDL small letters
    0x20: "a", 0x5A: "a", 0x7A: "a", 0x58: "b", 0x78: "b", 0x41: "x", 0x61: "x",
    0x53: "y", 0x73: "y", 0x51: "l", 0x71: "l", 0x57: "r", 0x77: "r",
}


class Block:
    def __init__(self, name="", keyboard=True, stick=True, on_pressed=None, on_released=None):
        self._name = name
        self._handlers = (on_pressed, on_released)
        self._held = set()
        self._keys = set()
        self._event = None
        self._last = None
        self._timer = lv.timer_create(self._poll, PERIOD_MS, None)

    def _poll(self, timer):
        state = getattr(display_driver, "_state", None)
        if not state or len(state) < 5:
            return
        event = (state[3], state[4])
        if event == self._event:
            return
        self._event = event
        button = _KEYS.get(event[0])
        if button is None:
            return
        if event[1]:
            self._keys.add(button)
        else:
            self._keys.discard(button)
        self._apply(set(self._keys))

    def _apply(self, now):
        for button in BUTTONS:
            if (button in now) != (button in self._held):
                if button in now:
                    self._held.add(button)
                else:
                    self._held.discard(button)
                self._last = button
                handler = self._handlers[0 if button in now else 1]
                if handler is not None:
                    handler(self)

    def pressed(self, button):
        return button in self._held

    def button(self):
        return self._last

    def stick(self):
        return (100 * (("right" in self._held) - ("left" in self._held)),
                100 * (("down" in self._held) - ("up" in self._held)))

    def connected(self):
        return True

    def simulate(self, button, value):
        if button not in BUTTONS:
            raise ValueError(self._name + ": no button " + repr(button))
        if value:
            self._keys.add(button)
        else:
            self._keys.discard(button)
        self._apply(set(self._keys))
