"""Audio loading. WAV, FLAC, OGG and MP3 are read by libsndfile; nothing leaves the computer."""
from dataclasses import dataclass
from pathlib import Path
import hashlib

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

MAX_SECONDS = 20 * 60


@dataclass
class Audio:
    name: str
    stereo: np.ndarray  # (samples, 2) float32 at 44100 Hz
    sr: int = 44100
    digest: str = ""

    @property
    def duration_ms(self):
        return int(round(len(self.stereo) * 1000 / self.sr))

    def mono(self, sr=22050):
        mono = self.stereo.mean(axis=1)
        return mono if sr == self.sr else resample_poly(mono, sr, self.sr).astype(np.float32)


def load(path):
    path = Path(path)
    try:
        info = sf.info(str(path))
        if info.duration > MAX_SECONDS:
            raise ValueError(f"The track is longer than {MAX_SECONDS // 60} minutes.")
        data, sr = sf.read(str(path), dtype="float32", always_2d=True)
    except ValueError:
        raise
    except Exception as error:
        raise ValueError(f"Could not read {path.name}. Use WAV, FLAC, OGG or MP3. ({error})") from error
    if len(data) < sr * 5:
        raise ValueError("The clip is shorter than 5 seconds.")
    data = np.repeat(data, 2, axis=1) if data.shape[1] == 1 else data[:, :2]
    if sr != 44100:
        g = np.gcd(sr, 44100)
        data = resample_poly(data, 44100 // g, sr // g, axis=0).astype(np.float32)
    digest = hashlib.sha1(data[::101].tobytes()).hexdigest()[:16]
    return Audio(path.stem, np.ascontiguousarray(data), 44100, digest)
