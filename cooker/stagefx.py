"""Music Sync stage extensions. Keep the underlying v4 cues intact."""
import math
from bisect import bisect_right

LASERS = ("wall", "vortex", "cage", "punch", "scissors", "ceiling", "helix", "bloom")
HEADS = ("arch", "focus", "pendulum")
GROUPS = {"ring": ("DANCE_FLOOR",), "runway": ("DANCE_FLOOR", "FLOOR_LEDS"),
          "heat": ("HEATING_ELEMENTS", "MAIN_CEILING_LEDS"), "reactor": ("FAN_LIGHTING",),
          "comet": ("PIXEL_TUBES",)}


def choices(e):
    if e["type"] == "lasers":
        return LASERS if e.get("value") != "off" else ()
    if e["type"] == "movement":
        return HEADS
    if e["type"] == "pattern":
        return tuple(k for k, groups in GROUPS.items() if any(e.get("groups") == [g] for g in groups))
    return ()


def grid(m, settings):
    duration = min(900, m["track"]["duration_ms"] / 1000)
    if settings.get("mode") == "manual" and "import_beats" in settings:
        return settings["import_beats"]
    beats = []
    for ms in m.get("beats_ms", []):
        t = round(ms / 1000, 4)
        if 0 <= t <= duration and (not beats or t - beats[-1] >= .15):
            beats.append(t)
    return beats if 2 <= len(beats) <= 4000 else []


def beat(times, bpm, t):
    if not times:
        return t * bpm / 60
    i = max(0, min(len(times)-2, bisect_right(times, t)-1))
    return i + (t-times[i]) / (times[i+1]-times[i])


def arrange(events, m, o, stretch, color):
    if not o.get("studio_fx", True) or o["density"] == "minimal" or not o["intensity"]:
        return
    bars = m.get("bars", [])
    starts = [b["start"] for b in bars]
    kicks = [h["t"] for h in m.get("drums", []) if h["type"] == "kick"
             and h["confidence"] >= max(.4, o["low_confidence"]) and "kick" not in o["layers_off"]]
    unit = round(60000 / m["tempo"]["bpm"])
    by_section = {}
    for e in events:
        by_section.setdefault(e.get("section"), []).append(e)
    last = -10000
    previous = None
    for i, s in enumerate(m["sections"]):
        cues = sorted(by_section.get(s["id"], ()), key=lambda e: e["t"])
        if not cues or (not s.get("user") and s.get("confidence", 1) < o["low_confidence"]):
            continue
        start, end = s["start"], s["end"]
        peak = s["type"] in ("chorus", "drop")
        build = s["type"] == "build"
        sign = 1 if i % 2 else -1
        hits = [t for t in kicks if start <= t < end]
        lasers = [e for e in cues if e["type"] == "lasers"]
        for j, e in enumerate(lasers):
            t = e["t"]
            stop = lasers[j+1]["t"] if j+1 < len(lasers) else end
            if (e["value"] == "off" or not o["fx"]["lasers"] or stop-t < unit*2
                    or t-last < unit*8 or not (peak or build or s.get("energy", 0) > .58)):
                continue
            bar = bars[max(0, bisect_right(starts, t)-1)] if bars else {}
            drive = sum(t-80 <= h < min(stop, t+4*unit) for h in hits)
            if build:
                mode = "ceiling" if previous=="wall" or bar.get("high",0)>.65 else "wall"
            elif drive >= 3 and any(abs(t-h)<90 for h in hits) and (i+j)%2:
                mode = "bloom" if previous=="punch" or s["type"]=="drop" else "punch"
            elif bar.get("bass", 0) > .55 and (i+j)%3:
                mode = "scissors" if previous=="cage" or bar.get("kick",0)>.65 else "cage"
            else:
                mode = "helix" if previous=="vortex" or bar.get("density",0)>.65 else "vortex"
            e.update(stage=mode, cycle=4 if mode=="punch" else 8 if peak else 16,
                     direction=sign, spread=round(.78 + .46*min(1, bar.get("loud", .5)), 2))
            if mode == "vortex":
                e["banks"] = {"side":"base", "rear":"wall"}
            last,previous = t,mode
        moves = [e for e in cues if e["type"] == "movement" and e.get("pattern") != "none"]
        if moves and o["movement"] and (build or peak or i%3==1):
            e = moves[len(moves)//2]
            e.update(stage="focus" if build else "arch" if peak and i%2 else "pendulum",
                     cycle=8 if peak else 16, direction=-sign)
        for e in cues:
            if e["type"] == "flame_burst" and e["value"] != "FULL STAGE IGNITION" and end-e["t"] >= 2200:
                if i%3 or build:
                    e["value"] = "INWARD SWEEP" if build or i%2 else "STAGE ECHO"
                break
        # Spatial layer under the existing hits, never over another spatial pattern.
        if (stretch > 1 and i%2) or not (peak or build) or not hits or end-start < 4*unit:
            continue
        options = [("heat","HEATING_ELEMENTS"),("runway","FLOOR_LEDS")] if build else [
            ("ring","DANCE_FLOOR"),("comet","PIXEL_TUBES"),("reactor","FAN_LIGHTING"),("runway","FLOOR_LEDS")]
        for mode, group in options[i%len(options):]+options[:i%len(options)]:
            t = hits[0] if not build else next((h for h in hits if h>=end-5*unit), hits[0])
            length = min(8000, unit*(2 if mode=="ring" else 4), end-t)
            if length < unit*2 or group in o.get("group_colors",{}):
                continue
            if any(group in e.get("groups",[]) and e["type"] in
                   ("pattern","flash","strobe","group_disable") and
                   e["t"] < t+length and e["t"]+e.get("dur",1)>t for e in events):
                continue
            tint = next((e["color"] for e in cues if e.get("color") and group in e.get("groups",[])), color)
            events.append(dict(t=t, section=s["id"], type="pattern", pattern="wave", groups=[group],
                               stage=mode, direction=sign, color=tint, intensity=1 if mode=="ring" else min(.74,o["intensity"]),
                               dur=length, step=length, hold=length))
            break
    events.sort(key=lambda e:e["t"])


def phrases(events, m, o):
    """Keep distinct impacts and blackouts. Retain the active motif through small fills."""
    if not o.get("studio_fx", True) or o["density"]=="minimal":
        return
    from . import timing
    cues = [e for e in events if e["type"]=="lasers"]
    sections = {s["id"]:s for s in m["sections"]}
    kept, remove = [], set()
    for e in cues:
        s = sections[e["section"]]
        last = kept[-1] if kept else None
        period = timing.period(m,e["t"])
        impact = s["type"] in ("chorus","drop") and abs(e["t"]-s["start"])<100
        if last and last["value"]!="off" and e["value"]!="off" and not e.get("manual"):
            span = (e["t"]-last["t"])/period
            if (span < 7.4 and not impact) or (span < 3.5 and impact and last["section"]==e["section"]):
                remove.add(id(e))
                continue
            if not impact and last["section"]==e["section"] and last.get("stage") and span < 20:
                # The second half of a phrase evolves the geometry, not the palette.
                if not e.get("stage") or e.get("stage")==last["stage"]:
                    for key in ("stage","value","direction","banks","colors","cycle","lift"):
                        if key in last:
                            e[key]=last[key]
                        else:
                            e.pop(key,None)
                    e["spread"]=round(max(.62,min(1.38,1.96-last["spread"])),2)
        kept.append(e)
    events[:] = [e for e in events if id(e) not in remove]
    times = grid(m,o)
    bpm = m["tempo"]["bpm"]
    for i,e in enumerate(kept):
        if not e.get("stage") or e.get("manual"):
            continue
        stop = kept[i+1]["t"] if i+1<len(kept) else m["track"]["duration_ms"]
        span = beat(times,bpm,stop/1000)-beat(times,bpm,e["t"]/1000)
        e["cycle"] = max(2,min(e["cycle"],round(span,2)))
        if e["stage"] in ("ceiling","wall","helix"):
            e["lift"] = round(.65 + .35*sections[e["section"]].get("energy",.6),2)


def weight(e, u, age):
    mode = e["stage"]
    phase = age if e.get("direction",1)>0 else 1-age
    x,z = u["x"],u["z"]
    def crest(d,w):
        v = max(0,1-abs(d)/w)
        return v*v*(3-2*v)
    if mode=="ring":
        return crest(math.hypot(x,z)-phase*44,10)
    if mode=="runway":
        return crest(z-(phase*104-52),15)
    if mode=="heat":
        d = phase*1.6-.15-u["row"]/max(1,u["rows"]-1)
        return crest(d,.15) if d<0 else math.exp(-4*d)
    if mode=="reactor":
        return .775+.225*math.cos(2*math.atan2(z+70,x)-phase*math.tau)
    return crest(u["row"]/max(1,u["rows"]-1)-phase,.3)
