"""COOKER_LIGHTING_PRESET v4: export, import (v1-v4), validation and the playback model the game follows."""
from . import stagefx
import bisect
import json
import math
import re

from .design import (EFFECTS, FANS, FIRES, FLAMES, GROUPS, LASER_MODES, MOVES, PATTERNS, palette, safe_flash, tune)

FORMAT, VERSION = "COOKER_LIGHTING_PRESET", 4
FIRE_SECONDS = {"jets": 2, "columns": 4, "rings": 8, "finale": 7}  # how long each stage fire lasts in the game
SCREEN_GAP = 8  # the game refuses full-screen strobes that start closer together than this
MS_KEYS = {"dur": "duration", "step": "step", "hold": "hold"}
PRIVATE = {"_echo", "t", "type", "section", "id", "manual", "off", "suggested", "locked", "times", *MS_KEYS}


def to_wire(event):
    out = {"time": event["t"] / 1000, "type": event["type"]}
    for key, value in event.items():
        if key not in PRIVATE:
            out[key] = value
    for key, name in MS_KEYS.items():
        if key in event:
            out[name] = event[key] / 1000
    if "times" in event:
        out["times"] = [t / 1000 for t in event["times"]]
    return out


def export(music_map, events, settings):
    tune(music_map, settings)
    live = sorted((e for e in events if not e.get("off")), key=lambda e: e["t"])
    data = {"format": FORMAT, "version": VERSION,
            "track": {"name": music_map["track"]["name"][:48], "duration": min(900, music_map["track"]["duration_ms"] / 1000), "bpm": music_map["tempo"]["bpm"]},
            "settings": {"defaultColor": palette(settings)[0]},
            "sections": [{"start": s["start"] / 1000, "label": s["name"][:16], "type": s["type"]} for s in music_map["sections"][:60]],
            "events": [to_wire(e) for e in live]}
    if any(e.get("stage") for e in live):
        beats = stagefx.grid(music_map, settings)
        if beats:
            data["track"]["beatSeconds"] = beats
            if len(dumps(data)) > 200000:
                del data["track"]["beatSeconds"]
    return data


def dumps(preset):
    return json.dumps(preset, separators=(",", ":"))


def import_preset(text):
    """Turn an existing preset (any version) back into editable events."""
    data = json.loads(text)
    if data.get("format") != FORMAT or data.get("version") not in (1, 2, 3, 4):
        raise ValueError("This is not a Cooker lighting preset (versions 1 to 4).")
    events = []
    for raw in data["events"]:
        e = {"t": int(round(raw["time"] * 1000)), "type": raw["type"], "manual": True}
        for key, value in raw.items():
            if key in ("time", "type"):
                continue
            short = next((k for k, v in MS_KEYS.items() if v == key), None)
            if short:
                e[short] = int(round(value * 1000))
            elif key == "times":
                e["times"] = [int(round(t * 1000)) for t in value]
            else:
                e[key] = value
        events.append(e)
    return data, events


def validate(preset, settings=None):
    """Returns (errors, warnings). Errors block export."""
    errors, warnings = [], []

    def bad(i, message):
        if len(errors) < 20:
            errors.append(f"Event {i + 1} at {preset['events'][i]['time']:.3f}s: {message}")

    def num(value, lo, hi):
        return isinstance(value, (int, float)) and not isinstance(value, bool) and lo <= value <= hi

    text = dumps(preset)
    track, events = preset["track"], preset["events"]
    if "beatSeconds" in track:
        beats = track["beatSeconds"]
        if (not isinstance(beats,list) or not 2 <= len(beats) <= 4000
                or any(not num(t,0,track["duration"]) for t in beats)
                or any(b-a < .15 for a,b in zip(beats, beats[1:]))):
            errors.append("Invalid beatSeconds grid.")
    if len(text) > 200000:
        errors.append("The preset is over 200,000 characters. Lower the lighting density.")
    if not num(track["duration"], 1, 900):
        errors.append("The game plays tracks of 1 second to 15 minutes.")
    if not num(track["bpm"], 40, 220):
        errors.append("Tempo must be between 40 and 220.")
    if not events or len(events) > 2000:
        errors.append(f"A preset needs 1 to 2000 events (this has {len(events)}).")
    limits = {"flash": 0.5, "strobe": 3, "sparks": 6, "pattern": 240, "screen_strobe": 3}
    values = {"fan_speed": FANS, "flame_burst": FLAMES, "lasers": LASER_MODES, "fire": FIRES}
    grouped = {"set_color", "set_intensity", "fade", "effect", "pulse", "flash", "strobe", "pattern", "hits", "group_enable", "group_disable"}
    known = grouped | {"movement", "fan_speed", "smoke", "flame_burst", "lasers", "mirrorball", "confetti", "sparks", "co2", "reset", "fire", "fog", "screen_strobe"}
    hits, flashes, strobes, flames, screens = 0, [], [], [], []
    for i, e in enumerate(events):
        kind = e["type"]
        if "stage" in e:
            if e["stage"] not in stagefx.choices(e):
                bad(i,"stage does not match fixture")
            if e.get("direction",1) not in (-1,1) or not num(e.get("cycle",8),2,64) or not num(e.get("spread",1),.5,1.4) or not num(e.get("lift",1),.5,1.4) or not num(e.get("blendBeats",1),.15,4):
                bad(i,"invalid stage motion")
            banks = e.get("banks",{})
            if not isinstance(banks,dict) or any(kind!="lasers" or k not in ("front","rear","side","corners")
                    or v not in (("base","cage") if k=="corners" else ("base", *stagefx.LASERS)) for k,v in banks.items()):
                bad(i,"invalid laser banks")
        if kind not in known:
            bad(i, f"unsupported command '{kind}'")
            continue
        if not num(e["time"], 0, track["duration"]):
            bad(i, "time is outside the track")
        if kind in grouped:
            groups = e.get("groups") or []
            if not groups:
                bad(i, "no fixture group selected")
            for g in groups:
                if g != "ALL" and g not in GROUPS:
                    bad(i, f"unknown fixture group {g}")
        if "color" in e and not re.fullmatch(r"#[0-9a-fA-F]{6}", str(e["color"])):
            bad(i, "colour must look like #FF6A00")
        if "intensity" in e and not num(e["intensity"], 0, 1):
            bad(i, "intensity must be 0 to 1")
        if kind in ("set_color",) and "color" not in e:
            bad(i, "needs a colour")
        if kind == "set_intensity" and "intensity" not in e:
            bad(i, "needs an intensity")
        if kind in ("fade", "pulse", "flash", "strobe", "pattern", "hits", "sparks", "screen_strobe") and not num(e.get("duration"), 0.05, limits.get(kind, 30)):
            bad(i, f"duration must be 0.05 to {limits.get(kind, 30)} s")
        if "speed" in e and not num(e["speed"], 0.25, 3):
            bad(i, "speed must be 0.25 to 3")
        if kind == "movement" and e.get("pattern") not in MOVES:
            bad(i, "unknown movement")
        if kind == "effect" and e.get("effect") not in EFFECTS:
            bad(i, "unknown effect")
        if kind == "pattern":
            if e.get("pattern") not in PATTERNS:
                bad(i, "unknown pattern")
            if not num(e.get("hold"), 0.05, 8):
                bad(i, "hold must be 0.05 to 8 s")
            if "times" not in e and not num(e.get("step"), 0.05, 8):
                bad(i, "step must be 0.05 to 8 s")
        if kind in values and e.get("value") not in values[kind]:
            bad(i, f"unknown value for {kind}")
        if kind == "smoke" and not num(e.get("value"), 0, 4):
            bad(i, "smoke is 0 to 4")
        if kind == "mirrorball" and not num(e.get("value"), 0, 1):
            bad(i, "mirror ball is 0 to 1")
        if kind == "fog" and not num(e.get("value"), 0, 1):
            bad(i, "floor fog is 0 to 1")
        if kind == "lasers" and "colors" in e:
            colors = e["colors"]
            if colors != "rainbow" and not (isinstance(colors, list) and 2 <= len(colors) <= 8 and all(re.fullmatch(r"#[0-9a-fA-F]{6}", str(c)) for c in colors)):
                bad(i, 'laser colours must be "rainbow" or 2 to 8 colours like #FF6A00')
        if kind == "screen_strobe":
            screens.append(e["time"])
            if "rate" in e and not num(e["rate"], 1, 3):
                bad(i, "a screen strobe flashes 1 to 3 times a second")
        if "times" in e:
            times = e["times"]
            hits += len(times)
            if not times or len(times) > 300 or any(not num(t, 0, track["duration"]) for t in times) or any(b < a for a, b in zip(times, times[1:])):
                bad(i, "trigger times must rise, 1 to 300 of them")
        elif kind == "hits":
            bad(i, "needs trigger times")
        if kind == "flash":
            flashes.append(e["time"])
        if kind == "strobe":
            strobes.append((e["time"], e["time"] + e.get("duration", 0), tuple(e.get("groups") or [])))
        if kind == "flame_burst":
            flames.append(e["time"])
    flashes.sort()
    if any(flashes[i] - flashes[i - 3] < 1 for i in range(3, len(flashes))):
        errors.append("More than 3 flashes within one second.")
    screens.sort()
    if any(b - a < SCREEN_GAP for a, b in zip(screens, screens[1:])):
        errors.append(f"Full-screen strobes must start at least {SCREEN_GAP} s apart.")
    if hits > 6000:
        errors.append("Too many rhythm triggers (limit 6000).")
    strobes.sort()
    if any(later[0] < first[1] - 0.01 and set(later[2]) & set(first[2]) for i, first in enumerate(strobes) for later in strobes[i + 1:i + 4]):
        warnings.append("Some strobes on the same lights overlap.")
    flames.sort()
    if any(b - a < 2.2 for a, b in zip(flames, flames[1:])):
        warnings.append("Flame bursts closer than 2.2 s will be skipped by the recharge time.")
    if settings:
        used = {"flame_burst": "flames", "co2": "co2", "sparks": "sparks", "confetti": "confetti", "strobe": "strobes", "mirrorball": "mirror",
                "fire": "flames", "fog": "fog", "screen_strobe": "screen_strobe"}
        for kind, key in used.items():
            if not settings["fx"].get(key) and any(e["type"] == kind for e in events):
                warnings.append(f"{key.replace('_', ' ').capitalize()} is switched off, but your own events still use it.")
    return errors, warnings


# ---------- playback model (mirrors the game's rules; used by the preview) ----------
def _mix(a, b, k):
    return "#%02x%02x%02x" % tuple(round(int(a[i:i + 2], 16) + (int(b[i:i + 2], 16) - int(a[i:i + 2], 16)) * k) for i in (1, 3, 5))


def _blank(default):
    dark = ("STROBES", "BLINDERS", "DANCE_FLOOR")
    groups = {g: {"on": g not in dark, "bright": 0.0 if g in dark else 0.3, "color": default, "effect": "none", "speed": 1.0} for g in GROUPS}
    return {"groups": groups, "move": {"pattern": "none", "speed": 1, "range": 1}, "fan": "NORMAL", "smoke": 1, "laser": "off", "laser_colors": None, "ball": 0, "fog": 0.0,
            "fire": ("", -1.0),
            "at": {"flame_burst": -99.0, "co2": -99.0, "confetti": -99.0}, "sparks_until": -1.0}


def _ids(e):
    g = e.get("groups") or []
    return [x for x in GROUPS if x not in ("STROBES", "BLINDERS")] if "ALL" in g else g


TRANSIENT = ("pattern", "hits", "pulse", "flash", "strobe", "screen_strobe")


def _apply(state, e, t):
    """A lasting change (everything except the passing flashes and patterns)."""
    kind, rel = e["type"], t - e["time"]
    if kind == "movement":
        state["move"] = e
    elif kind == "fan_speed":
        state["fan"] = e["value"]
    elif kind == "smoke":
        state["smoke"] = e["value"]
    elif kind == "lasers":
        state["laser_cue"] = e
        state["laser"], state["laser_colors"] = e["value"], e.get("colors")
    elif kind == "fog":
        state["fog"] = e["value"]
    elif kind == "fire":
        state["fire_color"] = e.get("color")
        state["fire"] = (e["value"], e["time"] + FIRE_SECONDS.get(e["value"], 2))
    elif kind == "mirrorball":
        state["ball"], state["ball_color"] = e["value"], e.get("color")
    elif kind in ("flame_burst", "co2", "confetti"):
        if kind == "flame_burst":
            state["flame_mode"], state["flame_color"] = e["value"], e.get("color")
        if kind == "confetti":
            state["confetti_color"] = e.get("color")
        state["at"][kind] = e["time"]
    elif kind == "sparks":
        state["sparks_until"] = e["time"] + e["duration"]
    else:
        for g in _ids(e):
            x = state["groups"][g]
            if kind == "set_color":
                x["color"] = e["color"]
            elif kind == "set_intensity":
                x["bright"], x["on"] = e["intensity"], e["intensity"] > 0
            elif kind == "effect":
                x["effect"], x["speed"] = e["effect"], e.get("speed", 1)
            elif kind == "group_disable":
                x["on"] = False
            elif kind == "group_enable":
                x["on"], x["bright"] = True, x["bright"] or 0.6
            elif kind == "fade":
                p = min(1, max(0, rel / e["duration"]))
                if "intensity" in e:
                    x["bright"] += (e["intensity"] - x["bright"]) * p
                    x["on"] = x["bright"] > 0.005
                if "color" in e:
                    x["color"] = _mix(x["color"], e["color"], p)


def _finish(state, transients, t):
    """Lay the passing events over the lasting state and describe the room."""
    patterns, temporary, screen = [], [], None
    for e in transients:
        kind, rel = e["type"], t - e["time"]
        if kind == "pattern":
            if rel < e["duration"]:
                if "times" in e:
                    k = bisect.bisect_right(e["times"], rel) - 1
                    if k < 0:
                        continue
                    age = rel - e["times"][k]
                else:
                    k = int(rel // e["step"])
                    age = rel - k * e["step"]
                if age < e["hold"]:
                    patterns.append((e, k, 1 if e.get("stage") else 1 - age / e["hold"], age / e["hold"], set(_ids(e))))
        elif kind == "hits":
            k = bisect.bisect_right(e["times"], rel) - 1
            if k >= 0 and rel - e["times"][k] < e["duration"]:
                temporary.append((e, 1 - (rel - e["times"][k]) / e["duration"]))
        elif kind == "screen_strobe":
            if rel < e["duration"]:
                screen = {"on": (rel * e.get("rate", 3)) % 1 < 0.4, "color": e.get("color", "#ffffff")}
        elif rel < e["duration"]:
            temporary.append((e, 1 - rel / e["duration"]))
    groups = state["groups"]
    for e, left in temporary:
        for g in _ids(e):
            x = groups[g]
            if e["type"] in ("pulse", "hits"):
                peak = e.get("intensity", 1)
                if not x["on"]:
                    x["bright"] = 0
                x["bright"] += (max(peak, x["bright"]) - x["bright"]) * left
                x["on"] = x["bright"] > 0.005
            elif e["type"] == "flash":
                x.update(bright=e.get("intensity", 1), on=True, effect="none")
            else:
                x.update(bright=e.get("intensity", 0.6), on=True, effect="strobe", speed=e.get("rate", 2) / 2.5)
            if "color" in e:
                x["color"] = safe_flash(e["color"]) if e["type"] == "strobe" else e["color"]
    if screen:  # the whole room and the screen switch between full and dark together
        for x in groups.values():
            x.update(bright=1.0 if screen["on"] else 0.0, on=screen["on"], color=screen["color"], effect="none")
        patterns = []
    fire_kind, fire_until = state["fire"]
    return {"laser_cue":state.get("laser_cue",{}), "flame_mode":state.get("flame_mode"), "groups": groups, "patterns": patterns, "move": state["move"], "fan": state["fan"], "smoke": state["smoke"], "laser": state["laser"],
            "laser_colors": state["laser_colors"], "fog": state["fog"], "screen": screen, "fire": fire_kind if t < fire_until else "",
            "ball": state["ball"], "flame": t - state["at"]["flame_burst"], "co2": t - state["at"]["co2"], "confetti": t - state["at"]["confetti"], "confetti_color": state.get("confetti_color"),
            "flame_color": state.get("flame_color"), "fire_color": state.get("fire_color"), "ball_color": state.get("ball_color"),
            "sparks": state["sparks_until"] - t}


def _ends(e):
    if e["type"] == "hits":
        return e["time"] + e["times"][-1] + e["duration"]
    return e["time"] + e["duration"]


class Playback:
    """The same answer as look_at, but quick when asked for one moment after another.

    Finished changes are folded once; only unfinished fades (and what came after them) are folded again."""

    def __init__(self, events, default):
        self.events, self.default = events, default
        self._reset()

    def _reset(self):
        self.base, self.next, self.waiting, self.active, self.t = _blank(self.default), 0, [], [], -1.0

    def at(self, t):
        if t < self.t:
            self._reset()
        self.t = t
        events = self.events
        while self.next < len(events) and events[self.next]["time"] <= t:
            e = events[self.next]
            (self.active if e["type"] in TRANSIENT else self.waiting).append(e)
            self.next += 1
        done = 0
        for e in self.waiting:
            if e["type"] == "fade" and t < e["time"] + e["duration"]:
                break
            _apply(self.base, e, t)
            done += 1
        del self.waiting[:done]
        self.active = [e for e in self.active if _ends(e) > t]
        state = {**self.base, "groups": {g: dict(x) for g, x in self.base["groups"].items()}, "at": dict(self.base["at"])}
        for e in self.waiting:
            _apply(state, e, t)
        return _finish(state, self.active, t)


def look_at(events, default, t):
    """State of the room at t seconds, given wire events sorted by time."""
    return Playback(events, default).at(t)


def weight(pattern, unit):
    """How strongly an active pattern lights one light (a dict from rig.units). The same rule as the game:
    lights move in mirrored columns counted from the middle of the room, so both sides always match."""
    e, k, _, age, _ = pattern
    fixtures = e.get("fixtures")
    if fixtures and unit["lr"] + 1 not in fixtures and unit["mirror"] + 1 not in fixtures:
        return 0.0
    columns = unit["cols"]
    slots = min(columns, 6)
    slot = unit["col"] * slots // columns  # 0 = middle
    m = k % slots
    if e.get("stage"):
        return stagefx.weight(e, unit, age)
    name = e["pattern"]
    if name == "pulse":
        return 1.0
    if name == "wave":
        c = math.cos(2 * math.pi * (unit["col"] / columns - (k + age) / slots))
        return c * c if c > 0 else 0.0
    if name in ("left_right", "right_left"):  # one whole half, then the other
        right = (k % 2 == 1) == (name == "left_right")
        return 1.0 if abs(unit["x"]) < 1.5 or (unit["x"] > 0) == right else 0.0
    rows = min(unit["rows"], 6)
    test = {"alternate": lambda: slot % 2 == k % 2, "center_out": lambda: slot == m, "outside_in": lambda: slot == slots - 1 - m,
            "rotate": lambda: unit["row"] * rows // unit["rows"] == k % rows,
            "chase": lambda: slot % 2 == k % 2 if slots <= 2 else (slot - k) % slots < 2, "sequential": lambda: slot <= m,
            "random": lambda: ((unit["col"] * 31 + unit["row"]) * 131 + k * 17) % 97 < 34}[name]
    return 1.0 if test() else 0.0
