"""Bar descriptions, boundaries (self-similarity novelty) and conservative section labels."""
import numpy as np

from . import dsp

TYPES = ["intro", "build", "pre-drop", "drop", "main", "verse", "chorus", "breakdown", "bridge", "interlude", "transition", "outro"]


def describe_bars(mix, bar_edges, hits, vocal_regions, bass_info, harm, playing=None):
    import librosa
    spec = dsp.spectrogram(mix)
    rms = np.sqrt(np.mean(spec ** 2, axis=1))
    high = dsp.band(spec, 5500, 11000)
    mfcc = librosa.feature.mfcc(y=mix.astype(np.float32), sr=dsp.SR, n_mfcc=13, hop_length=dsp.HOP, n_fft=2048)
    mfcc = (mfcc - mfcc.mean(axis=1, keepdims=True)) / (mfcc.std(axis=1, keepdims=True) + 1e-9)
    level = np.array(bass_info["level"])
    bars = []
    for n, (a, b) in enumerate(bar_edges):
        inside = [h for h in hits if a <= h["t"] < b]
        beats = 4
        seconds = max(0.2, (b - a) / 1000)
        vocal = sum(max(0, min(b, v["end"]) - max(a, v["start"])) for v in vocal_regions) / max(1, b - a)
        i, j = a // bass_info["step_ms"], max(a // bass_info["step_ms"] + 1, b // bass_info["step_ms"])
        fi, fj = dsp.frame(a), max(dsp.frame(a) + 1, dsp.frame(b))
        bars.append({"start": a, "end": b, "loud": dsp.mean_between(rms, a, b), "high": dsp.mean_between(high, a, b),
                     "bass": float(level[i:j].mean()) if i < len(level) else 0.0,
                     "kick": min(1.5, sum(h["type"] == "kick" for h in inside) / beats),
                     "density": len(inside) / seconds, "vocal": float(min(1, vocal)), "melody": harm["activity"][n],
                     "layers": _layer_levels(playing, a, b),
                     "timbre": mfcc[:, fi:fj].mean(axis=1) if fi < mfcc.shape[1] else np.zeros(13), "chroma": harm["chroma"][n]})
    for key in ("loud", "high", "density"):
        top = float(np.percentile([x[key] for x in bars], 95)) or 1e-9
        for x in bars:
            x[key] = float(min(1, x[key] / top))
    return bars


ARRANGEMENT = ("piano", "synth", "pads", "lead", "guitar", "strings")


def _layer_levels(playing, a, b):
    """How much of this bar each recognised layer is active."""
    out = {}
    if playing:
        for name, layer in playing["layers"].items():
            overlap = sum(max(0, min(b, s["end"]) - max(a, s["start"])) for s in layer["segments"])
            if overlap > 0:
                out[name] = round(float(min(1, overlap / max(1, b - a))), 2)
    return out


def _vector(b):
    return np.concatenate([[b["loud"] * 1.4, b["bass"] * 1.1, b["kick"], b["density"] * 0.8, b["high"] * 0.6, b["vocal"] * 1.2, b["melody"] * 0.8],
                           b["timbre"] * 0.18, b["chroma"] * 0.5, [b["layers"].get(n, 0) * 0.45 for n in ARRANGEMENT]])


def segments(bars, sensitivity=1.0):
    vectors = np.array([_vector(b) for b in bars])
    n, w = len(vectors), 4
    novelty = np.zeros(n)
    for i in range(2, n - 1):
        a, b = vectors[max(0, i - w):i], vectors[i:min(n, i + w)]
        value = np.linalg.norm(a.mean(axis=0) - b.mean(axis=0)) + 0.35 * np.linalg.norm(vectors[i - 1] - vectors[i])
        novelty[i] = value * (1.18 if i % 8 == 0 else 1.1 if i % 4 == 0 else 1.0)
    threshold = novelty.mean() + novelty.std() * 0.45 / min(2, max(0.4, sensitivity))
    cuts = [0]
    for i in np.argsort(-novelty):
        if novelty[i] > threshold and len(cuts) < 30 and all(abs(int(i) - c) >= 4 for c in cuts):
            cuts.append(int(i))
    cuts.sort()
    spread = novelty.std() + 1e-9
    return [{"a": c, "b": cuts[k + 1] if k + 1 < len(cuts) else n,
             "novelty": float(np.clip((novelty[c] - threshold) / spread * 0.4 + 0.5, 0.2, 0.95)) if k else 0.9}
            for k, c in enumerate(cuts)]


def label(bars, segs, tempo_bpm, has_vocal_layer, build_sens=1.0, drop_sens=1.0):
    info = []
    for s in segs:
        part = bars[s["a"]:s["b"]]
        item = dict(s)
        for key in ("loud", "bass", "kick", "density", "high", "vocal", "melody"):
            item[key] = float(np.mean([b[key] for b in part]))
        half = max(1, len(part) // 2)
        first, last = part[:half], part[-half:]
        item["layers"] = [n for n in ARRANGEMENT if np.mean([b["layers"].get(n, 0) for b in part]) > 0.4]
        item["rise"] = sum((np.mean([b[k] for b in last]) - np.mean([b[k] for b in first])) * w for k, w in (("density", 1), ("high", 1), ("loud", 0.6)))
        item["vec"] = np.mean([_vector(b) for b in part], axis=0)
        info.append(item)
    max_e = max(max(0.6 * s["loud"] + 0.4 * s["bass"] for s in info), 1e-6)
    max_k = max(max(s["kick"] for s in info), 0.05)
    groups = []
    for s in info:
        s["e"] = (0.6 * s["loud"] + 0.4 * s["bass"]) / max_e
        s["kick_on"] = s["kick"] / max_k > 0.35
        match = next((g for g in groups if np.linalg.norm(g[1] - s["vec"]) < 0.75), None)
        if match:
            s["group"] = match[0]
        else:
            s["group"] = chr(65 + len(groups) % 26)
            groups.append((s["group"], s["vec"]))
    song_like = has_vocal_layer and (tempo_bpm < 112 or np.mean([s["vocal"] for s in info]) > 0.3)
    for i, s in enumerate(info):
        prev = info[i - 1] if i else None
        nxt = info[i + 1] if i + 1 < len(info) else None
        length = s["b"] - s["a"]
        kind, conf = "main", 0.45
        quiet = s["e"] < 0.6 or not s["kick_on"]
        if i == 0 and (s["e"] < 0.85 or not s["kick_on"]):
            kind, conf = "intro", 0.8
        elif i == len(info) - 1 and (s["e"] < 0.85 or not s["kick_on"]):
            kind, conf = "outro", 0.75
        elif s["kick_on"] and s["e"] > 0.72 and prev and (s["e"] - prev["e"] > 0.16 / drop_sens or (not prev["kick_on"] and s["e"] > prev["e"])):
            kind, conf = ("chorus" if song_like else "drop"), float(np.clip(0.55 + s["e"] - prev["e"], 0.5, 0.93))
        elif nxt and nxt["kick_on"] and nxt["e"] - s["e"] > 0.1 / build_sens and (s["rise"] > 0.06 / build_sens or not s["kick_on"]) and length <= 16:
            if length <= 2 and s["e"] < 0.6:
                kind, conf = "pre-drop", 0.6
            else:
                kind, conf = "build", float(np.clip(0.45 + s["rise"], 0.4, 0.85))
        elif quiet and song_like and ((s["kick_on"] and s["vocal"] > 0.3) or (s["vocal"] > 0.45 and s["kick"] > 0.15)):
            # quieter, but someone is singing over a beat: that is a verse, not a breakdown
            kind, conf = "verse", 0.55
        elif quiet:
            if length <= 4 and prev and nxt and prev["e"] > 0.7 and nxt["e"] > 0.7:
                kind, conf = "interlude", 0.55
            else:
                kind, conf = "breakdown", float(np.clip(0.5 + 0.6 - s["e"], 0.45, 0.9))
        elif song_like:
            if s["vocal"] > 0.35 and s["e"] > 0.8 and sum(x["group"] == s["group"] for x in info) > 1:
                kind, conf = "chorus", 0.62
            elif s["vocal"] > 0.3:
                kind, conf = "verse", 0.55
        confidence = round(float(min(conf, s["novelty"] + 0.2)), 2)
        # an unsure guess is not worth acting on: use the neutral label
        if confidence < 0.42 and kind not in ("intro", "outro"):
            kind = "main"
        s["type"], s["confidence"] = kind, confidence
    return info


CHARACTER = {"intro": "quiet, slow, one colour", "build": "layers adding up", "pre-drop": "near darkness", "drop": "full but focused",
             "main": "steady rhythm", "verse": "restrained, vocal forward", "chorus": "open and bright", "breakdown": "dark, slow, spotlit",
             "bridge": "a change of angle", "interlude": "a short breath", "transition": "moving on", "outro": "layers leaving"}


def sections(bars, info, duration_ms):
    out = []
    for i, s in enumerate(info):
        elements = [name for name, on in (("kick", s["kick"] > 0.3), ("bass", s["bass"] > 0.3), ("vocals", s["vocal"] > 0.2), ("melody", s["melody"] > 0.45), ("busy percussion", s["density"] > 0.55)) if on]
        elements += s["layers"]
        out.append({"id": i + 1, "start": 0 if i == 0 else bars[s["a"]]["start"], "end": bars[s["b"]]["start"] if s["b"] < len(bars) else duration_ms,
                    "type": s["type"], "name": s["type"], "confidence": s["confidence"], "energy": round(s["e"], 2),
                    "density": round(s["density"], 2), "elements": elements, "character": CHARACTER[s["type"]], "group": s["group"], "user": False})
    return out
