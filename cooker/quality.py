"""Judges the finished show as a viewer would see it, then repairs specific weaknesses.

It measures the preset by running the same playback model the game uses. The numbers say whether the room is
empty, static or repetitive; they cannot say whether a show is good. Only watching it can.
"""
import copy
from collections import Counter

from . import follow, rig, timing, preset as preset_mod
from .design import GROUPS, palette, section_colors, section_palette, tune

ROOM = [g for g in GROUPS if g not in ("STROBES", "BLINDERS", "COOLING_ZONE_LEDS", "AMBIENT")]
SAMPLE = 0.125


def sample(data):
    """Eight times a second: brightness of every group, and what the composition consists of."""
    playback = preset_mod.Playback(data["events"], data["settings"]["defaultColor"])
    out = []
    t = 0.0
    while t < data["track"]["duration"]:
        state = playback.at(t)
        bright = {}
        for g in GROUPS:
            x = state["groups"][g]
            b = x["bright"] if x["on"] else 0.0
            for p in state["patterns"]:
                if g in p[4]:
                    if g in rig.POINTS:
                        units = rig.group(g)
                        share = sum(preset_mod.weight(p, u) for u in units) / max(1, len(units))
                    else:
                        share = 1.0 if p[0]["pattern"] == "pulse" else .35
                    env = min(1, p[2]*2.5) if g=="DANCE_FLOOR" else p[2]
                    b += max(0, p[0].get("intensity", 1) - b) * env * share
            bright[g] = min(1.0, max(.55, b) if g=="FAN_LIGHTING" else b)
        patterns = frozenset((g, p[0]["pattern"]) for p in state["patterns"] for g in p[4])
        colors = tuple(state["groups"][g]["color"] for g in ("HEATING_ELEMENTS", "MAIN_CEILING_LEDS", "MOVING_HEADS", "PIXEL_TUBES"))
        composition = (state["move"]["pattern"], round(state["move"].get("speed", 1), 1), colors, state["laser"], patterns)
        out.append({"t": t, "bright": bright, "composition": composition, "flame": 0 <= state["flame"] < 1.5, "co2": 0 <= state["co2"] < 1.5})
        t += SAMPLE
    return out


def room_jumps(data, step=0.04):
    """Times at which the brightness of the whole room jumps up, strobes aside."""
    playback = preset_mod.Playback([e for e in data["events"] if e["type"] != "strobe"], data["settings"]["defaultColor"])
    low, out, t = 1.0, [], 0.0
    while t < data["track"]["duration"]:
        groups = playback.at(t)["groups"]
        level = sum(groups[g]["bright"] for g in ROOM if groups[g]["on"]) / len(ROOM)
        low = min(low, level)
        if level - low >= 0.2:
            out.append(t)
            low = level
        t += step
    return out


def limit_jumps(events, music_map, settings, passes=6):
    """Never more than three room-wide jumps in a second, however many layers happen to land together.

    Takes single hits out of the widest layers around the fourth jump, until the show is within the limit."""
    events = copy.deepcopy(events)
    for _ in range(passes):
        jumps = room_jumps(preset_mod.export(music_map, events, settings))
        too_many = [t * 1000 for i, t in enumerate(jumps) if i >= 3 and t - jumps[i - 3] < 1.0]
        if not too_many:
            break
        for at in too_many:
            near = lambda t: at - 130 <= t <= at + 20
            found = [e for e in events if e["type"] in ("hits", "pattern", "pulse", "flash")
                     and any(near(e["t"] + x) for x in e.get("times", [0]))]
            if not found:
                continue
            # the layer that lights the most goes first: whole-group hits before patterns over single lamps
            widest = max(found, key=lambda e: (e["type"] == "hits", len(e.get("groups", [])), len(e.get("fixtures", []))))
            if "times" in widest:
                widest["times"] = [x for x in widest["times"] if not near(widest["t"] + x)]
                if not widest["times"]:
                    events.remove(widest)
            else:
                events.remove(widest)
    return events


def running_patterns(data, t):
    return {(g, e["pattern"]) for e in data["events"] if e["type"] == "pattern" and e["time"] <= t < e["time"] + e["duration"] for g in e["groups"]}


def patterns_over_time(data, times):
    """running_patterns() for a rising list of times, in one pass over the events."""
    events = [e for e in data["events"] if e["type"] == "pattern"]
    out, active, i = [], [], 0
    for t in times:
        while i < len(events) and events[i]["time"] <= t:
            active.append(events[i])
            i += 1
        active = [e for e in active if t < e["time"] + e["duration"]]
        out.append(frozenset((g, e["pattern"]) for e in active for g in e["groups"]))
    return out


def evaluate(data, music_map, settings=None):
    if settings:
        tune(music_map, settings)
    samples = sample(data)
    active = [[g for g in ROOM if s["bright"][g] > 0.18] for s in samples]
    density = [sum(s["bright"][g] for g in ROOM) / len(ROOM) for s in samples]
    # "static" means the composition (movement, colours, which patterns are running) has not changed
    keys = []
    for s, running in zip(samples, patterns_over_time(data, [x["t"] for x in samples])):
        c = s["composition"]
        keys.append((c[0], c[1], c[2], c[3], running))
    stretches, start = [], 0
    for i in range(1, len(keys) + 1):
        if i == len(keys) or keys[i] != keys[start]:
            stretches.append((samples[start]["t"], (i - start) * SAMPLE))
            start = i
    changes = len(stretches)
    empty, begin = [], None
    for i, groups in enumerate(active + [ROOM]):
        if len(groups) < 4 and begin is None:
            begin = i
        elif len(groups) >= 4 and begin is not None:
            if (i - begin) * SAMPLE >= 4:
                empty.append((begin * SAMPLE, (i - begin) * SAMPLE))
            begin = None
    impacts = []
    for s in music_map["sections"]:
        if s["type"] in ("drop", "chorus") and s["start"] > 8000:
            i = int(s["start"] / 1000 / SAMPLE)
            span = max(2, round(timing.period(music_map, s["start"])*4 / (1000*SAMPLE)))
            before, after = density[max(0, i-span):i], density[i:i+span]
            if before and after:
                # A short, precisely timed impact matters even when the following beats leave space.
                attack = max(after[:max(2, span//4)])
                impact = .65 * sum(after)/len(after) + .35 * attack
                impacts.append((s["start"] / 1000, impact / max(.02, sum(before)/len(before))))
    bar = 60 / data["track"]["bpm"] * music_map["tempo"].get("beats_per_bar", 4)
    signatures = []
    t = 0.0
    while t + bar * 4 <= data["track"]["duration"]:
        signatures.append(frozenset(running_patterns(data, t + bar)) | {("move", keys[min(len(keys) - 1, int((t + bar) / SAMPLE))][0])})
        t += bar * 4
        bar = timing.period(music_map, t*1000) * music_map["tempo"].get("beats_per_bar",4) / 1000
    repeated = sum(a == b for a, b in zip(signatures, signatures[1:]))
    colors = {e["color"].upper() for e in data["events"] if "color" in e and e["type"] != "confetti"}
    allowed = colors
    if settings:
        allowed = {c.upper() for c in palette(settings)} | {c.upper() for c in settings.get("group_colors", {}).values()}
        for s in music_map["sections"]:  # every part may wear its own palette
            allowed |= {c.upper() for c in (*section_palette(s, settings), *section_colors(s, settings))}
    if settings and settings.get("follow", True) and settings.get("calm_colours", "contrast") == "contrast":
        allowed |= {c.upper() for c in follow.KEYS_CONTRAST + follow.CHORDS_CONTRAST}  # the colours of notes and chords
    used = {g for g in ROOM + ["BLINDERS"] if any(s["bright"][g] > 0.4 for s in samples)}
    minutes = data["track"]["duration"] / 60
    result = {
        "laser_conflicts": sum(n-1 for n in Counter(e["time"] for e in data["events"] if e["type"]=="lasers").values()),
        "groups_active_average": round(sum(map(len, active)) / len(active), 1),
        "brightness_average": round(sum(density) / len(density), 3),
        "brightness_variation": round((sum((d - sum(density) / len(density)) ** 2 for d in density) / len(density)) ** 0.5, 3),
        "composition_changes_per_minute": round(changes / minutes, 1),
        "longest_static_s": round(max(d for _, d in stretches), 1),
        "empty_seconds": round(sum(d for _, d in empty), 1),
        "drop_contrast": round(sum(r for _, r in impacts) / len(impacts), 2) if impacts else None,
        "repeated_phrases": f"{repeated}/{max(0, len(signatures) - 1)}",
        "groups_used": len(used),
        "colours": len(colors), "colours_outside_palette": len(colors - allowed),
        "flashes_per_minute": round(sum(e["type"] == "flash" for e in data["events"]) / minutes, 1),
        "major_effects": sum(e["type"] in ("flame_burst", "fire", "co2", "sparks", "confetti", "strobe", "screen_strobe") for e in data["events"]),
    }
    issues = [("static", t, d, f"{t:.0f}s: the composition does not change for {d:.0f} s") for t, d in stretches if d > 16]
    issues += [("empty", t, d, f"{t:.0f}s: fewer than four fixture groups lit for {d:.0f} s") for t, d in empty]
    issues += [("flat_drop", t, r, f"{t:.0f}s: the drop is only {r:.2f}x brighter than what precedes it") for t, r in impacts if r < 1.15]
    result["issues"] = [x[3] for x in issues]
    timeline = {"t": [s["t"] for s in samples], "density": [round(d, 3) for d in density],
                "groups": {g: [round(s["bright"][g], 2) for s in samples] for g in ROOM + ["BLINDERS"]}}
    return result, issues, timeline


def improve(events, music_map, settings):
    """One deterministic repair pass aimed at what evaluate() found. It adds only where something is missing."""
    events = copy.deepcopy(events)
    data = preset_mod.export(music_map, events, settings)
    if not data["events"]:
        return events, []
    _, issues, _ = evaluate(data, music_map, settings)
    beat = 60000 / music_map["tempo"]["bpm"]
    done = []

    def section_at(ms):
        return next((s for s in music_map["sections"] if s["start"] <= ms < s["end"]), music_map["sections"][-1])

    def add(t, kind, **extra):
        events.append({"t": int(t), "type": kind, "section": section_at(t)["id"], **extra})

    for kind, t, amount, text in issues:
        ms = t * 1000
        section = section_at(ms)
        beat = timing.period(music_map, ms)
        pal = section_palette(section, settings)
        if section["type"] in ("outro", "pre-drop") or ms > music_map["track"]["duration_ms"] - 3000:
            continue
        if (settings or {}).get("follow", True) and follow.role(section, music_map) == "lead":
            continue  # there, darkness and stillness between the notes are intended
        if kind == "static":
            for k in range(1, int(amount // 9) + 1):
                at = ms + k * amount * 1000 / (int(amount // 9) + 1)
                add(at, "movement", pattern=["eight", "circle", "sweep", "alternate"][k % 4], speed=0.8, range=1.2)
                add(at, "pattern", groups=["PIXEL_TUBES"], pattern=["center_out", "alternate", "outside_in"][k % 3],
                    dur=int(min(8000, amount * 1000 - (at - ms))), step=int(beat), hold=int(beat), intensity=0.6, color=pal[2])
            done.append(text + " - added a movement change and a tube run")
        elif kind == "empty":
            add(ms, "fade", groups=["HEATING_ELEMENTS", "MAIN_CEILING_LEDS", "WALL_LEDS"], intensity=0.35, color=pal[1], dur=1500)
            add(ms, "pattern", groups=["PIXEL_TUBES", "DANCE_FLOOR"], pattern="wave", dur=int(min(30000, amount * 1000)), step=int(min(8000, beat * 2)),
                hold=int(min(8000, beat * 2)), intensity=0.45, color=pal[2])
            done.append(text + " - raised the atmosphere and added a slow wave")
        elif kind == "flat_drop" and section["type"] in ("chorus","drop") and amount < 1.08:
            if any(e["type"]=="screen_strobe" and e["t"]<=ms<e["t"]+e["dur"] for e in events):
                continue
            # A travelling accent leaves the main rig and the preceding music intact.
            length = min(section["end"]-ms, beat*2)
            if length >= 300 and not any(e["type"]=="pattern" and e["t"]==ms and e.get("pattern")=="outside_in" for e in events):
                add(ms,"pattern",groups=["PIXEL_TUBES","WALL_LEDS"],pattern="outside_in",
                    color=pal[2], intensity=min(1.,settings["intensity"]), dur=int(length),
                    step=max(70,int(length/6)), hold=max(120,int(length/4)))
                done.append(text + " - added a travelling accent")
    events.sort(key=lambda e: e["t"])
    return events, done
