"""The nuances of a performance: single notes, sung syllables, bass notes, stops and swells.

The rest of the analysis describes bars and sections. This describes moments, so that the lights can follow the
players instead of a metronome. It is signal processing on the separated stems (no model of its own), so pitch is
an estimate: good enough to place a note low, middle or high in the room, not to transcribe it."""
import numpy as np
from scipy.ndimage import percentile_filter, uniform_filter1d

from . import dsp

STEP_MS = 100
CQT_HOP = 512
LOW_NOTE = 36  # MIDI C2


def _rms(x, hop=dsp.HOP):
    """Loudness, one value per analysis frame."""
    count = 1 + len(x) // hop
    pad = np.pad(x.astype(np.float32), (hop, hop * 2))
    return np.array([np.sqrt(np.mean(pad[i * hop:i * hop + 2 * hop] ** 2)) for i in range(count)], np.float32)


def _scale(x, pct=97):
    top = float(np.percentile(x, pct)) if len(x) else 0.0
    return np.clip(x / (top + 1e-9), 0, 1)


def _onsets(stem, gap_s, lo, hi, sensitivity, floor):
    spec = dsp.spectrogram(stem)
    return dsp.peaks(dsp.flux(spec, lo, hi), gap_s, sensitivity, floor)


def _note(t, end, pitch, strength):
    return {"t": int(t), "d": int(max(80, end - t)), "p": int(pitch), "s": round(float(np.clip(strength, 0, 1)), 2)}


def melodic_notes(stem, sensitivity=1.0):
    """Every struck or bowed note in the instruments: when it starts, how long it rings, roughly how high it is."""
    import librosa
    level = _rms(stem)
    if not len(level) or level.max() < 1e-3:
        return []
    top = float(np.percentile(level, 97))
    onsets = [(i, s) for i, s in _onsets(stem, 0.09, 120, 6000, sensitivity, 0.12) if level[i:i + 6].max(initial=0) > 0.08 * top]
    if not onsets:
        return []
    cqt = np.abs(librosa.cqt(stem.astype(np.float32), sr=dsp.SR, hop_length=CQT_HOP, fmin=librosa.midi_to_hz(LOW_NOTE), n_bins=84))
    # a note is its fundamental and the harmonics above it; summing them avoids picking the octave
    salience = cqt[:60].copy()
    for offset, weight in ((12, 0.6), (19, 0.4), (24, 0.25)):
        salience += weight * cqt[offset:offset + 60]
    per_ms = dsp.SR / CQT_HOP / 1000
    out = []
    times = [dsp.frame_ms(i) for i, _ in onsets]
    for k, (t, (_, strength)) in enumerate(zip(times, onsets)):
        a = int(t * per_ms)
        after = salience[:, a + 1:a + 7]
        if not after.size:
            continue
        before = salience[:, max(0, a - 4):a]
        # what is new at this moment, not what was already ringing
        fresh = after.mean(axis=1) - (0.7 * before.mean(axis=1) if before.size else 0)
        bin_ = int(np.argmax(fresh))
        following = times[k + 1] if k + 1 < len(times) else t + 3000
        limit = min(salience.shape[1], int(min(t + 3000, max(following, t + 120)) * per_ms) + 1)
        ring = salience[bin_, a:limit]
        peak = float(ring[:8].max()) if ring.size else 0.0
        quiet = np.nonzero(ring[4:] < 0.4 * peak)[0]
        end = t + (quiet[0] + 4) / per_ms if quiet.size else min(t + 3000, following)
        out.append(_note(t, end, LOW_NOTE + bin_, strength))
    return out


def sung_notes(stem, mix_level, sensitivity=1.0, lowest=80, highest=900):
    """Syllables and changes of pitch in one voice (also used for the bass)."""
    import librosa
    level = _rms(stem)
    n = min(len(level), len(mix_level))
    level, mix_level = level[:n], mix_level[:n]
    loud = float(np.percentile(level, 97)) if n else 0.0
    if loud < 0.06 * float(np.percentile(mix_level, 97) if n else 1):
        return []  # nothing there but separation leftovers
    smooth = uniform_filter1d(level, 3)
    on = smooth > 0.12 * loud / sensitivity
    f0 = librosa.yin(stem.astype(np.float32), fmin=lowest, fmax=highest, sr=dsp.SR, frame_length=2048, hop_length=dsp.HOP)[:n]
    midi = 69 + 12 * np.log2(np.maximum(f0, 1) / 440)
    midi = np.pad(midi, (0, n - len(midi)), mode="edge")
    attacks = {i for i, _ in _onsets(stem, 0.11, 150, 3500, sensitivity, 0.14)}
    starts, current, run = [], None, 0
    for i in range(n):
        if not on[i]:
            if current is not None:
                starts.append((current, i))
            current, run = None, 0
            continue
        if current is None:
            current, run = i, 0
            continue
        # a new syllable (attack), or the voice moving to another pitch and staying there
        held = np.median(midi[current:i])
        run = run + 1 if abs(midi[i] - held) > 1.4 else 0
        if (i in attacks and i - current >= 6) or run >= 7:
            cut = i - (run - 1 if run >= 7 else 0)
            starts.append((current, cut))
            current, run = cut, 0
    if current is not None:
        starts.append((current, n))
    out = []
    for a, b in starts:
        if b - a < 4:
            continue
        pitch = float(np.median(midi[a + 1:b]))
        out.append(_note(dsp.frame_ms(a), dsp.frame_ms(b), round(pitch), float(level[a:b].max() / (loud + 1e-9))))
    return out


def stops(mix):
    """Short holes in the music: the band cuts out and comes back."""
    level = uniform_filter1d(_rms(mix), 3)
    if len(level) < 200:
        return []
    usual = percentile_filter(level, 75, size=int(4 * dsp.FPS))
    quiet = level < 0.2 * usual
    out, start = [], None
    for i, q in enumerate(np.append(quiet, False)):
        if q and start is None:
            start = i
        elif not q and start is not None:
            length = (i - start) / dsp.FPS
            returns = level[i:i + int(dsp.FPS)]
            if 0.2 <= length <= 3.0 and len(returns) and returns.max() > 0.6 * usual[start] and start > dsp.FPS:
                out.append({"t": dsp.frame_ms(start), "end": dsp.frame_ms(i)})
            start = None
    return out


def swells(mix):
    """Stretches in which the top end keeps opening up: risers, snare rolls, filter sweeps."""
    spec = dsp.spectrogram(mix)
    high = uniform_filter1d(dsp.band(spec, 1800, 10000), int(dsp.FPS * 0.8))
    step, window = int(dsp.FPS / 2), int(dsp.FPS * 4)
    top = float(np.percentile(high, 95)) if len(high) else 0.0
    out = []
    for a in range(0, len(high) - window, step):
        part = high[a:a + window:5]
        rise = np.corrcoef(np.arange(len(part)), part)[0, 1] if part.std() > 1e-9 else 0
        if rise > 0.9 and part[-1] > 1.7 * part[0] and part[-1] - part[0] > 0.2 * top:
            s, e = dsp.frame_ms(a), dsp.frame_ms(a + window)
            if out and s <= out[-1]["end"]:
                out[-1]["end"] = e
            else:
                out.append({"start": s, "end": e})
    return out


def _curve(signal, step_ms=STEP_MS):
    hop = int(dsp.SR * step_ms / 1000)
    n = max(1, len(signal) // hop)
    x = np.pad(signal[:n * hop], (0, max(0, n * hop - len(signal))))
    return [round(float(v), 2) for v in _scale(np.sqrt(np.mean(x.reshape(n, hop) ** 2, axis=1)))]


def analyze(signals, settings=None):
    """Everything above, from the cached signals. Works without stem separation, with less to tell apart."""
    settings = settings or {}
    mix_level = _rms(signals.mix)
    separated = signals.separated
    instruments = signals.other
    if separated and signals.piano is not None:
        instruments = signals.other + signals.piano
    voice = signals.vocals if separated and signals.vocals is not None else None
    return {
        "step_ms": STEP_MS,
        "loud": _curve(signals.mix),
        "voice": _curve(voice) if voice is not None else [],
        "melody": melodic_notes(instruments, settings.get("melody_sensitivity", 1.0)),
        "vocal": sung_notes(voice, mix_level, settings.get("vocal_sensitivity", 1.0)) if voice is not None else [],
        "bass": sung_notes(signals.bass, mix_level, settings.get("bass_sensitivity", 1.0), 32, 260) if separated else [],
        "stops": stops(signals.mix),
        "swells": swells(signals.mix),
    }
