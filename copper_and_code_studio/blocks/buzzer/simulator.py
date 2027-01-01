# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Nunzio Raciti
import os
import sys

# Studio and the page of the browser play the markers; an app exported for a PC plays by itself.
if sys.platform == "webassembly" or getattr(os, "getenv", lambda name: None)("LVSIM_CONNECT") is not None:

    def _play(freq, ms):
        print("\x1bLVSIM_TONE %d %d" % (freq, ms))

else:
    try:
        from lvsim import tone as _play
    except ImportError:  # a launcher made before it had sound: silent

        def _play(freq, ms):
            pass


def tone(freq):
    _play(max(0, int(freq)), 0)


def beep(freq, ms=40):
    _play(max(0, int(freq)), max(1, int(ms)))  # 0 would be a note without an end


def off():
    _play(0, 0)
