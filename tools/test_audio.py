"""Writes a synthetic drum-and-tone track for automated checks:  python tools/test_audio.py out.wav [seconds]"""
import sys

import numpy as np
import soundfile as sf

sr = 44100
seconds = float(sys.argv[2]) if len(sys.argv) > 2 else 40
t = np.arange(int(sr * seconds)) / sr
beat = (t * 2) % 1
kick = np.sin(2 * np.pi * 60 * t) * np.exp(-beat * 18)
hat = np.random.default_rng(1).standard_normal(len(t)) * np.exp(-((t * 4) % 1) * 30) * 0.15
tone = 0.15 * np.sin(2 * np.pi * 220 * t) * ((t % 32) > 16)
sf.write(sys.argv[1], np.clip(0.7 * kick + hat + tone, -1, 1), sr)
