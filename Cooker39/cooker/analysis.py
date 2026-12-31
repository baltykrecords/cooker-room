"""Drum, bass, vocal and harmony layers. They work on separated stems when available, otherwise on a
harmonic/percussive split of the mix (with lower confidence)."""
import numpy as np

from . import dsp


def _decay(energy, i, share):
    window = energy[i:i + 6]
    if not len(window):
        return 0.0
    at = i + int(np.argmax(window))
    peak = energy[at]
    k = at
    while k < len(energy) and k < at + 50 and energy[k] > peak * share:
        k += 1
    return (k - at) / dsp.FPS


def drums(signal, sensitivity=1.0, separated=True):
    """Probable percussion hits with a confidence each. Types are estimates from the hit's shape."""
    spec = dsp.spectrogram(signal)
    low, body = dsp.flux(spec, 25, 150), dsp.flux(spec, 150, 420)
    mid, pres, high = dsp.flux(spec, 420, 2500), dsp.flux(spec, 2500, 5500), dsp.flux(spec, 6000, 11000)
    e_low, e_mid, e_high, e_tom = dsp.band(spec, 25, 150), dsp.band(spec, 420, 2500), dsp.band(spec, 6000, 11000), dsp.band(spec, 80, 260)
    base = 0.95 if separated else 0.72
    hits = []

    def add(kind, i, strength, confidence, alt=None, length=0):
        hit = {"type": kind, "t": dsp.frame_ms(i), "intensity": round(float(strength), 3),
               "confidence": round(float(np.clip(confidence * base, 0, 0.99)), 3), "dur": int(length * 1000)}
        if alt:
            hit["alt"] = alt
        hits.append(hit)

    kick_frames = []
    mid_top = float(np.percentile(mid, 99)) or 1e-9
    for i, strength in dsp.peaks(low, 0.2, sensitivity, 0.18):
        window = e_low[i:i + 5]
        if not len(window):
            continue
        at = i + int(np.argmax(window))
        after = float(e_low[min(at + 3, len(e_low) - 1)] / (e_low[at] + 1e-9))
        click = float(mid[i:i + 2].max() / mid_top)
        if 0.12 <= after <= (0.88 if separated else 0.8):
            add("kick", i, strength, 0.45 + 0.3 * max(0, 1 - abs(after - 0.4) / 0.5) + 0.25 * strength, length=_decay(e_low, i, 0.3))
            kick_frames.append(i)
        elif after > 0.8 and click > 0.7:
            add("kick", i, strength, 0.4 + 0.2 * strength, alt="bass attack")
            kick_frames.append(i)
    near = lambda frames, i: any(abs(f - i) <= 3 for f in frames)

    snap = 0.3 * body + 0.45 * mid + 0.25 * pres
    snare_frames = []
    for i, strength in dsp.peaks(snap, 0.2, sensitivity, 0.28):
        window = e_mid[i:i + 5]
        at = i + int(np.argmax(window))
        sustain = float(e_mid[min(at + 3, len(e_mid) - 1)] / (e_mid[at] + 1e-9))
        b, m, p = float(body[i]) + 1e-9, float(mid[i]) + 1e-9, float(pres[i])
        if sustain < 0.045:
            continue
        if near(kick_frames, i) and p < m * 0.5 and b > m:
            continue
        tone = spec[at:at + 3, 4:13].mean(axis=0)
        pitched = float(tone.max() / (tone.mean() + 1e-9))
        ring = _decay(e_tom, i, 0.3)
        if pitched > 4.5 and p < m * 0.35 and ring > 0.12:
            add("tom", i, strength, 0.35 + 0.2 * strength, alt="percussion", length=ring)
        elif strength < 0.3:
            add("percussion", i, strength, 0.35 + 0.3 * strength)
        elif b > m * 0.75:
            add("snare", i, strength, 0.4 + 0.55 * strength, alt="clap")
            snare_frames.append(i)
        else:
            add("clap", i, strength, 0.38 + 0.5 * strength, alt="snare")
            snare_frames.append(i)

    for i, strength in dsp.peaks(high, 0.09, sensitivity, 0.14):
        length = _decay(e_high, i, 0.4)
        confidence = 0.35 + 0.55 * strength - (0.2 if near(snare_frames, i) else 0) - (0.1 if near(kick_frames, i) else 0)
        if confidence < 0.3:
            continue
        kind = "closed_hat" if length < 0.1 else ("open_hat" if length < 0.45 or strength < 0.45 else "cymbal")
        add(kind, i, strength, confidence, alt={"closed_hat": "open_hat", "open_hat": "cymbal", "cymbal": "open_hat"}[kind], length=length)
    return sorted(hits, key=lambda h: h["t"])


def bass(signal, bar_edges, separated=True):
    """Sustained bass level, note changes, dropouts and returns. Kept apart from kick detection."""
    import librosa
    spec = dsp.spectrogram(signal)
    level = dsp.band(spec, 30, 220)
    sub = dsp.band(spec, 22, 70)
    top = float(np.percentile(level, 95)) or 1e-9
    curve = np.clip(level / top, 0, 1)
    events = []
    bars = [dsp.mean_between(curve, a, b) for a, b in bar_edges]
    for i in range(1, len(bars)):
        a = bar_edges[i][0]
        if bars[i] < 0.12 and bars[i - 1] > 0.35:
            events.append({"type": "dropout", "t": a, "confidence": 0.85 if separated else 0.6})
        if bars[i] > 0.45 and bars[i - 1] < 0.15:
            events.append({"type": "return", "t": a, "confidence": 0.85 if separated else 0.6})
    if separated and len(signal) > 4096:
        f0 = librosa.yin(signal.astype(np.float32), fmin=32, fmax=220, sr=dsp.SR, frame_length=2048, hop_length=dsp.HOP)
        notes = np.round(12 * np.log2(np.maximum(f0, 1) / 440) + 69)
        last, run, start = None, 0, 0
        for i, note in enumerate(notes[:len(curve)]):
            if curve[i] < 0.25:
                run = 0
                continue
            if run and note == notes[start]:
                run += 1
            else:
                run, start = 1, i
            if run == 8 and note != last:
                if last is not None:
                    events.append({"type": "note_change", "t": dsp.frame_ms(start), "confidence": 0.55, "note": int(note)})
                last = note
    step = 5
    return {"step_ms": int(step * 1000 / dsp.FPS), "level": [round(float(v), 3) for v in curve[::step]],
            "sub_share": round(float(sub.sum() / (level.sum() + sub.sum() + 1e-9)), 3), "events": sorted(events, key=lambda e: e["t"])}


def vocals(stem, mix, sensitivity=1.0):
    """Vocal regions from the separated vocal stem. Speech, lead and backing vocals are not told apart."""
    spec_v, spec_m = dsp.spectrogram(stem), dsp.spectrogram(mix)
    v = dsp.band(spec_v, 200, 5000)
    m = dsp.band(spec_m[:len(spec_v)], 200, 5000)
    k = 8
    v = np.convolve(v, np.ones(k) / k, "same")
    m = np.convolve(m, np.ones(k) / k, "same")
    ratio = np.clip(v / (m + 1e-9), 0, 1.5)
    loud = float(np.percentile(v, 95))
    if loud < 0.1 * float(np.percentile(m, 95)):
        return []
    on = (v > loud * 0.26 / sensitivity) & (ratio > 0.25 / sensitivity)
    regions, start = [], None
    for i, flag in enumerate(on):
        if flag and start is None:
            start = i
        if start is not None and not on[i:i + int(0.35 * dsp.FPS)].any():
            regions.append((start, i))
            start = None
    if start is not None:
        regions.append((start, len(on)))
    out = []
    for a, b in regions:
        length = (b - a) / dsp.FPS
        if length < 0.3:
            continue
        share = float(ratio[a:b][on[a:b]].mean()) if on[a:b].any() else 0
        out.append({"start": dsp.frame_ms(a), "end": dsp.frame_ms(b), "kind": "passage" if length >= 1.5 else "short",
                    "intensity": round(float(min(1, v[a:b].mean() / (loud + 1e-9))), 3),
                    "confidence": round(float(np.clip(0.25 + share * 0.8 + min(0.15, length / 20), 0, 0.97)), 3)})
    return out


def harmony(signal, bar_edges):
    """Chroma per bar, harmonic changes, melodic activity and a rough tonal character."""
    import librosa
    chroma = librosa.feature.chroma_stft(y=signal.astype(np.float32), sr=dsp.SR, n_fft=4096, hop_length=dsp.HOP)
    spec = dsp.spectrogram(signal)
    melody = dsp.band(spec, 220, 4000)
    top = float(np.percentile(melody, 95)) or 1e-9
    per_bar, activity = [], []
    for a, b in bar_edges:
        i, j = dsp.frame(a), max(dsp.frame(a) + 1, dsp.frame(b))
        c = chroma[:, i:j].mean(axis=1) if i < chroma.shape[1] else np.zeros(12)
        per_bar.append(c / (np.linalg.norm(c) + 1e-9))
        activity.append(float(min(1, dsp.mean_between(melody, a, b) / top)))
    changes = []
    for i in range(1, len(per_bar)):
        similarity = float(np.dot(per_bar[i], per_bar[i - 1]))
        if similarity < 0.86 and activity[i] > 0.25:
            changes.append({"t": bar_edges[i][0], "strength": round(1 - similarity, 3),
                            "confidence": round(float(np.clip((0.9 - similarity) * 3, 0.2, 0.8)), 3)})
    total = np.sum(per_bar, axis=0) if per_bar else np.zeros(12)
    major = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
    minor = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
    scores = [(float(np.corrcoef(total, np.roll(profile, k))[0, 1]), k, mode) for profile, mode in ((major, "major"), (minor, "minor")) for k in range(12)] if total.any() else [(0, 0, "major")]
    best = max(scores)
    key = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"][best[1]] + " " + best[2]
    return {"changes": changes, "activity": [round(v, 3) for v in activity], "chroma": per_bar,
            "key": key, "key_confidence": round(float(np.clip(best[0], 0, 1)), 2)}
