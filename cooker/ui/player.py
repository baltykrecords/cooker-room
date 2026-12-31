"""Audio playback with an exact position. Falls back to a silent clock when there is no output device."""
import time

import numpy as np


class Player:
    def __init__(self):
        self.data = None
        self.sr = 44100
        self.pos = 0.0          # samples
        self.speed = 1.0
        self.volume = 1.0       # 0 to 1
        self.playing = False
        self.loop = None        # (start_ms, end_ms)
        self.stream = None
        self.silent = False
        self._clock = 0.0
        self.studio_origin = None

    def load(self, stereo, sr):
        self.stop()
        self.data, self.sr = stereo, sr

    def _callback(self, out, frames, timing=None, *_):
        if not self.playing or self.data is None:
            out[:] = 0
            return
        origin = self.studio_origin
        pos = self.pos
        if origin is not None:
            delay = timing.outputBufferDacTime - timing.currentTime if timing else 0
            expected = (time.monotonic() - origin + max(0, min(.5, delay))) * self.sr
            if abs(expected-pos) > .015*self.sr:
                pos = expected
        index = pos + np.arange(frames) * self.speed
        if self.loop:
            a, b = (v * self.sr / 1000 for v in self.loop)
            if b > a:
                index = np.where(index >= b, a + (index - b) % (b - a), index)
        end = len(self.data) - 1
        i = np.clip(index.astype(np.int64), 0, end)
        out[:] = self.data[i] * self.volume ** 2  # squared: the ear hears loudness that way
        out[(index >= end) | (index < 0)] = 0
        self.pos = float(index[-1] + self.speed)
        if self.pos >= end:
            self.playing, self.pos = False, 0.0

    def prepare_studio(self):
        """Prime the default Windows shared output before the first Play message."""
        self.close()
        self.silent = False
        try:
            import sounddevice as sd
            api = next(a for a in sd.query_hostapis() if a["name"] == "Windows WASAPI")
            device = api["default_output_device"]
            if device < 0:
                return
            self.stream = sd.OutputStream(
                device=device, samplerate=self.sr, channels=2, dtype="float32",
                callback=self._callback, latency="low",
                extra_settings=sd.WasapiSettings(auto_convert=True))
            self.stream.start()
        except Exception:
            # Normal playback will open the standard output if WASAPI is unavailable.
            self.close()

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
        if self.studio_origin is not None and self.playing:
            return max(0, round((time.monotonic()-self.studio_origin)*1000))
        if self.silent and self.playing and self.data is not None:
            now = time.monotonic()
            self.pos += (now - self._clock) * self.sr * self.speed
            self._clock = now
            if self.loop and self.pos >= self.loop[1] * self.sr / 1000:
                self.pos = self.loop[0] * self.sr / 1000
            if self.pos >= len(self.data) - 1:
                self.playing, self.pos = False, 0.0
        return int(self.pos * 1000 / self.sr)
