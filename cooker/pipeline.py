"""Audio -> Musical Map. The expensive ML results are cached; corrections reuse them without new inference."""
import json
import os
from pathlib import Path

import numpy as np

from . import timing, analysis, audio as audio_mod, dsp, expression, instruments, ml, structure
from .models import installed

DEFAULTS = {"analysis_mode": "balanced", "device": "auto", "use_stems": True, "low_memory": False, "drum_sensitivity": 1.0, "bass_sensitivity": 1.0,
            "vocal_sensitivity": 1.0, "melody_sensitivity": 1.0, "section_sensitivity": 1.0, "build_sensitivity": 1.0,
            "drop_sensitivity": 1.0, "beat_sensitivity": 1.0}


def cache_dir():
    base = os.environ.get("COOKER_CACHE") or os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~/.cache"), "CookerAnalyzer")
    Path(base).mkdir(parents=True, exist_ok=True)
    return Path(base)


class Signals:
    """Everything that needed audio decoding or a model: reused for every re-interpretation."""

    def __init__(self):
        self.audio = None
        self.mix = self.drums = self.bass = self.other = self.vocals = self.piano = None
        self.tags = {}  # model -> (probabilities per window, hop seconds)
        self.beats = self.downbeats = []
        self.beat_confidence = []
        self.models = []
        self.separated = False


def _fallback_beats(mix):
    import librosa
    envelope = librosa.onset.onset_strength(y=mix, sr=dsp.SR, hop_length=dsp.HOP)
    # a very wide tempo prior, so no particular tempo is preferred
    tempo = librosa.feature.tempo(onset_envelope=envelope, sr=dsp.SR, hop_length=dsp.HOP, std_bpm=4.0)
    bpm = float(np.atleast_1d(tempo)[0]) or 120.0
    while bpm < 70:  # fold obvious half and double readings; the operator can still halve or double
        bpm *= 2
    while bpm > 190:
        bpm /= 2
    _, frames = librosa.beat.beat_track(onset_envelope=envelope, sr=dsp.SR, hop_length=dsp.HOP, bpm=bpm, units="frames")
    times = [dsp.frame_ms(i) for i in frames]
    return times, times[::4], [0.5] * len(times)


def listen(path, settings, progress=lambda stage, f: None, cancel=None):
    s = Signals()
    progress("Reading audio", 0)
    s.audio = audio_mod.load(path)
    s.mix = s.audio.mono(dsp.SR)
    ml.check(cancel)
    cached = cache_dir() / f"{s.audio.digest}.npz"
    stored = dict(np.load(cached)) if cached.exists() else {}
    mode = ml.MODES.get(settings.get("analysis_mode"), ml.MODES["balanced"])
    five = installed("spleeter5")
    want_stems = settings.get("use_stems", True) and (five or installed("spleeter")) and ml.available()
    if want_stems:
        if "vocals" not in stored or (five and "piano" not in stored):
            progress("Separating vocals, drums and bass (machine learning)", 0)
            out = ml.stems(s.audio, settings["device"], lambda f: progress("Separating vocals, drums and bass (machine learning)", f), cancel, settings.get("low_memory", False))
            stored.update(out)
        ml.release()
        s.vocals, s.drums, s.bass, s.other = (stored[k] for k in ("vocals", "drums", "bass", "other"))
        s.piano = stored.get("piano") if five else None
        s.separated = True
        s.models.append("Spleeter 5-stem" if five else "Spleeter 4-stem")
    else:
        import librosa
        progress("Isolating sustained sound", 0)
        harmonic = librosa.effects.harmonic(s.mix)
        s.drums, s.bass, s.other, s.vocals = s.mix, harmonic, harmonic, None  # drums need the full mix: a kick has tone too
    ml.check(cancel)
    if installed("beat_this") and ml.available():
        if "beats" not in stored:
            progress("Finding beats and bars (machine learning)", 0)
            b, d, c = ml.beats(s.mix, settings["device"], lambda f: progress("Finding beats and bars (machine learning)", f), cancel)
            stored.update(beats=np.array(b), downbeats=np.array(d), beat_confidence=np.array(c))
        s.beats, s.downbeats, s.beat_confidence = stored["beats"].tolist(), stored["downbeats"].tolist(), stored["beat_confidence"].tolist()
        ml.release()
        s.models.append("Beat This!")
    else:
        progress("Finding beats (signal processing)", 0)
        s.beats, s.downbeats, s.beat_confidence = _fallback_beats(s.mix)
    ml.check(cancel)
    if installed("musicnn") and ml.available():
        features = None
        for model in mode["taggers"]:
            key = f"tags_{model}_{int(mode['hop'] * 100)}"
            if key not in stored:
                progress("Recognising instruments (machine learning)", 0)
                features = ml.tag_features(s.audio) if features is None else features
                probs, hop = ml.tag(features, model, mode["hop"], settings["device"], lambda f: progress(f"Recognising instruments: musicnn {model.upper()}", f), cancel)
                stored[key], stored[key + "_hop"] = probs, np.array(hop)
            s.tags[model] = (stored[key], float(stored[key + "_hop"]))
            s.models.append(f"musicnn {model.upper()} (every {mode['hop']} s)")
    ml.release()
    np.savez_compressed(cached, **stored)
    return s


def steady_grid(beats, kicks, duration):
    """An exact grid through the model's beats, or None when the tempo really changes.

    The model can sit half a beat late in passages with only off-beat sounds, so the tempo is fitted on a
    measure that ignores half-beat shifts, and the kicks decide which half is the beat."""
    t = np.array(beats, float)
    intervals = np.diff(t)
    typical = intervals[np.abs(intervals - np.median(intervals)) < 0.1 * np.median(intervals)]
    if len(typical) < 8:
        return None
    step = float(typical.mean())
    steps = step * np.linspace(0.985, 1.015, 1201)
    strength = np.abs(np.exp(4j * np.pi * t[None, :] / steps[:, None]).sum(axis=1)) / len(t)
    best = int(np.argmax(strength))
    if strength[best] < 0.72:
        return None
    step = float(steps[best])

    def phase_for(step):
        half = np.angle(np.exp(4j * np.pi * t / step).sum()) / (4 * np.pi) % 0.5 * step
        options = [half, half + step / 2]

        def support(phase, times):
            if not len(times):
                return 0
            d = (np.asarray(times, float) - phase + step / 2) % step - step / 2
            return int(np.sum(np.abs(d) < 60))

        by_model, by_kick = [support(p, t) for p in options], [support(p, kicks) for p in options]
        # the model decides; syncopated kicks must not overrule a clear answer, only settle a close one
        if len(kicks) >= 16 and max(by_model) < 2 * min(by_model) and max(by_kick) > 1.25 * min(by_kick):
            return options[int(np.argmax(by_kick))]
        return options[int(np.argmax(by_model))]

    bpm = 60000 / step
    if abs(bpm - round(bpm)) < 0.2:
        step = 60000 / round(bpm)
    return np.arange(phase_for(step), duration, step)


def beat_grid(s, corrections, kicks=()):
    """Apply the operator's tempo, first-beat and bar corrections."""
    duration = s.audio.duration_ms
    beats, _ = timing.clean_beats(s.beats, s.beat_confidence)
    if len(beats) < 8:
        beats = list(range(0, duration, 500))
    detected = 60000 / float(np.median(np.diff(beats)))
    grid = steady_grid(beats, kicks, duration)
    steady = grid is not None
    if not steady:
        grid = np.array(beats, float)
    step = float(np.median(np.diff(grid)))
    scale = corrections.get("tempo_scale", 1.0)
    if corrections.get("bpm"):
        step = 60000 / corrections["bpm"]
        grid = np.arange(corrections.get("first_beat", grid[0] % step), duration, step)
        steady = True
    elif scale == 2:
        grid = np.sort(np.concatenate([grid, (grid[:-1] + grid[1:]) / 2]))
    elif scale == 0.5:
        grid = grid[::2]
    if corrections.get("first_beat") is not None and not corrections.get("bpm"):
        nearest = grid[np.argmin(np.abs(grid - corrections["first_beat"]))]
        grid = grid + (corrections["first_beat"] - nearest)
    grid = [int(round(t)) for t in grid if 0 <= t < duration]
    per_bar = corrections.get("beats_per_bar")
    if not per_bar:
        gaps = [int(np.argmin(np.abs(np.array(grid) - b)) - np.argmin(np.abs(np.array(grid) - a))) for a, b in zip(s.downbeats, s.downbeats[1:])] if grid else []
        per_bar = max((3, 4), key=lambda n: sum(g == n for g in gaps)) if gaps else 4
    if corrections.get("first_downbeat") is not None:
        phase = int(np.argmin(np.abs(np.array(grid) - corrections["first_downbeat"]))) % per_bar
    elif s.downbeats:
        votes = [int(np.argmin(np.abs(np.array(grid) - d))) % per_bar for d in s.downbeats]
        phase = max(range(per_bar), key=votes.count)
    else:
        phase = 0
    if len(grid) < 2:
        raise ValueError("Check the first beat and tempo. At least two beats are required.")
    bpm = round(60000 / float(np.median(np.diff(grid))), 2)
    return grid, grid[phase::per_bar], bpm, steady, per_bar, round(detected, 1)


def interpret(s, settings, corrections=None, progress=lambda stage, f: None, cancel=None, keep_sections=None, keep_instruments=None):
    """Build the Musical Map from cached signals. No model runs here."""
    corrections = corrections or {}
    duration = s.audio.duration_ms
    progress("Drums", 0.1)
    hits = instruments.real_hits(s, analysis.drums(s.drums, settings["drum_sensitivity"], s.separated))
    beats, downs, bpm, steady, per_bar, detected = beat_grid(s, corrections, [h["t"] for h in hits if h["type"] == "kick"])
    if not any(k in corrections for k in ("first_downbeat","first_beat","bpm","tempo_scale")):
        votes = [int(np.argmin(np.abs(np.asarray(beats)-d)))%per_bar for d in s.downbeats]
        phase = timing.bar_phase(beats,votes,per_bar,s,hits)
        downs = beats[phase::per_bar]
    if corrections.get("bar_offset"):
        phase = (beats.index(downs[0]) + int(corrections["bar_offset"])) % per_bar
        downs = beats[phase::per_bar]
    edges_at = ([0] if downs and downs[0] > 600 else []) + downs
    edges = [(a, b) for a, b in zip(edges_at, edges_at[1:] + [duration]) if b - a > 200]
    ml.check(cancel)
    progress("Bass", 0.3)
    bass = analysis.bass(s.bass, edges, s.separated)
    ml.check(cancel)
    progress("Vocals", 0.5)
    vocal = analysis.vocals(s.vocals, s.mix, settings["vocal_sensitivity"]) if s.vocals is not None else []
    progress("Melody and harmony", 0.6)
    harm = analysis.harmony(s.other, edges)
    ml.check(cancel)
    progress("Instruments and chords", 0.7)
    playing = instruments.keep_user_layers(instruments.analyze(s, hits, settings.get("analysis_mode", "balanced")), keep_instruments)
    chord_list = instruments.chords(s, beats)
    ml.check(cancel)
    progress("Structure", 0.85)
    progress("Notes, phrasing and stops", 0.8)
    nuances = expression.analyze(s, settings)
    ml.check(cancel)
    tonal = s.other + s.bass if s.separated else s.mix
    bars = structure.describe_bars(s.mix, edges, hits, vocal, bass, harm, playing, tonal)
    info = structure.label(bars, structure.segments(bars, settings["section_sensitivity"]), bpm, s.vocals is not None,
                           settings["build_sensitivity"], settings["drop_sensitivity"])
    sections = keep_sections or structure.sections(bars, info, duration)
    # how often drum onsets fall on thirds rather than quarters of a beat
    straight = triplet = off = total = 0
    for h in hits:
        i = int(np.searchsorted(beats, h["t"], "right")) - 1
        if 0 <= i < len(beats) - 1:
            x = (h["t"] - beats[i]) / max(1, beats[i + 1] - beats[i])
            total += 1
            off += 0.12 < x < 0.88 and abs(x - 0.5) > 0.08
            if 0.15 < x < 0.88:
                straight += min(abs(x - 0.25), abs(x - 0.75), abs(x - 0.5)) < 0.045
                triplet += min(abs(x - 1 / 3), abs(x - 2 / 3)) < 0.045
    local = []
    for i in range(0, max(1, len(downs) - 4), 4):
        span = downs[min(i + 4, len(downs) - 1)] - downs[i]
        if span > 0:
            local.append({"t": downs[i], "bpm": round(60000 * per_bar * (min(i + 4, len(downs) - 1) - i) / span, 1)})
    energy = [{"t": b["start"], "value": round(0.6 * b["loud"] + 0.4 * b["bass"], 3)} for b in bars]
    conf = float(np.mean(s.beat_confidence)) if s.beat_confidence else 0.3
    return {
        "format": "COOKER_MUSICAL_MAP", "version": 1,
        "track": {"name": s.audio.name, "duration_ms": duration, "digest": s.audio.digest,
                  "loudness_db": round(float(20 * np.log10(np.sqrt(np.mean(np.square(s.mix))) + 1e-9)), 1)},
        "tempo": {"filtered_ms": timing.clean_beats(s.beats, s.beat_confidence)[1], "bpm": bpm, "detected_bpm": detected, "confidence": round(conf * (1.0 if steady else 0.75), 2), "variable": not steady,
                  "half": round(bpm / 2, 2), "double": round(bpm * 2, 2), "local": local, "beats_per_bar": per_bar,
                  "feel": "triplet or swung" if triplet > max(12, straight * 0.7) else "straight", "syncopation": round(off / max(1, total), 2)},
        "beats_ms": beats, "downbeats_ms": downs,
        "bars": [{"start": b["start"], "end": b["end"], **{k: round(float(b[k]), 3) for k in ("loud", "bass", "kick", "density", "vocal", "melody", "high")}, "layers": b["layers"]} for b in bars],
        "sections": sections,
        "drums": hits, "bass": bass, "vocals": vocal,
        "harmony": {**{k: v for k, v in harm.items() if k != "chroma"}, "chords": chord_list},
        "instruments": playing,
        "expression": nuances,
        "arrangement": instruments.arrangement(playing, duration),
        "energy": energy,
        "transitions": [{"t": x["start"], "to": x["type"], "confidence": x["confidence"]} for x in sections[1:]],
        "analysis": {"mode": settings.get("analysis_mode", "balanced"), "models": s.models, "separated_stems": s.separated, "settings": dict(settings), "corrections": dict(corrections)},
    }


def analyze(path, settings=None, corrections=None, progress=lambda stage, f: None, cancel=None):
    settings = {**DEFAULTS, **(settings or {})}
    signals = listen(path, settings, progress, cancel)
    return signals, interpret(signals, settings, corrections, progress, cancel)


def save_map(music_map, path):
    Path(path).write_text(json.dumps(music_map), encoding="utf-8")


def load_map(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("format") != "COOKER_MUSICAL_MAP":
        raise ValueError("This file is not a Musical Map.")
    return data
