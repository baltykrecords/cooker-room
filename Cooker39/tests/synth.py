"""Synthetic test tracks with known beat and kick times. They check timing and logic; they are NOT real music
and say nothing about vocal or instrument recognition."""
import numpy as np
import soundfile as sf

SR = 44100


def make(plan, tempos, swing=0.0, offbeat_bass=True, kick_drive=1.0, pads=True):
    rng = np.random.default_rng(7)
    out = np.zeros(int(SR * 600), np.float32)
    beats, kicks, t, bar = [], [], 0.0, 0

    def tone(at, length, fn):
        a = int(at * SR)
        x = np.arange(int(length * SR)) / SR
        out[a:a + len(x)] += fn(x).astype(np.float32)

    noise = lambda x: rng.uniform(-1, 1, len(x))
    for n, (kind, bars) in enumerate(plan):
        bpm = tempos[n % len(tempos)]
        beat = 60 / bpm
        for b in range(bars):
            for q in range(4):
                beats.append(t)
                full = kind in ("drop", "main")
                if full or kind == "outro" or (kind == "build" and b < bars - 1):
                    kicks.append(t)
                    tone(t, 0.22, lambda x: np.tanh(kick_drive * (0.8 if full else 0.45) * 1.6 * np.sin(2 * np.pi * (50 * x + 3.2 * (1 - np.exp(-x * 35)))) * np.exp(-x * 17)) * 0.8)
                if full and offbeat_bass:
                    tone(t + beat / 2, beat * 0.45, lambda x: 0.3 * np.sin(2 * np.pi * 55 * x) * np.minimum(1, x * 25) * np.minimum(1, (beat * 0.45 - x) * 25))
                if full and q % 2 == 1:
                    tone(t, 0.18, lambda x: (0.3 * noise(x) + 0.2 * np.sin(2 * np.pi * 190 * x)) * np.exp(-x * 24))
                tone(t + beat * (0.5 + swing), 0.06, lambda x: (0.16 if full else 0.07) * noise(x) * np.exp(-x * 90))
                if kind == "build":
                    r = 1 if b < bars / 2 else (2 if b < bars - 1 else 4)
                    for j in range(r):
                        tone(t + j * beat / r, 0.07, lambda x: (0.1 + 0.2 * b / bars) * noise(x) * np.exp(-x * 40))
                if pads and q == 0 and kind in ("intro", "breakdown", "outro"):
                    f = [220, 262, 196, 247][b % 4]
                    tone(t, beat * 4, lambda x: 0.1 * (np.sin(2 * np.pi * f * x) + np.sin(2 * np.pi * f * 1.5 * x)) * np.minimum(1, x * 3) * np.minimum(1, (beat * 4 - x) * 8))
                t += beat
            bar += 1
    return out[:int(t * SR)], beats, kicks


STD = [("intro", 4), ("build", 4), ("drop", 8), ("breakdown", 4), ("drop", 8), ("outro", 4)]
CASES = {
    "minimal techno 128": dict(plan=STD, tempos=[128], offbeat_bass=False, pads=False),
    "hard techno 150": dict(plan=STD, tempos=[150], kick_drive=2.5),
    "industrial 136": dict(plan=STD, tempos=[136], kick_drive=3.5),
    "deep house 120 swung": dict(plan=STD, tempos=[120], swing=0.12),
    "progressive 124, long intro": dict(plan=[("intro", 16), ("build", 8), ("drop", 8), ("outro", 4)], tempos=[124]),
    "two drops 132": dict(plan=[("intro", 4), ("drop", 8), ("breakdown", 8), ("build", 4), ("drop", 8)], tempos=[132]),
    "tempo change 118 to 134": dict(plan=[("main", 12), ("main", 12)], tempos=[118, 134]),
    "slow 92": dict(plan=STD, tempos=[92], swing=0.1),
}


def write(folder, name):
    audio, beats, kicks = make(**CASES[name])
    path = f"{folder}/{name.replace(' ', '_').replace(',', '')}.wav"
    sf.write(path, audio, SR)
    return path, beats, kicks
