"""Bar descriptions, boundaries (self-similarity novelty) and conservative section labels."""
import numpy as np

from . import dsp

TYPES = ["intro", "build", "pre-drop", "drop", "main", "verse", "pre-chorus", "chorus", "breakdown", "bridge", "interlude", "transition", "outro"]


def _tunes(tonal, bar_edges):
    """What is being played in each bar: the notes of its first and second half. Used to find parts that come back."""
    import librosa
    chroma = librosa.feature.chroma_cqt(y=tonal.astype(np.float32), sr=dsp.SR, hop_length=512)
    out = []
    for a, b in bar_edges:
        i = min(chroma.shape[1] - 2, int(a / 1000 * dsp.SR / 512))
        piece = chroma[:, i:max(i + 2, int(b / 1000 * dsp.SR / 512))]
        halves = np.array_split(piece, 2, axis=1)
        v = np.concatenate([h.mean(axis=1) - h.mean() for h in halves])
        out.append(v / (np.linalg.norm(v) + 1e-9))
    return out


def describe_bars(mix, bar_edges, hits, vocal_regions, bass_info, harm, playing=None, tonal=None):
    import librosa
    tunes = _tunes(mix if tonal is None else tonal, bar_edges)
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
                     "layers": _layer_levels(playing, a, b), "tune": tunes[n],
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
    # Permit a brief stop just before an impact. For long sections find a
    # musically supported internal change rather than imposing a fixed length.
    for c in sorted(cuts)[1:]:
        if c<6 or bars[c]["kick"]<.35:
            continue
        for width in (2,1):
            k=c-width
            if (min(abs(k-j) for j in cuts if j!=c)>=4 and
                    max(b["kick"] for b in bars[k:c])<.12 and
                    bars[c]["loud"]-np.mean([b["loud"] for b in bars[k:c]])>.25 and
                    bars[k-1]["loud"]-bars[k]["loud"]>.18):
                cuts.append(k)
                break
    edges=sorted(cuts)+[n]
    for a,b in zip(edges,edges[1:]):
        if b-a>20 and len(cuts)<30:
            k=max(range(a+6,b-5),key=lambda j:novelty[j]*(1.15 if (j-a)%4==0 else 1))
            if novelty[k]>.68*threshold:
                cuts.append(k)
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
        # an unsure guess is not worth acting on: use the neutral label. A part without a kick stays quiet, though.
        if confidence < 0.42 and kind not in ("intro", "outro"):
            kind = "main" if s["kick_on"] or s["e"] >= 0.6 else "breakdown"
        s["type"], s["confidence"], s["song_like"] = kind, confidence, song_like
    _second_look(bars, info, song_like)
    for i,s in enumerate(info):
        if not i or i==len(info)-1:
            continue
        prev,nxt=info[i-1],info[i+1]
        if s["b"]-s["a"]<=2 and s["e"]<.6 and nxt["kick_on"] and nxt["e"]>.75:
            s.update(type="pre-drop",confidence=.7)
        elif s["type"]=="chorus" and s["vocal"]<.22 and s["kick_on"] and s["e"]>.76:
            s["type"]="drop"
        elif s["type"]=="chorus" and s["vocal"]>.4 and "tune" in bars[0]:
            # A loud sung verse need not be a hook. Require a later or earlier
            # melodic return as well as a contrasting, stronger hook.
            other=[p for p in info if p is not s and p["vocal"]>.35 and p["e"]>.72]
            if other and max(p["e"] for p in other)>s["e"]+.12 and _returns(bars,s,other)<.25:
                s.update(type="verse",confidence=.58)
        if s["type"]=="main" and s["vocal"]<.2:
            s["role"]="post-chorus" if prev["type"]=="chorus" else "instrumental"
    return info


def _returns(bars, part, others):
    """Share of the bars of `part` whose music (a run of four bars) is also played somewhere in `others`."""
    pool = [j for s in others for j in range(s["a"], s["b"])]
    if not pool:
        return 0.0
    found = 0
    for j in range(part["a"], part["b"]):
        best = 0.0
        for q in pool:
            pairs = [(j + k, q + k) for k in range(-1, 3) if 0 <= j + k < len(bars) and 0 <= q + k < len(bars)]
            best = max(best, float(np.mean([bars[x]["tune"] @ bars[y]["tune"] for x, y in pairs])))
        found += best >= 0.6
    return found / max(1, part["b"] - part["a"])


def _second_look(bars, info, song_like):
    """Judgements that need the whole song: bridges, verses that only looked neutral, drops after the last chorus."""
    hooks = [i for i, s in enumerate(info) if s["type"] in ("chorus", "drop")]
    total = max(1, bars[-1]["end"])
    for i in hooks:
        s = info[i]
        before, after = [info[j] for j in hooks if j < i], [info[j] for j in hooks if j > i]
        position = bars[s["a"]]["start"] / total
        # a "chorus" late in the song that sounds like no other chorus, with a real chorus still to come, is the bridge
        if song_like and len(before) >= 2 and after and 0.45 <= position <= 0.85 and s["b"] - s["a"] >= 4 and "tune" in bars[0]:
            if _returns(bars, s, before + after) < 0.3:
                s["type"], s["confidence"] = "bridge", 0.65
    for i, s in enumerate(info):
        previous = info[i - 1] if i else None
        if s["type"] == "breakdown" and previous and previous["type"] == "intro" and s["vocal"] > 0.45 and s["density"] > 0.25:
            s["type"] = "verse"  # singing over light percussion right after the intro
        elif s["type"] == "main" and song_like and s["vocal"] > 0.6:
            s["type"], s["confidence"] = "verse", max(s["confidence"], 0.5)
        elif s["type"] == "main" and previous and previous["type"] in ("chorus", "drop") and s["e"] > 0.85 and s["vocal"] < 0.25 and s["kick_on"]:
            s["type"], s["confidence"] = "drop", 0.62


def split_long_builds(info, longest=10):
    """Half a minute cannot be one build-up: the start of a very long one is a bridge, the last eight bars build."""
    out = []
    for s in info:
        if s["type"] == "build" and s["b"] - s["a"] > longest:
            cut = s["b"] - 8
            out.append({**s, "b": cut, "type": "bridge" if s["vocal"] > 0.3 else "breakdown", "confidence": 0.55})
            out.append({**s, "a": cut})
        else:
            out.append(s)
    return out


def mark_pre_choruses(bars, info):
    """The sung lead-in to a chorus: a short part of its own between the verse and the chorus, or the end of a
    long verse that is played again before another chorus."""
    def length(s):
        return s["b"] - s["a"]

    def sung(a, b):
        return float(np.mean([x["vocal"] for x in bars[a:b]])) >= 0.4

    hooks = [i for i in range(1, len(info)) if info[i]["type"] in ("chorus", "drop") and info[i].get("song_like")]
    found = []
    for i in hooks:
        p, before = info[i - 1], info[i - 2] if i >= 2 else None
        if not before or before["type"] not in ("verse", "main") or p["type"] not in ("build", "breakdown", "verse", "main"):
            continue
        # a verse that merely got cut in two is not a lead-in: something has to change
        changes = p["type"] in ("build", "breakdown") or abs(p["density"] - before["density"]) > 0.15 or abs(p["e"] - before["e"]) > 0.12
        if 3 <= length(p) <= 10 and sung(p["a"], p["b"]) and changes:
            p["type"], p["confidence"] = "pre-chorus", 0.65
            found.append(p)
    out = list(info)
    for i in reversed(hooks):
        p = out[i - 1]
        if not found or p["type"] not in ("verse", "main") or length(p) < 12:
            continue
        tail = {**p, "a": p["b"] - 8, "type": "pre-chorus", "confidence": 0.6}
        if "tune" in bars[0] and sung(tail["a"], tail["b"]) and _returns(bars, tail, found) >= 0.6:
            out[i - 1:i] = [{**p, "b": tail["a"]}, tail]
    return out


CHARACTER = {"intro": "quiet, slow, one colour", "build": "layers adding up", "pre-drop": "near darkness", "drop": "full but focused",
             "main": "steady rhythm", "verse": "restrained, vocal forward", "pre-chorus": "lifting into the chorus", "chorus": "open and bright", "breakdown": "dark, slow, spotlit",
             "bridge": "a change of angle", "interlude": "a short breath", "transition": "moving on", "outro": "layers leaving"}


def sections(bars, info, duration_ms):
    out, info = [], mark_pre_choruses(bars, split_long_builds(info))
    for i, s in enumerate(info):
        elements = [name for name, on in (("kick", s["kick"] > 0.3), ("bass", s["bass"] > 0.3), ("vocals", s["vocal"] > 0.2), ("melody", s["melody"] > 0.45), ("busy percussion", s["density"] > 0.55)) if on]
        elements += s["layers"]
        out.append({"role": s.get("role",s["type"]), "id": i + 1, "start": 0 if i == 0 else bars[s["a"]]["start"], "end": bars[s["b"]]["start"] if s["b"] < len(bars) else duration_ms,
                    "type": s["type"], "name": s["type"], "confidence": s["confidence"], "energy": round(s["e"], 2),
                    "density": round(s["density"], 2), "elements": elements, "character": CHARACTER[s["type"]], "group": s["group"], "user": False})
    return out
