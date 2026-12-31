"""What is playing, when, and how strongly.

Two independent kinds of evidence are combined:
  separation  Spleeter's stems (how much of the sound at this moment is in that stem)
  tagger      musicnn tag probabilities over three-second windows (both musicnn models count as ONE source,
              because they share architecture and similar training, so agreeing is not independent proof)
Hits, sustained and melodic layers come from signal processing on a stem.
"""
import numpy as np

from . import dsp, ml

LAYERS = {"kick": "Kick", "snare": "Snare and clap", "hats": "Hi-hats", "bass": "Bass", "vocals": "Vocals", "piano": "Piano",
          "synth": "Synthesizer", "pads": "Sustained layer (pad-like)", "lead": "Melodic layer (lead-like)", "guitar": "Guitar",
          "strings": "Strings", "ambient": "Ambient texture"}
TAG_WORDS = {"vocals": ["vocal", "vocals", "singing", "voice", "female vocal", "male vocal", "female voice", "male voice", "female vocalists",
                        "male vocalists", "female vocalist", "choir", "choral"],
             "piano": ["piano"], "synth": ["synth"], "guitar": ["guitar"], "strings": ["strings", "violin", "cello"], "drums": ["drums"], "ambient": ["ambient"]}
ON, OFF = 0.45, 0.3


def _tag_series(tags, word, times):
    """Family value per time step, and each model's own value."""
    own = {}
    for model, (probs, hop) in tags.items():
        columns = [ml.TAGS[model].index(w) for w in TAG_WORDS[word] if w in ml.TAGS[model]]
        if columns:
            series = probs[:, columns].max(axis=1)
            own[f"musicnn {model.upper()}"] = np.interp(times, np.arange(len(series)) * hop * 1000, series)
    family = np.mean(list(own.values()), axis=0) if own else np.zeros(len(times))
    return family, own


def _presence(p):
    """musicnn probabilities are not calibrated: on real recordings absent sources sit below 0.1 and present ones above 0.2."""
    return np.clip((p - 0.06) / 0.24, 0, 1)


def _smooth(x, n):
    return np.convolve(np.pad(x, n // 2, mode="edge"), np.ones(n) / n, mode="valid")[:len(x)] if n > 1 else x


def _segments(name, intensity, confidence, evidence, step):
    on, start, out = False, 0, []
    for i, c in enumerate(np.append(confidence, 0)):
        if not on and c >= ON:
            on, start = True, i
        elif on and c < OFF:
            on = False
            out.append([start, i])
    merged = []
    for a, b in out:
        if merged and (a - merged[-1][1]) * step < 1500:
            merged[-1][1] = b
        else:
            merged.append([a, b])
    shortest = 1000 if name in ("kick", "snare", "hats", "bass", "vocals") else 2500
    result = []
    for a, b in merged:
        if (b - a) * step < shortest:
            continue
        level = intensity[a:b]
        third = max(1, len(level) // 3)
        change = float(level[-third:].mean() - level[:third].mean())
        segment = {"start": a * step, "end": b * step, "intensity": round(float(level.mean()), 3), "confidence": round(float(confidence[a:b].mean()), 3),
                   "trend": "increasing" if change > 0.12 else "decreasing" if change < -0.12 else "stable",
                   "entrance": "immediate", "fade_ms": 0, "user": False,
                   "evidence": {k: round(float(v[a:b].mean()), 3) for k, v in evidence.items()}}
        # a slow arrival is a fade-in, not an event: measure how long the level takes to reach most of its size
        usual = float(np.median(level))
        lead = max(0, a - int(4000 / step))
        rise = intensity[lead:b]
        reach = np.nonzero(rise >= 0.75 * usual)[0]
        low = np.nonzero(rise[:reach[0] + 1] <= 0.3 * usual)[0] if len(reach) else []
        if len(reach) and usual > 0.05:
            first = low[-1] if len(low) else 0
            took = (reach[0] - first) * step
            if took >= 3000 and rise[first] < 0.55 * usual:
                segment.update(entrance="gradual", fade_ms=int(took), start=int(lead + first) * step)
        result.append(segment)
    return result


def analyze(signals, hits, mode="balanced"):
    step = 250 if mode == "detailed" else 500
    duration = signals.audio.duration_ms
    n = max(1, duration // step)
    times = (np.arange(n) + 0.5) * step

    def energy(x):
        hop = int(dsp.SR * step / 1000)
        x = np.pad(x[:n * hop], (0, max(0, n * hop - len(x))))
        return np.sqrt(np.mean(x.reshape(n, hop) ** 2, axis=1))

    mix = energy(signals.mix)
    loud = float(np.percentile(mix, 95)) or 1e-9
    gate = np.clip(mix / (0.08 * loud), 0, 1)
    stems = {}
    if signals.separated:
        for name in ("vocals", "drums", "bass", "other", "piano"):
            stem = getattr(signals, name)
            if stem is not None:
                stems[name] = energy(stem)
    share = {k: np.clip(v / (mix + 1e-9), 0, 1.5) for k, v in stems.items()}
    level = {k: np.clip(v / loud, 0, 1) for k, v in stems.items()}
    present = lambda k, lo=0.12, hi=0.45: np.clip((share[k] - lo) / (hi - lo), 0, 1) * gate
    tags = signals.tags
    family, own = {}, {}
    for word in TAG_WORDS:
        family[word], own[word] = _tag_series(tags, word, times)
    zeros = np.zeros(n)
    layers = {}

    def put(name, intensity, confidence, evidence):
        confidence = np.clip(_smooth(confidence, 3), 0, 0.98)
        intensity = np.clip(_smooth(intensity, 3), 0, 1)
        layers[name] = {"label": LAYERS[name], "intensity": [round(float(v), 3) for v in intensity],
                        "confidence": [round(float(v), 3) for v in confidence],
                        "segments": _segments(name, intensity, confidence, evidence, step), "sources": sorted(evidence)}

    # drums: individual hits, found on the drum stem
    for name, kinds, full in (("kick", ("kick",), 3), ("snare", ("snare", "clap"), 2), ("hats", ("closed_hat", "open_hat"), 4)):
        count, strength, trust = np.zeros(n), np.zeros(n), np.zeros(n)
        for h in hits:
            if h["type"] in kinds:
                i = min(n - 1, h["t"] // step)
                count[i] += 1
                strength[i] += h["intensity"]
                trust[i] += h["confidence"]
        window = max(3, int(3000 / step) | 1)
        c, s, t = (_smooth(x, window) * window for x in (count, strength, trust))
        rate = np.clip(c / (full * window * step / 2000), 0, 1)
        conf = np.where(c >= 1.5, t / np.maximum(c, 1e-9) * np.clip(rate * 2.5, 0, 1), 0)
        evidence = {"drum hits (signal processing)": rate}
        if "drums" in stems:
            evidence["Spleeter drum stem"] = present("drums")
            conf = conf * present("drums", 0.06, 0.2)
        if own["drums"]:
            evidence["musicnn 'drums'"] = family["drums"]
        put(name, np.where(c >= 1.5, s / np.maximum(c, 1e-9) * np.sqrt(rate), 0), conf, evidence)

    if "bass" in stems:
        put("bass", level["bass"], 0.92 * present("bass", 0.18, 0.5), {"Spleeter bass stem": present("bass", 0.18, 0.5)})

    def both(name, stem_name, tag_word, weight, lo=0.12, hi=0.45):
        tag_p = _presence(family[tag_word])
        evidence = {**own[tag_word]}
        if stem_name in stems:
            sep = present(stem_name, lo, hi)
            evidence[f"Spleeter {stem_name} stem"] = sep
            conf = np.where(sep > 0.05, weight * sep + (1 - weight) * tag_p, 0.35 * tag_p * gate)
            put(name, level[stem_name], conf, evidence)
        elif own[tag_word]:
            put(name, mix / loud * tag_p, np.minimum(0.65, tag_p) * gate, evidence)

    both("vocals", "vocals", "vocals", 0.78, 0.1, 0.4)
    both("piano", "piano", "piano", 0.7)

    # tag-only instruments are trusted only as far as there is something left in the 'other' stem to be them
    other_room = np.clip((share["other"] - 0.03) / 0.12, 0, 1) if "other" in stems else np.ones(n)
    other_level = level.get("other", mix / loud)
    for name, word in (("synth", "synth"), ("guitar", "guitar"), ("strings", "strings")):
        if own[word]:
            tag_p = _presence(family[word])
            evidence = {**own[word]}
            if "other" in stems:
                evidence["Spleeter 'other' stem has sound"] = other_room
            # no stem of its own: activity follows the tagger's score, weighted by how loud the remainder is
            put(name, np.clip(tag_p * (0.55 + 0.45 * other_level), 0, 1), np.minimum(0.72, tag_p) * other_room * gate, evidence)
    if own["ambient"]:
        put("ambient", mix / loud, np.minimum(0.6, _presence(family["ambient"])) * gate, {**own["ambient"]})

    # sustained versus melodic material in the 'other' stem
    if "other" in stems:
        spec = dsp.spectrogram(signals.other)
        flux = dsp.flux(spec, 150, 5000)
        notes = np.zeros(n)
        for i, _ in dsp.peaks(flux, 0.11, 1.0, 0.22):
            notes[min(n - 1, int(i * 1000 / dsp.FPS) // step)] += 1
        window = max(3, int(4000 / step) | 1)
        rate = _smooth(notes, window) * 1000 / step
        band = spec[:, 8:200] + 1e-7
        flat = np.exp(np.mean(np.log(band), axis=1)) / band.mean(axis=1)
        pitched = np.array([np.clip((0.55 - dsp.mean_between(flat, t - step / 2, t + step / 2)) / 0.35, 0, 1) for t in times])
        mean = _smooth(other_level, window)
        steady = 1 - np.clip(np.sqrt(np.maximum(0, _smooth(other_level ** 2, window) - mean ** 2)) / (mean + 1e-6), 0, 1)
        there = present("other", 0.08, 0.3)
        sustain = there * pitched * np.clip(1.25 - rate / 2.2, 0, 1) * np.clip(steady * 1.4, 0, 1)
        timbre = np.maximum.reduce([_presence(family[w]) for w in ("synth", "ambient", "strings")])
        put("pads", other_level, sustain * (0.65 + 0.3 * timbre), {"sustained notes (signal processing)": sustain, "musicnn synth / ambient / strings": timbre})
        melodic = there * pitched * np.clip((rate - 0.6) / 1.4, 0, 1)
        put("lead", other_level, melodic * (0.62 + 0.3 * _presence(family["synth"])), {"changing notes (signal processing)": melodic, "musicnn synth": _presence(family["synth"])})
    return {"step_ms": step, "layers": layers}


def keep_user_layers(new, old):
    """Layers you edited or switched by hand survive re-analysis."""
    if old:
        for name, layer in old["layers"].items():
            if layer.get("edited"):
                new["layers"][name] = layer
    return new


def arrangement(instruments, duration_ms):
    """Stretches with the same set of instruments, at least four seconds long."""
    names = [n for n in instruments["layers"] if n != "ambient"]
    step = 2000
    runs = []
    for a in range(0, duration_ms, step):
        mid = a + step / 2
        playing = tuple(n for n in names if any(s["start"] <= mid < s["end"] for s in instruments["layers"][n]["segments"]))
        if runs and runs[-1][2] == playing:
            runs[-1][1] = min(duration_ms, a + step)
        else:
            runs.append([a, min(duration_ms, a + step), playing])
    merged = []
    for run in runs:
        if merged and run[1] - run[0] < 4000:
            merged[-1][1] = run[1]
        elif merged and merged[-1][2] == run[2]:
            merged[-1][1] = run[1]
        else:
            merged.append(run)
    out, before = [], set()
    for a, b, playing in merged:
        out.append({"start": a, "end": b, "playing": list(playing), "enters": [n for n in playing if n not in before], "leaves": sorted(before - set(playing))})
        before = set(playing)
    return out


NOTES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def chords(signals, beats):
    """Major and minor triads per beat, smoothed. An estimate: sevenths, inversions and clusters are not named."""
    import librosa
    parts = [getattr(signals, k) for k in ("other", "piano", "bass") if getattr(signals, k) is not None]
    harmonic = np.sum(parts, axis=0) if signals.separated else signals.other
    chroma = librosa.feature.chroma_stft(y=harmonic.astype(np.float32), sr=dsp.SR, n_fft=4096, hop_length=dsp.HOP)
    templates, names = [], []
    for root in range(12):
        for mode, third in (("", 4), ("m", 3)):
            t = np.zeros(12)
            t[[root, (root + third) % 12, (root + 7) % 12]] = (1.0, 0.8, 0.9)
            templates.append(t / np.linalg.norm(t))
            names.append(NOTES[root] + mode)
    templates = np.array(templates)
    if len(beats) < 4:
        return []
    loud = np.percentile(np.abs(harmonic), 95) + 1e-9
    scores, quiet = [], []
    for a, b in zip(beats, beats[1:]):
        i, j = dsp.frame(a), max(dsp.frame(a) + 1, dsp.frame(b))
        c = chroma[:, i:j].mean(axis=1) if i < chroma.shape[1] else np.zeros(12)
        scores.append(templates @ (c / (np.linalg.norm(c) + 1e-9)))
        part = harmonic[int(a * dsp.SR / 1000):int(b * dsp.SR / 1000)]
        quiet.append(not len(part) or np.sqrt(np.mean(part ** 2)) < 0.06 * loud)
    scores = np.array(scores)
    total, back = scores[0].copy(), np.zeros(scores.shape, int)
    for i in range(1, len(scores)):
        best = int(np.argmax(total))
        stay = total >= total[best] - 0.12  # changing chord has a price
        back[i] = np.where(stay, np.arange(24), best)
        total = np.where(stay, total, total[best] - 0.12) + scores[i]
    path = [int(np.argmax(total))]
    for i in range(len(scores) - 1, 0, -1):
        path.append(int(back[i, path[-1]]))
    path.reverse()
    out = []
    for i, k in enumerate(path):
        name = "-" if quiet[i] or scores[i, k] < 0.6 else names[k]
        conf = 0.0 if name == "-" else float(np.clip((scores[i, k] - 0.6) / 0.3, 0.05, 0.9))
        if out and out[-1]["chord"] == name:
            out[-1]["end"] = beats[i + 1]
            out[-1]["_c"].append(conf)
        else:
            out.append({"start": beats[i], "end": beats[i + 1], "chord": name, "_c": [conf]})
    for c in out:
        c["confidence"] = round(float(np.mean(c.pop("_c"))), 2)
    return out


def real_hits(signals, hits):
    """Drop 'drum hits' from moments where the drum stem holds next to nothing: those are note attacks leaking in."""
    if not signals.separated:
        return hits
    size = int(dsp.SR * 0.25)
    out = []
    for h in hits:
        a = max(0, int(h["t"] * dsp.SR / 1000) - size // 4)
        part, whole = signals.drums[a:a + size], signals.mix[a:a + size]
        if len(part) and np.sqrt(np.mean(part ** 2)) >= 0.25 * np.sqrt(np.mean(whole[:len(part)] ** 2)) + 0.004:
            out.append(h)
    return out
