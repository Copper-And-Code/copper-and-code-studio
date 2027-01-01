# SPDX-License-Identifier: GPL-3.0-or-later
from PySide6.QtCore import QIODevice, QObject

SAMPLE_RATE = 22050
SILENCE = 128
LEVEL = 40            # amplitude of the square wave around the silence: a buzzer, not an alarm


def square_wave(frequency, samples, phase=0, rate=SAMPLE_RATE):
    """Samples of a square wave, and the phase to go on from: 0 to rate - 1 in a period.

    The same rule as tone_fill() in native/lvsim/lvsim_io.c, for the apps exported for a PC: the two must
    give the same bytes. A half period of whole samples would be off by up to a semitone.
    """
    frequency = min(frequency, rate // 2)
    data = bytearray(samples)
    for index in range(samples):
        data[index] = SILENCE + LEVEL if phase * 2 < rate else SILENCE - LEVEL
        phase = (phase + frequency) % rate
    return bytes(data), phase


class Note(QIODevice):
    """A note made while it plays: for some milliseconds or, with 0, until it is stopped."""

    def __init__(self, frequency, milliseconds, parent=None):
        super().__init__(parent)
        self._frequency = frequency
        self._left = SAMPLE_RATE * milliseconds // 1000 if milliseconds > 0 else None
        self._phase = 0
        self.open(QIODevice.ReadOnly)

    def isSequential(self):
        return True

    def bytesAvailable(self):
        """A sink that is told there is nothing never reads."""
        return super().bytesAvailable() + (SAMPLE_RATE if self._left is None else self._left)

    def readData(self, size):
        if self._left is not None:
            size = min(size, self._left)
            self._left -= size
        data, self._phase = square_wave(self._frequency, size, self._phase)
        return data

    def writeData(self, data):
        return -1


class TonePlayer(QObject):
    """Play the buzzer tones; without an audio device it stays silent.

    QtMultimedia loads FFmpeg when it finds it: it is initialised only for an app with a Buzzer. The
    packages carry no FFmpeg, which QAudioSink does not need; QMediaPlayer would.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self._sink = None
        self._note = None
        self._create_sink = None
        self._prepared = False

    def prepare(self):
        """Load QtMultimedia, once: it takes some 60 ms, by which the first note would be late."""
        if self._prepared:
            return
        self._prepared = True
        try:
            from PySide6.QtMultimedia import QAudioFormat, QAudioSink, QMediaDevices
        except ImportError:
            return
        device = QMediaDevices.defaultAudioOutput()
        audio_format = QAudioFormat()
        audio_format.setSampleRate(SAMPLE_RATE)
        audio_format.setChannelCount(1)
        audio_format.setSampleFormat(QAudioFormat.SampleFormat.UInt8)
        if not device.isNull() and device.isFormatSupported(audio_format):
            self._create_sink = lambda: QAudioSink(device, audio_format, self)

    def play(self, frequency, milliseconds):
        self.stop()
        if frequency <= 0:
            return
        self.prepare()
        if self._create_sink is None:
            return
        self._note = Note(frequency, milliseconds, self)
        self._sink = self._create_sink()
        self._sink.start(self._note)

    def stop(self):
        if self._sink is not None:
            self._sink.reset()  # stop() would play what the sink has already read
            self._sink.deleteLater()
            self._sink = None
        if self._note is not None:
            self._note.close()
            self._note.deleteLater()
            self._note = None
