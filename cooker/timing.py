"""Local musical time in milliseconds. Preserve the actual swing of the grid."""
from bisect import bisect_left
from statistics import median


def bar_phase(grid, votes, meter, signals, drums):
    """Vote on musical accents, never shift the audio or the underlying beat times."""
    import numpy as np
    if len(grid) < 8 * meter or not getattr(signals, "separated", False):
        return max(range(meter), key=votes.count) if votes else 0
    from . import dsp
    # Compare both sides of each beat over one measure. Vocal pickups cannot vote.
    score = np.zeros(len(grid))
    for name in ("bass", "drums", "other"):
        x = getattr(signals, name, None)
        if x is None:
            continue
        ix = np.clip(np.round((np.asarray(grid)-25)*dsp.SR/1000).astype(int),0,len(x))
        power = np.r_[0, np.cumsum(np.square(x), dtype=float)]
        rms = np.sqrt(np.maximum(0,np.diff(power[ix]))/np.maximum(1,np.diff(ix)))
        level = rms/(np.quantile(rms,.95)+1e-8)
        avg = np.convolve(level,np.ones(meter)/meter,"valid")
        score[meter:len(grid)-meter] += abs(avg[meter:]-avg[:-meter])
    peaks = [int(j) for j in np.argsort(-score) if meter <= j < len(grid)-meter
             and score[j]>.32 and score[j]==max(score[j-meter+1:j+meter])][:32]
    model = np.bincount(votes,minlength=meter)/max(1,len(votes))
    if len(peaks)<5:
        return int(model.argmax())
    evidence = np.bincount(np.array(peaks)%meter,weights=np.minimum(score[peaks],2),minlength=meter)
    evidence /= evidence.sum()
    kick = np.zeros(meter)
    for h in drums:
        if h["type"]!="kick" or h["confidence"]<.5:
            continue
        j = int(np.searchsorted(grid,h["t"]-80))
        if j<len(grid) and abs(grid[j]-h["t"])<=80:
            kick[j%meter]+=1
    combined = .52*evidence+.40*model+.08*kick/max(1,kick.sum())
    best = int(combined.argmax())
    old = int(model.argmax())
    # Require evidence distributed across the song before overturning Beat This!.
    if votes and best!=old and (combined[best]-combined[old]<.12 or
            len({3*j//len(grid) for j in peaks if j%meter==best})<2):
        return old
    return best


def clean_beats(times, confidence=()):
    """Remove a short double detection only if its neighbours support a single beat.

    Keep both notes in the drum layer. The slower grid drives bar counts, not fills.
    """
    if len(times) < 9:
        return list(times), []
    gaps = [b-a for a,b in zip(times,times[1:])]
    reference = median(gaps)
    valid = [g for g in gaps if 0.73*reference <= g <= 1.27*reference]
    if len(valid) < 6:
        return list(times), []
    typical = median(valid)
    out, removed = [], []
    for i, t in enumerate(times):
        local = [x for x in gaps[max(0,i-10):i+10] if .75*typical < x < 1.25*typical]
        period = median(local) if len(local) >= 4 else typical
        if not out or t-out[-1] >= min(190, .46*period):
            out.append(t)
            continue
        prev = out[-1]
        left = prev-out[-2] if len(out)>1 else 0
        right = times[i+1]-prev if i+1<len(times) else 0
        if abs(left-period) < .20*period or abs(right-period) < .20*period:
            # When the second candidate falls on the established grid, keep that one.
            replace = len(out)>1 and abs(t-out[-2]-period)+20 < abs(left-period)
            if len(out)==1 and len(confidence)==len(times):
                replace = confidence[i] > confidence[i-1]
            removed.append(int(prev if replace else t))
            if replace:
                out[-1]=t
        else:
            out.append(t)
    return out, removed


def period(m, at):
    """Robust local period. Avoid a sudden doubled speed from short subdivisions."""
    fallback = 60000 / max(1, m["tempo"]["bpm"])
    beats = m.get("beats_ms", [])
    if len(beats)<4:
        return fallback
    i = bisect_left(beats, at)
    window = beats[max(0,i-4):i+5]
    gaps = [b-a for a,b in zip(window,window[1:]) if 265 <= b-a <= 1500]
    if len(gaps)<3:
        return fallback
    mid = median(gaps)
    good = [d for d in gaps if abs(d-mid)<=mid*.18]
    return sum(good)/len(good) if len(good)>=3 else fallback


def review(m):
    """Warn about residual gaps without moving a manually set beat."""
    beats=m["beats_ms"]
    for a,b in zip(beats,beats[1:]):
        if not .67 <= (b-a)/period(m,a) <= 1.55:
            yield a
