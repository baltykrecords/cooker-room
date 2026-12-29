"""Layer detection measured on an arrangement assembled from real recordings, so the truth is known.

    python -m tests.real_arrangement FOLDER

FOLDER needs: s1.wav (drum stem), s2.wav (bass stem), s4.wav (vocal stem) from stempeg's "Falcon 69" demo,
piano.ogg (solo piano) and strings.ogg (string orchestra) from github.com/librosa/data. None is shipped here.
This is a controlled test, not a substitute for annotated commercial electronic music.
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

from cooker import pipeline

SR = 44100
PARTS = {  # name: (file, start s, end s, fade-in s, level)
    "drums": ("s1.wav", 0, 56, 0, 1.0), "bass": ("s2.wav", 12, 56, 0, 0.8), "piano": ("piano.ogg", 24, 56, 8, 1.6),
    "vocals": ("s4.wav", 44, 56, 0, 1.4), "strings": ("strings.ogg", 56, 68, 0, 1.6),
}


def clip(path, seconds):
    x, sr = sf.read(path, dtype="float32", always_2d=True)
    if sr != SR:
        g = np.gcd(sr, SR)
        x = resample_poly(x, SR // g, sr // g, axis=0).astype(np.float32)
    x = np.repeat(x, 2, axis=1) if x.shape[1] == 1 else x
    return np.tile(x, (int(np.ceil(seconds * SR / len(x))), 1))[: int(seconds * SR)]


def build(folder):
    out = np.zeros((68 * SR, 2), np.float32)
    for name, (file, start, end, fade, gain) in PARTS.items():
        part = clip(Path(folder) / file, end - start) * gain
        if fade:
            part[: fade * SR] *= np.linspace(0, 1, fade * SR)[:, None]
        out[start * SR:end * SR] += part
    out /= max(1.0, np.abs(out).max() / 0.98)
    path = Path(folder) / "arrangement.wav"
    sf.write(path, out, SR)
    return path


def main(folder):
    _, m = pipeline.analyze(build(folder), {"device": "cpu"})
    layers = m["instruments"]["layers"]
    step = 0.5
    times = np.arange(0, 68, step) + step / 2
    active = lambda names: np.array([any(s["start"] <= t * 1000 < s["end"] for n in names if n in layers for s in layers[n]["segments"]) for t in times])
    checks = {"drums": ["kick", "snare", "hats"], "bass": ["bass"], "piano": ["piano"], "vocals": ["vocals"], "strings": ["strings"]}
    print(f"{'layer':8} {'precision':>9} {'recall':>7} {'F1':>5}")
    for name, names in checks.items():
        _, start, end, fade, _ = PARTS[name]
        truth = (times >= start + fade * 0.25) & (times < end)
        unsure = (times >= start) & (times < start + fade * 0.25)   # barely audible: not scored
        if name == "bass":
            unsure |= times >= 56                                   # the orchestra's cellos play bass notes
        found = active(names)[~unsure]
        truth = truth[~unsure]
        hit = np.sum(found & truth)
        precision, recall = hit / max(1, found.sum()), hit / max(1, truth.sum())
        print(f"{name:8} {precision:9.2f} {recall:7.2f} {2 * precision * recall / max(1e-9, precision + recall):5.2f}")
    piano = layers.get("piano", {}).get("segments", [])
    if piano:
        s = piano[0]
        print(f"piano: first segment starts {s['start'] / 1000:.1f}s (true 24.0), entrance '{s['entrance']}' over {s['fade_ms'] / 1000:.1f}s (true 8.0)")


if __name__ == "__main__":
    main(sys.argv[1])
