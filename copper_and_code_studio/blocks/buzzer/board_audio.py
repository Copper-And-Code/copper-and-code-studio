# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Nunzio Raciti
try:
    import audio
except ImportError:
    # A firmware older than the profile: the STM32H7_CORE V1.0 and V1.3 have audio from release
    # v0.1.14 of copper-and-code-mcu-boards. The beeps stay silent instead of stopping the app.
    audio = None


def tone(freq):
    if freq <= 0:
        off()
    elif audio:
        audio.tone(int(freq))


def off():
    if audio:
        audio.finish()


def beep(freq, ms=40):
    if audio:
        audio.beep(int(freq), ms)
