"""Audio playback with an exact position. Falls back to a silent clock when there is no output device."""
import time

import numpy as np


class Player:
    def __init__(self):
        self.data = None
        self.sr = 44100
        self.pos = 0.0          # samples
        self.speed = 1.0
        self.playing = False
        self.loop = None        # (start_ms, end_ms)
        self.stream = None
        self.silent = False
        self._clock = 0.0

    def load(self, stereo, sr):
        self.stop()
        self.data, self.sr = stereo, sr

    def _callback(self, out, frames, *_):
        if not self.playing or self.data is None:
            out[:] = 0
            return
        index = self.pos + np.arange(frames) * self.speed
        if self.loop:
            a, b = (v * self.sr / 1000 for v in self.loop)
            if b > a:
                index = np.where(index >= b, a + (index - b) % (b - a), index)
        end = len(self.data) - 1
        i = np.clip(index.astype(np.int64), 0, end)
        out[:] = self.data[i]
        out[index >= end] = 0
        self.pos = float(index[-1] + self.speed)
        if self.pos >= end:
            self.playing, self.pos = False, 0.0

    def play(self):
        if self.data is None or self.playing:
            return
        self.playing, self._clock = True, time.monotonic()
        if self.stream is None and not self.silent:
            try:
                import sounddevice as sd
                self.stream = sd.OutputStream(samplerate=self.sr, channels=2, dtype="float32", callback=self._callback)
                self.stream.start()
            except Exception:
                self.silent, self.stream = True, None

    def pause(self):
        self.position_ms()
        self.playing = False

    def stop(self):
        self.playing, self.pos = False, 0.0

    def close(self):
        self.playing = False
        if self.stream is not None:
            self.stream.close()
            self.stream = None

    def seek(self, ms):
        if self.data is not None:
            self.pos = float(np.clip(ms * self.sr / 1000, 0, len(self.data) - 1))
            self._clock = time.monotonic()

    def position_ms(self):
        if self.silent and self.playing and self.data is not None:
            now = time.monotonic()
            self.pos += (now - self._clock) * self.sr * self.speed
            self._clock = now
            if self.loop and self.pos >= self.loop[1] * self.sr / 1000:
                self.pos = self.loop[0] * self.sr / 1000
            if self.pos >= len(self.data) - 1:
                self.playing, self.pos = False, 0.0
        return int(self.pos * 1000 / self.sr)
