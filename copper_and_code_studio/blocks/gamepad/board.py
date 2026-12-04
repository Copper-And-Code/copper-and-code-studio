# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Nunzio Raciti
# The buttons come from a Copper and Code Link companion (its module cclink, frozen in the
# firmwares made for it): a Bluetooth gamepad's PAD events and, with Keyboard Keys, a Bluetooth
# keyboard's KEYS events. An LVGL timer reads them: handlers run where touching LVGL is safe.
# Without cclink the block does nothing and says so once.
import lvgl as lv

try:
    from cclink import input as _input
except ImportError:
    _input = None

PERIOD_MS = 10
BUTTONS = ("up", "down", "left", "right", "a", "b", "x", "y", "l", "r", "select", "start")
# Bluepad32's bits (docs/link.md of the companion, event PAD)
_DPAD = ((1, "up"), (2, "down"), (4, "right"), (8, "left"))
_BUTTONS = ((0x01, "a"), (0x02, "b"), (0x04, "x"), (0x08, "y"), (0x10, "l"), (0x20, "r"), (0x40, "l"), (0x80, "r"))
_MISC = ((0x02, "select"), (0x04, "start"))
# HID usages of a keyboard: arrows, Z X A S Q W, Enter, Space, Tab, Backspace
_KEYS = {0x52: "up", 0x51: "down", 0x50: "left", 0x4F: "right", 0x1D: "a", 0x2C: "a", 0x1B: "b",
         0x04: "x", 0x16: "y", 0x14: "l", 0x1A: "r", 0x28: "start", 0x2B: "select", 0x2A: "select"}
_STICK = 200  # of about 512: past it the left stick is a direction of the D-pad


class Block:
    def __init__(self, name="", keyboard=True, stick=True, on_pressed=None, on_released=None):
        self._name = name
        self._keyboard = bool(keyboard)
        self._stick = bool(stick)
        self._handlers = (on_pressed, on_released)
        self._held = set()
        self._forced = {}
        self._last = None
        self._timer = None
        if _input is None:
            print(name + ": no Copper and Code Link companion (module cclink): the gamepad does nothing")
            return
        try:
            _input.enable(keys=self._keyboard, pad=True)
        except Exception as e:  # no companion answering yet: the mode follows its HELLO
            print(name + ": companion:", e)
        self._timer = lv.timer_create(self._poll, PERIOD_MS, None)

    def _read(self):
        now = set()
        try:
            _input.poll()
        except Exception:
            return now
        p = _input.pad()
        if p:
            for bits, table in ((p[0], _DPAD), (p[1], _BUTTONS), (p[2], _MISC)):
                for bit, button in table:
                    if bits & bit:
                        now.add(button)
            if self._stick:
                if p[3] < -_STICK:
                    now.add("left")
                elif p[3] > _STICK:
                    now.add("right")
                if p[4] < -_STICK:
                    now.add("up")
                elif p[4] > _STICK:
                    now.add("down")
        if self._keyboard:
            for usage in _input.keys()[1]:
                button = _KEYS.get(usage)
                if button:
                    now.add(button)
        return now

    def _poll(self, timer):
        now = self._read()
        for button, value in self._forced.items():
            if value:
                now.add(button)
        self._apply(now)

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
        p = _input.pad() if _input else None
        if not p:
            return (0, 0)
        return (max(-100, min(100, int(p[3] * 100 / 512))), max(-100, min(100, int(p[4] * 100 / 512))))

    def connected(self):
        return bool(_input and _input.pad() is not None)

    def simulate(self, button, value):
        if button not in BUTTONS:
            raise ValueError(self._name + ": no button " + repr(button))
        self._forced[button] = bool(value)
        now = set(self._held)
        if value:
            now.add(button)
        else:
            now.discard(button)
        self._apply(now)
