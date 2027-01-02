"""Lighting design: Musical Map -> events. It never looks at audio and never runs a model.
Times are integer milliseconds. Output is deterministic for a given map and settings."""
import copy
import json

from . import chorus, follow, moments, timing

GROUPS = ["FLOOR_LEDS", "DANCE_FLOOR", "DJ_BOOTH_LEDS", "HEATING_ELEMENTS", "MAIN_CEILING_LEDS", "FAN_LIGHTING", "PIXEL_TUBES", "MOVING_HEADS",
          "SPOTLIGHTS", "LASERS", "BLINDERS", "STROBES", "WALL_LEDS", "TERRACE_LEDS", "DECORATIVE_LEDS", "ENTRANCE_LEDS", "COOLING_ZONE_LEDS", "AMBIENT"]
LABELS = {"FLOOR_LEDS": "Floor strips", "DANCE_FLOOR": "LED floor tiles", "DJ_BOOTH_LEDS": "DJ booth", "HEATING_ELEMENTS": "Heating coils",
          "MAIN_CEILING_LEDS": "Ceiling LEDs", "FAN_LIGHTING": "Ventilation fan", "PIXEL_TUBES": "Pixel tubes", "MOVING_HEADS": "Moving heads",
          "SPOTLIGHTS": "Spotlights", "LASERS": "Lasers", "BLINDERS": "Blinders", "STROBES": "Strobes", "WALL_LEDS": "Wall LEDs",
          "TERRACE_LEDS": "Terrace", "DECORATIVE_LEDS": "Architectural", "ENTRANCE_LEDS": "Entrance", "COOLING_ZONE_LEDS": "Cooling zone", "AMBIENT": "Ambient"}
FIXTURES = {"DANCE_FLOOR": 139, "PIXEL_TUBES": 42, "MOVING_HEADS": 12, "SPOTLIGHTS": 10, "BLINDERS": 8, "STROBES": 8, "LASERS": 10}
PATTERNS = ["sequential", "alternate", "wave", "chase", "center_out", "outside_in", "left_right", "right_left", "random", "rotate", "pulse"]
MOVES = ["none", "sweep", "circle", "eight", "alternate", "random", "crowd"]
EFFECTS = ["none", "pulse", "breathe", "wave", "chase", "alternate", "sequence", "flash", "strobe"]
FANS = ["OFF", "SLOW", "NORMAL", "HIGH", "OVERDRIVE"]
FLAMES = ["SINGLE BURST", "ALTERNATING FLAMES", "LEFT TO RIGHT", "RIGHT TO LEFT", "DOUBLE BURST", "FULL STAGE IGNITION", "INWARD SWEEP", "STAGE ECHO"]
LASER_MODES = ["off", "fan", "cross", "sweep", "tunnel", "wave", "circle", "bloom", "liquid"]
LASER_COLOURS = {"auto": "Solo / duo, rainbow finale", "rainbow": "Always rainbow", "palette": "Several palette colours", "single": "One colour"}
# paper of the confetti cannons; a "#RRGGBB" of your own is allowed, too
CONFETTI_COLOURS = {"multi": "Many colours", "song": "The song's main colour"}
FIRES = ["jets", "columns", "rings", "finale"]
# effects that may wear a colour of your own instead of their usual one: setting -> (what the app calls it, its events)
TINT_COLOURS = {"usual": "Usual colour", "song": "The song's main colour"}
TINTS = {"fire_colour": ("Fire colour", ("flame_burst", "fire")), "strobe_colour": ("Strobe colour", ("strobe", "screen_strobe")),
         "ball_colour": ("Mirror ball colour", ("mirrorball",))}
TINTED = ("confetti", *(kind for _, kinds in TINTS.values() for kind in kinds))
# the beams of one part of the song; "" follows the Laser colours setting
SECTION_LASERS = {"": "Auto", "single": "One colour", "palette": "Palette colours", "rainbow": "Rainbow"}


def safe_flash(color):
    """A flashing light is never red: that is the colour most likely to trigger seizures. The game does the same."""
    r, g, b = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    return "#FFF4E8" if r > 1.6 * max(g, b) else color
# colour slots: dominant, secondary, accent, highlight, deep, white
PALETTES = {
    "Cooker Room": ["#FF6A00", "#C2410C", "#FFA000", "#FFC94D", "#8B0A0A", "#FFE8CC"],
    "Dark Techno": ["#C40000", "#D2460A", "#FF9500", "#FFB347", "#5E0000", "#FFE8CC"],
    "Industrial": ["#FFA000", "#C9A227", "#FF7A00", "#E0C040", "#7A0C0C", "#F2F2EE"],
    "Underground": ["#A80000", "#8A0F28", "#C2410C", "#FF8A3C", "#4A0505", "#FFE6CF"],
    "Monochrome": ["#FFF4E6", "#B8B0A8", "#FF1E14", "#FFFFFF", "#3A3A3A", "#FFFFFF"],
    "Cold Contrast": ["#00C8FF", "#0A45D6", "#9FE8FF", "#FFFFFF", "#071A66", "#FFFFFF"],
    "Melodic": ["#FF9A1F", "#7A5CA8", "#FFE8CC", "#FFC966", "#3A1838", "#4A78C0"],
    "Minimal": ["#FF6A00", "#8B0A0A", "#FFE8CC", "#FFA000", "#3A0500", "#FFE8CC"],
    "Neon Night": ["#FF1E8C", "#7A1EFF", "#00E5FF", "#FF8AD0", "#2A0058", "#F4E8FF"],
    "Electric Blue": ["#0060FF", "#00D4FF", "#7A4CFF", "#9FE8FF", "#05105A", "#FFFFFF"],
    "Sunset": ["#FF2D6E", "#FF7A00", "#FFD000", "#FFB3A0", "#5A0A3A", "#FFF0E0"],
    "Acid": ["#5CFF00", "#00FFA8", "#E6FF00", "#C8FF80", "#0A3A10", "#F4FFE8"],
}
ROLES = {"intro": (4, 1, 2), "build": (1, 0, 3), "pre-drop": (4, 1, 5), "drop": (0, 2, 5), "main": (1, 0, 2), "verse": (4, 1, 2), "pre-chorus": (1, 0, 2), "chorus": (0, 2, 5),
         "breakdown": (4, 1, 5), "bridge": (1, 4, 2), "interlude": (4, 1, 2), "transition": (1, 4, 2), "outro": (4, 1, 2)}
# phrase: bars per composition. rhythm: beats between floor steps. tubes: tube steps per beat. layers: how much is stacked
DENSITY = {"minimal": dict(phrase=8, rhythm=2, tubes=0.5, booth=2, layers=1, fills=False, glow=0.62, split=False),
           "balanced": dict(phrase=4, rhythm=1, tubes=1, booth=1, layers=2, fills=True, glow=1.0, split=False),
           "dynamic": dict(phrase=4, rhythm=1, tubes=2, booth=1, layers=3, fills=True, glow=1.07, split=True),
           "intense": dict(phrase=2, rhythm=1, tubes=2, booth=1, layers=4, fills=True, glow=1.15, split=False)}
# which fixtures answer to which part of the music (editable in the app)
MAPPING = {"kick": "DANCE_FLOOR", "bass": "DJ_BOOTH_LEDS", "snare": "SPOTLIGHTS", "hats": "PIXEL_TUBES", "vocals": "SPOTLIGHTS",
           "energy": "MAIN_CEILING_LEDS", "melody": "FAN_LIGHTING", "piano": "SPOTLIGHTS", "pads": "MAIN_CEILING_LEDS",
           "lead": "MOVING_HEADS", "synth": "PIXEL_TUBES", "guitar": "TERRACE_LEDS", "strings": "WALL_LEDS"}
AUTO = "Auto"  # palette: chosen for each song
DEFAULTS = {"studio_fx": True, "mode": "professional", "palette": AUTO, "song_palette": "Cooker Room", "chorus_look": "auto", "density": "balanced", "intensity": 1.0, "movement": 1.0, "fade": 1.0,
            "variation": 0.6, "variation_seed": 0, "max_major": 2, "blackout": True, "flashes": True, "auto_mirror": True, "laser_colours": "auto", "confetti_colour": "multi", "fire_colour": "usual", "strobe_colour": "usual", "ball_colour": "usual", "moments": {}, "moment_colours": {}, "quality_pass": True,
            "follow": True, "rush": True, "calm_colours": "palette", "high_confidence": 0.6, "low_confidence": 0.4, "layers_off": [], "energy": "auto",
            "fx": {"smoke": True, "co2": True, "flames": True, "sparks": True, "confetti": True, "strobes": True, "screen_strobe": True, "fog": True,
                   "mirror": True, "blinders": True, "lasers": True},
            "strobe": {"rate": 2.0, "duration": 1.0, "intensity": 0.6, "group": "STROBES"}, "mapping": MAPPING, "group_colors": {}, "custom_palettes": {}, "journey": False, "part_palettes": {}}


def palette_name(settings):
    """The song's main palette by name, with "Auto" resolved to the one picked for this song."""
    return settings.get("song_palette", "Cooker Room") if settings["palette"] == AUTO else settings["palette"]


def palette(settings):
    name = palette_name(settings)
    return settings["custom_palettes"].get(name) or PALETTES.get(name) or PALETTES["Cooker Room"]


def tune(m, settings):
    """Remember which colours this song gets. Call before reading palettes for a map."""
    settings["song_palette"] = chorus.song_palette(m, settings)


# the kinds of part a song is made of, for giving each its own palette
PARTS = {"verse": "Verses", "build": "Build-ups and pre-choruses", "chorus": "Choruses and drops", "breakdown": "Breakdowns and bridges", "quiet": "Intro and outro"}
PART_OF = {"verse": "verse", "main": "verse", "build": "build", "pre-drop": "build", "pre-chorus": "build", "transition": "build", "chorus": "chorus", "drop": "chorus",
           "breakdown": "breakdown", "bridge": "breakdown", "intro": "quiet", "outro": "quiet", "interlude": "quiet"}
# automatic choice: the song's palette is for the choruses, the other parts take contrasting ones from this list
CONTRASTS = ["Neon Night", "Electric Blue", "Sunset", "Cooker Room", "Cold Contrast"]
SONG = "song"  # "use the song's palette"


def named_palette(name, settings):
    return settings["custom_palettes"].get(name) or PALETTES.get(name)


def part_palette_name(part, settings):
    """Which palette a kind of part wears when nothing was chosen for the section itself."""
    base = palette_name(settings)
    chosen = (settings.get("part_palettes") or {}).get(part)
    if chosen == SONG:
        return base
    if chosen and named_palette(chosen, settings):
        return chosen
    if not settings.get("journey", True) or part == "chorus":
        return base
    others = [n for n in CONTRASTS if n != base]
    return others[{"verse": 0, "breakdown": 1, "quiet": 1, "build": 2}[part]]


def section_palette(section, settings):
    own = section.get("palette")
    return (own and named_palette(own, settings)) or named_palette(part_palette_name(PART_OF.get(section["type"], "verse"), settings), settings) or palette(settings)


def section_colors(section, settings):
    pal = section_palette(section, settings)
    return section.get("colors") or [pal[i] for i in ROLES.get(section["type"], ROLES["main"])]


def merged_settings(saved):
    """Settings from an older project, completed with today's defaults."""
    out = copy.deepcopy(DEFAULTS)
    for key, value in (saved or {}).items():
        out[key] = {**out[key], **value} if isinstance(out.get(key), dict) and isinstance(value, dict) else value
    return out


ENERGY = {"auto": "Match the track", "relaxed": "Relaxed", "club": "Club", "peak": "Peak"}
# half the room each, so that the beat can swing from one to the other
HALF_A = ["HEATING_ELEMENTS", "MAIN_CEILING_LEDS", "WALL_LEDS", "FAN_LIGHTING", "ENTRANCE_LEDS"]
HALF_B = ["TERRACE_LEDS", "FLOOR_LEDS", "DJ_BOOTH_LEDS", "DECORATIVE_LEDS", "AMBIENT", "COOLING_ZONE_LEDS"]


def track_power(m):
    """0 to 1: how hard the track hits, from its loudness, drum density and tempo."""
    seconds = m["track"]["duration_ms"] / 1000
    loud = m["track"].get("loudness_db", -14.0)
    part = lambda x: min(1.0, max(0.0, x))
    return round(0.4 * part((loud + 20) / 11) + 0.3 * part((len(m["drums"]) / max(1, seconds) - 2) / 3) + 0.3 * part((m["tempo"]["bpm"] - 95) / 55), 2)


def show_style(m, settings):
    """The energy of show to make: the operator's choice, or judged from the track."""
    choice = settings.get("energy", "auto")
    if choice != "auto":
        return choice
    power = track_power(m)
    return "peak" if power >= 0.7 else "club" if power >= 0.2 else "relaxed"


def _every(items, n):
    return items[::max(1, int(n))]


def _turn(names, index):
    return names[index % len(names)]


# base levels per section type: wash, coils, ceiling, fan, booth, movers, spots, tubes, floor strips, lasers
LOOK = {"intro": (.14, .38, .06, .16, .22, .34, .2, .1, .08, 0), "build": (.2, .45, .25, .4, .45, .45, .25, .2, .3, 0),
        "pre-drop": (.05, .12, 0, .15, .2, 0, 0, 0, 0, 0), "drop": (.35, .85, .65, .85, .85, .95, .55, .45, .6, .85),
        "chorus": (.38, .8, .6, .8, .8, .85, .6, .4, .55, .7), "main": (.15, .45, .27, .45, .45, .55, .22, .2, .28, .35),
        "verse": (.11, .3, .15, .32, .36, .42, .34, .13, .18, .2), "breakdown": (.22, .35, .2, .3, .3, .45, .45, .15, .15, .4),
        "pre-chorus": (.18, .42, .24, .42, .42, .55, .34, .2, .28, .4),
        "bridge": (.25, .4, .3, .35, .35, .5, .45, .22, .2, .45), "interlude": (.2, .4, .2, .3, .3, .4, .35, .15, .15, 0),
        "transition": (.22, .45, .25, .4, .4, .5, .3, .2, .25, 0), "outro": (.25, .45, .25, .35, .4, .4, .2, .15, .25, 0)}
WASH = ["AMBIENT", "WALL_LEDS", "TERRACE_LEDS", "DECORATIVE_LEDS", "ENTRANCE_LEDS", "COOLING_ZONE_LEDS"]


class _Show:
    def __init__(self, m, settings):
        self.m, self.o = m, settings
        self.events, self.majors = [], []
        self.duration = m["track"]["duration_ms"]
        self.beat = 60000 / m["tempo"]["bpm"]
        self.pal = palette(settings)
        self.mapping = {**MAPPING, **settings.get("mapping", {})}
        if self.mapping["vocals"] in ("DANCE_FLOOR", "FLOOR_LEDS", "ALL"):
            self.mapping["vocals"] = "SPOTLIGHTS"
        self.overrides = settings.get("group_colors", {})

    def level(self, x):
        return round(min(1.0, max(0.0, x * self.o["intensity"])), 3)

    def speed(self, x):
        return round(min(3.0, max(0.25, x * self.o["movement"])), 2)

    def add(self, t, kind, sid, **extra):
        t = int(round(t))
        if 0 <= t < self.duration - 20:
            self.events.append({"t": t, "type": kind, "section": sid, **extra})

    def fade(self, t, sid, groups, value=None, color=None, dur=500):
        by_color = {}
        for g in groups:
            by_color.setdefault(self.overrides.get(g, color) if color else None, []).append(g)
        for c, gs in by_color.items():
            extra = {"groups": gs, "dur": int(min(30000, max(50, dur)))}
            if value is not None:
                extra["intensity"] = self.level(value)
            if c:
                extra["color"] = c
            self.add(t, "fade", sid, **extra)

    def pattern(self, sid, start, end, group, name, triggers, hold, intensity, color):
        if end - start < 300:
            return
        e = {"groups": [group], "pattern": name, "dur": int(min(240000, end - start)), "hold": int(min(8000, max(50, hold))),
             "intensity": self.level(intensity), "color": self.overrides.get(group, color)}
        if triggers is None:
            e["step"] = e["hold"]
        else:
            times = [max(0, int(t - start)) for t in triggers if start - 30 <= t < end - 20][:300]
            if not times:
                return
            e["times"] = times
        self.add(start, "pattern", sid, **e)

    def hits(self, sid, hits, groups, value, hold, color=None):
        for i in range(0, len(hits), 300):
            part = hits[i:i + 300]
            extra = {"groups": groups, "intensity": self.level(value), "dur": int(hold), "times": [h - part[0] for h in part]}
            if color:
                extra["color"] = color
            self.add(part[0], "hits", sid, **extra)


def _grid(beats, a, b, per_beat, fallback):
    """Times between a and b: `per_beat` steps in every beat."""
    out = []
    for i, t in enumerate(beats):
        nxt = beats[i + 1] if i + 1 < len(beats) else t + fallback
        if per_beat >= 1:
            out += [t + (nxt - t) * k / per_beat for k in range(int(per_beat))]
        elif i % int(round(1 / per_beat)) == 0:
            out.append(t)
    return [int(t) for t in out if a - 30 <= t < b - 40]


# the game accepts 2000 events, 200,000 characters and 6000 triggers; stay a little inside all three
BUDGET_EVENTS, BUDGET_CHARS, BUDGET_TRIGGERS = 1850, 182000, 5600
# what to give up first when a long track needs more than that
TRIMS = [lambda e: e["type"] == "pulse" and e["groups"] != ["BLINDERS"],
         lambda e: e["type"] == "effect",
         lambda e: e["type"] == "pattern" and e["groups"][0] in ("DECORATIVE_LEDS", "TERRACE_LEDS", "FAN_LIGHTING", "WALL_LEDS"),
         lambda e: e["type"] == "smoke" or (e["type"] == "pattern" and e["groups"][0] in ("SPOTLIGHTS", "MAIN_CEILING_LEDS"))]


def _measure(events):
    from .preset import to_wire  # preset imports this module, so import late
    text = sum(len(json.dumps(to_wire(e), separators=(",", ":"))) + 1 for e in events)
    return len(events), text, sum(len(e.get("times", [])) for e in events)


def fits(events):
    n, chars, triggers = _measure(events)
    return n <= BUDGET_EVENTS and chars <= BUDGET_CHARS and triggers <= BUDGET_TRIGGERS


def _halve_triggers(events):
    out = []
    for e in events:
        if e["type"] == "pattern" and len(e.get("times", [])) > 8 and "fixtures" not in e and not set(e["groups"]) & {"DANCE_FLOOR", "PIXEL_TUBES"}:
            e = {**e, "times": e["times"][::2], "hold": min(8000, int(e["hold"] * 1.7))}
        out.append(e)
    return out


def _pack(events):
    """Combine non-overlapping hits of one layer without changing accent times or colours."""
    streams, last, packed = {}, {}, []
    for e in events:
        if e["type"] != "hits" or e.get("manual") or e.get("locked") or e.get("suggested"):
            packed.append(e)
            continue
        key = (e.get("_echo",False), e["section"], tuple(e["groups"]), e.get("color"), e["dur"], e["intensity"])
        earlier = streams.get(key)
        if (earlier and all(last.get(g) is earlier for g in e["groups"])
                and len(e["times"])+len(earlier["times"]) <= 300
                and earlier["t"]+earlier["times"][-1]+earlier["dur"] <= e["t"]):
            earlier["times"].extend(e["t"]-earlier["t"]+x for x in e["times"])
        else:
            earlier = streams[key] = {**e, "times": list(e["times"])}
            packed.append(earlier)
        for g in e["groups"]:
            last[g] = earlier
    return packed


def generate(m, settings, only=None):
    """Events for the whole map, or only for the sections whose ids are in `only`. Deterministic.

    A long, busy track can need more than the game accepts: phrases are made longer first, then detail is dropped."""
    tune(m, settings)
    from .quality import limit_jumps  # quality imports this module, so import late
    for stretch in (1, 2):
        events = _pack(_compose(m, settings, only, stretch))
        if not fits(events) and stretch == 1:
            # First sacrifice extra echoes, before changing the length of every phrase.
            by_phrase = {}
            for e in events:
                if "_echo" in e:
                    by_phrase.setdefault(e["_echo"], []).append(e)
            n, size, hits = _measure(events)
            skip = set()
            for group in list(by_phrase.values())[::2] + list(by_phrase.values())[1::2]:
                if n <= BUDGET_EVENTS and size <= BUDGET_CHARS and hits <= BUDGET_TRIGGERS:
                    break
                count, chars, triggers = _measure(group)
                n, size, hits = n-count, size-chars, hits-triggers
                skip.update(map(id, group))
            events = [e for e in events if id(e) not in skip]
        for e in events:
            e.pop("_echo",None)
        if fits(events):
            return limit_jumps(events, m, settings)
    if _measure(events)[2] > BUDGET_TRIGGERS:
        events = _halve_triggers(events)
    for drop in TRIMS:
        if fits(events):
            break
        events = [e for e in events if not drop(e)]
    # still too big: thin a third of what is left each pass; it ends when it fits or nothing more can go
    for kinds in (("pattern",), ("flash", "smoke", "movement"), ("fade",), ("hits", "pattern", "fade", "lasers", "fan_speed", "pulse")):
        while not fits(events):
            candidates = [i for i, e in enumerate(events) if e["type"] in kinds and e.get("groups") != ["ALL"]]
            # Keep the first hit of a section and favour thinned backgrounds over downbeats.
            background = [i for i in candidates if not set(events[i].get("groups", [])) &
                          {"DANCE_FLOOR", "HEATING_ELEMENTS", "MAIN_CEILING_LEDS", "PIXEL_TUBES"}]
            unwanted = set((background if len(background)>2 else candidates)[1::3])
            if not unwanted:
                break
            events = [e for i, e in enumerate(events) if i not in unwanted]
    return limit_jumps(events, m, settings)


def _compose(m, settings, only, stretch):
    o = settings
    style = show_style(m, o)
    show = _Show(m, o)
    den = DENSITY[o["density"]]
    pal, mapping, beat = show.pal, show.mapping, show.beat
    fx, beats = o["fx"], m["beats_ms"]
    low, high = o["low_confidence"], o["high_confidence"]
    off = set(o.get("layers_off", []))
    layers = {n: l for n, l in (m.get("instruments") or {}).get("layers", {}).items() if n not in off}
    step_ms = (m.get("instruments") or {}).get("step_ms", 500)
    sections = m["sections"]
    big_ids = [s["id"] for s in sections if s["type"] in ("drop", "chorus")]
    vocals = [] if "vocals" in off else m["vocals"]
    drum_layer = {"kick": "kick", "snare": "snare", "clap": "snare", "closed_hat": "hats", "open_hat": "hats"}
    drums = [h for h in m["drums"] if h["confidence"] >= low and drum_layer.get(h["type"]) not in off]

    def drum_times(a, b, *kinds):
        return [h["t"] for h in drums if h["type"] in kinds and a - 30 <= h["t"] < b - 30]

    def heard(name, a, b):
        """(share of the stretch in which this layer is active, its mean intensity)."""
        layer = layers.get(name)
        if not layer:
            return 0.0, 0.0
        covered = sum(max(0, min(b, s["end"]) - max(a, s["start"])) for s in layer["segments"] if s["confidence"] >= low)
        i, j = a // step_ms, max(a // step_ms + 1, b // step_ms)
        part = layer["intensity"][i:j]
        return covered / max(1, b - a), (sum(part) / len(part) if part else 0.0)

    rising = follow.lifts(m) if o.get("rush", True) else []
    main_look, answer_look = chorus.choose(m, o, track_power(m))
    counts = {}
    for number, s in enumerate(sections):
        kind = s["type"]
        counts[kind] = counts.get(kind, 0) + 1
        nth = counts[kind] - 1
        if only is not None and s["id"] not in only:
            continue
        a, b, sid = s["start"], s["end"], s["id"]
        beat = show.beat = timing.period(m, a)
        pal = show.pal = section_palette(s, o)  # this part's own colours
        length = b - a
        if length < 200:
            continue
        dom, sec, acc = section_colors(s, o)
        choreo = kind in ("drop", "chorus") and (s["user"] or s["confidence"] >= low)
        turn_of_chorus = big_ids.index(s["id"]) if choreo else 0
        if choreo and not s.get("colors"):  # every chorus of a song turns the palette a little
            dom, sec, acc = (pal[i] for i in chorus.COLOURS[turn_of_chorus % len(chorus.COLOURS)])
        nuance = follow.role(s, m) if o.get("follow", True) else None
        sure = s["user"] or s["confidence"] >= low
        # in a peak show, any stretch as strong as a drop is lit like one, whatever it was called
        hot = style == "peak" and sure and (kind in ("drop", "chorus") or (kind in ("main", "verse") and s["energy"] >= 0.78))
        big = (kind in ("drop", "chorus") and sure) or hot
        calm = kind in ("intro", "breakdown", "interlude", "outro")
        percussive = kind == "breakdown" and sure and s.get("energy", 0) >= .78 and len(drum_times(a,b,"snare","clap","closed_hat","open_hat")) >= 5
        wash, coil, ceil, fan, booth, move, spot, tube, strip, laser = LOOK[kind]
        if hot:  # a dark base, so every hit has somewhere to jump from
            wash, coil, ceil, fan, booth, move, spot, tube, strip, laser = (.1, .26, .16, .3, .24, .9, .4, .25, .16, .95)
        elif style == "peak" and kind in ("breakdown", "bridge", "interlude"):
            wash, coil, ceil, booth, strip = (x * 0.65 for x in (wash, coil, ceil, booth, strip))
        if o["mode"] == "automatic":
            ceil, tube = ceil * 0.9, tube * 0.9
        seed = number + nth + o.get("variation_seed", 0)
        final = bool(big_ids) and sid == big_ids[-1]
        lift = 1.0 + 0.08 * min(2, nth) + (0.08 if final else 0)  # later repeats of a part are a little bigger
        if choreo:
            wash, coil, ceil, fan, booth, move, spot, tube, strip, laser = chorus.LOOKS[main_look]["base"]
        # density sets how brightly the room sits as well as how busy it is
        glow = den["glow"] * (0.85 if style == "relaxed" else 1.0)
        wash, coil, ceil, fan, booth, move, spot, tube, strip = (min(1.0, x * glow) for x in (wash, coil, ceil, fan, booth, move, spot, tube, strip))

        # ----- layer 1: the atmosphere of the section -----
        fade = 120 if big else min(length * 0.3, max(300, 4 * beat * o["fade"]))
        for groups, color, value in ((WASH, dom, wash), (["HEATING_ELEMENTS"], dom, coil * lift), (["MAIN_CEILING_LEDS"], sec, ceil * lift),
                                     (["FAN_LIGHTING"], sec, fan), (["DJ_BOOTH_LEDS"], acc, booth), (["FLOOR_LEDS"], dom, strip),
                                     (["MOVING_HEADS"], sec, move * lift), (["SPOTLIGHTS"], acc, spot), (["PIXEL_TUBES"], sec, tube),
                                     (["DANCE_FLOOR"], dom, 0), (["LASERS"], acc, laser if fx["lasers"] else 0)):
            show.fade(a, sid, groups, value, color, fade)
        show.add(a, "effect", sid, groups=["MAIN_CEILING_LEDS"], effect="breathe" if calm else "none", speed=0.6)
        show.add(a, "effect", sid, groups=["WALL_LEDS", "TERRACE_LEDS"], effect="wave" if not calm else "breathe", speed=0.8 if big else 0.5)
        show.add(a, "effect", sid, groups=["FAN_LIGHTING"], effect="chase" if big else "none", speed=1.0)
        show.add(a, "fan_speed", sid, value="OVERDRIVE" if big and final else "HIGH" if big else "SLOW" if calm else "NORMAL")
        lasers = chorus.LOOKS[main_look]["lasers"] if choreo else _turn(["fan", "cross", "tunnel"], seed) if big else "sweep"
        show.add(a, "lasers", sid, value=lasers if fx["lasers"] and laser > 0 and nuance != "lead" else "off")
        if fx["smoke"]:
            show.add(a, "smoke", sid, value=3 if big and final else 2 if big else 0 if kind == "pre-drop" else 1)

        bars = [x for x in m["bars"] if a - 30 <= x["start"] < b - 100]
        downbeats = [x["start"] for x in bars] or [a]
        grid = _grid(beats, a, b, 1, beat)

        if kind == "pre-drop":
            if o["blackout"]:
                show.add(max(a, b - beat), "set_intensity", sid, groups=["ALL"], intensity=0)
            continue

        trusted = s["user"] or s["confidence"] >= high or (hot and kind in ("main", "verse") and s["energy"] >= 0.85 and s["confidence"] >= high - 0.15)

        # ----- phrases -----
        size = den["phrase"] * stretch
        starts = downbeats[::size]
        if len(starts) > 1 and b - starts[-1] < beat * 6:
            starts.pop()
        phrases = [(a if i == 0 else starts[i], starts[i + 1] if i + 1 < len(starts) else b) for i in range(len(starts))]

        keys = follow.keys_for(show, o) if nuance else None
        e = m.get("expression") or {}
        sung = follow._within(e.get("vocal", []), a, b) if nuance else []
        played = follow._within(e.get("melody", []), a, b) if nuance else []

        # Keep the same rhythm source and tube assignment across a whole section.
        section_kicks = drum_times(a, b, "kick")
        use_kick = len(section_kicks) >= 2 or "kick" in off
        tube_notes = nuance == "blend" and len(played) >= length / beat / 4
        if nuance == "lead":
            follow.lead(show, o, s, (dom, sec, acc), drums)
        elif kind in ("build", "pre-chorus") and sure:
            _build(show, sid, s, a, b, (dom, sec, acc), den, grid, seed, style == "peak")
        elif choreo:
            strength = 0.8 if style == "relaxed" else 1.0
            previous = None
            for p, (pa, pb) in enumerate(phrases):
                beat = show.beat = timing.period(m, pa)
                phrase_bars = [bar for bar in bars if pa - 30 <= bar["start"] < pb - 30]
                part = chorus.Phrase(show, sid, pa, pb, _grid(beats, pa, pb, 1, beat), downbeats, drum_times(pa, pb, "kick"),
                                     drum_times(pa, pb, "snare", "clap"), (dom, sec, acc), strength, den["layers"])
                part.use_kick = use_kick and part.layers > 1
                key = chorus.response(main_look, answer_look, part, phrase_bars, previous, p, final)
                if p and not s.get("colors") and key != previous and p % 2:
                    part.A, part.B = part.B, part.A
                chorus.phrase(show, sid, key, p, part, trusted)
                previous = key
        else:
            for p, (pa, pb) in enumerate(phrases):
                beat = show.beat = timing.period(m, pa)
                turn = seed + p * (1 if o["variation"] > 0.15 else 0)
                part = [x for x in bars if pa - 30 <= x["start"] < pb - 100] or bars[:1]
                energy = sum(0.5 * x["loud"] + 0.3 * x["bass"] + 0.2 * x["kick"] for x in part) / max(1, len(part))
                kicks, snares, hats = drum_times(pa, pb, "kick"), drum_times(pa, pb, "snare", "clap"), drum_times(pa, pb, "closed_hat", "open_hat")
                pulse_grid = _grid(beats, pa, pb, 1, beat)
                playing = {n: heard(n, pa, pb) for n in ("piano", "pads", "lead", "synth", "guitar", "strings", "vocals")}
                rhythmic = len(kicks) >= 2 or kind in ("drop", "chorus", "main", "verse")
                second = [dom, sec, acc][turn % 3]

                if hot:
                    _peak_phrase(show, sid, pa, pb, p, turn, (dom, sec, acc), den,
                                 kicks if use_kick else pulse_grid, snares, pulse_grid, beats, trusted)
                    continue

                # colour and atmosphere travel from phrase to phrase inside the palette
                if p:
                    show.fade(pa, sid, ["MAIN_CEILING_LEDS"], ceil * lift * (0.75 + 0.5 * energy), [sec, acc, dom][p % 3], beat * 2)
                    show.fade(pa, sid, ["HEATING_ELEMENTS"], coil * lift * (0.75 + 0.45 * energy), [dom, dom, sec][(p + nth) % 3], beat * 2)
                    show.fade(pa, sid, ["WALL_LEDS", "TERRACE_LEDS"], wash * (0.8 + 0.6 * energy), [dom, sec][p % 2], beat * 2)
                    show.fade(pa, sid, ["MOVING_HEADS"], move * lift * (0.85 + 0.3 * energy), [sec, acc, dom][(p + 1) % 3], beat)

                # movement: one decision per phrase, shaped by what is playing
                lead = playing["lead"][0] > 0.4 or playing["synth"][0] > 0.4
                paths = ["sweep", "eight", "circle"] if calm else (["circle", "alternate", "crowd", "eight", "random"] if big else ["eight", "circle", "alternate", "sweep"])
                path = _turn(paths, turn + (1 if lead else 0))
                pace = (0.3 if calm else 1.15 if big else 0.7) * (0.8 + 0.5 * energy) * (1.2 if lead and not calm else 1)
                show.add(pa, "movement", sid, pattern=path, speed=show.speed(pace), range=round(min(2, (0.8 if calm else 1.25 if big else 1.0) + 0.15 * (turn % 3)), 2))

                # ----- layer 2: rhythm -----
                if rhythmic:
                    floor_triggers = _every(kicks, den["rhythm"]) if use_kick else _every(pulse_grid, den["rhythm"] * (2 if calm else 1))
                    names = ["center_out", "alternate", "rotate", "outside_in", "chase", "sequential"] if big else ["center_out", "alternate", "outside_in", "rotate", "sequential"]
                    show.pattern(sid, pa, pb, mapping["kick"], _turn(names, turn + number), floor_triggers, beat * (0.76 if big else 0.68), 0.95 if big else 0.82, second if p % 2 else dom)
                    heard_notes = tube_notes
                    ticks = _grid(beats, pa, pb, den["tubes"], beat) if den["tubes"] >= 1 else _every(pulse_grid, 2)
                    if calm:
                        ticks = _every(pulse_grid, 2)
                    if not heard_notes:
                        show.pattern(sid, pa, pb, mapping["hats"], _turn(["chase", "alternate", "center_out", "wave", "outside_in"], turn), ticks,
                                     beat * (0.7 if den["tubes"] < 2 else 0.45), 0.85 if big else 0.6, [sec, acc][turn % 2])
                    booth_hits = _every(kicks if use_kick else pulse_grid, den["booth"])
                    show.hits(sid, booth_hits, [mapping["bass"], "FLOOR_LEDS"], 1 if big else 0.85, min(500, max(90, beat * 0.55)))
                    if den["layers"] >= 2 and (big or kind == "main"):
                        show.pattern(sid, pa, pb, mapping["energy"], _turn(["center_out", "outside_in", "sequential", "rotate"], turn),
                                     _every(pulse_grid, 2 if den["layers"] < 3 else 1), beat * 1.1, 0.85 if big else 0.65, acc if p % 2 else dom)
                    if snares and (big or den["layers"] >= 3):
                        show.pattern(sid, pa, pb, mapping["snare"], "alternate", snares, beat * 0.6, 0.95, pal[5] if big else acc)
                        if den["layers"] >= 3:
                            show.hits(sid, snares, ["MOVING_HEADS"], 1, min(400, beat * 0.5))
                    if den["layers"] >= 4 and hats:
                        show.pattern(sid, pa, pb, "DECORATIVE_LEDS", "chase", _every(hats, 2), beat * 0.4, 0.8, acc)
                    if den["layers"] >= 3 and big:
                        show.pattern(sid, pa, pb, "FAN_LIGHTING", "rotate", pulse_grid, beat * 0.8, 1, acc)
                elif kind == "intro":
                    show.pattern(sid, pa, pb, mapping["hats"], _turn(["wave", "center_out", "sequential"], turn), None, beat * 2, 0.4, sec)
                else:
                    # no beat: slow gestures that still move
                    show.pattern(sid, pa, pb, mapping["kick"], _turn(["wave", "center_out", "rotate"], turn), _every(pulse_grid, 4) or [pa], beat * 3.5, 0.45, second)
                    show.pattern(sid, pa, pb, mapping["hats"], _turn(["wave", "outside_in", "sequential"], turn), None, beat * 2, 0.45, sec)
                    show.pattern(sid, pa, pb, mapping["energy"], _turn(["outside_in", "center_out"], turn), _every(pulse_grid, 4) or [pa], beat * 3, 0.45, acc)

                if den["split"] and pb - pa > beat * 10:
                    half = pa + (pb - pa) // 2
                    show.add(half, "movement", sid, pattern=_turn(paths, turn + 2), speed=show.speed(pace * 1.15), range=round(min(2, 1.1 + 0.2 * ((turn + 1) % 3)), 2))
                    show.pattern(sid, half, pb, "DECORATIVE_LEDS" if calm else "TERRACE_LEDS", _turn(["outside_in", "center_out", "alternate"], turn),
                                 _every(_grid(beats, half, pb, 1, beat), 2), beat, 0.75, acc)

                # ----- layer 3: what else is being played -----
                expression = 0
                limit = {1: 1, 2: 2, 3: 3, 4: 4}[den["layers"]]
                for name, (cover, amount) in sorted(playing.items(), key=lambda kv: -kv[1][0] * (0.3 + kv[1][1])):
                    if cover < 0.35 or expression >= limit or (nuance == "blend" and name in ("vocals", "piano", "lead", "synth", "guitar", "strings")):
                        continue  # in a blended section these are followed note by note instead
                    target = mapping.get(name, "SPOTLIGHTS")
                    strength = 0.45 + 0.55 * min(1, amount * 1.6)
                    if name == "piano":
                        show.pattern(sid, pa, pb, target, _turn(["sequential", "center_out", "outside_in"], turn), pulse_grid, beat * 1.2, strength, pal[5])
                    elif name == "pads":
                        show.fade(pa, sid, [target], min(1, ceil * lift + 0.35 * amount), acc, min(pb - pa, beat * 8))
                        show.pattern(sid, pa, pb, "WALL_LEDS", "wave", None, beat * 2, 0.35 + 0.4 * amount, acc)
                    elif name == "lead":
                        show.pattern(sid, pa, pb, "PIXEL_TUBES", "wave", None, beat / 2, strength, acc)
                    elif name == "synth":
                        show.pattern(sid, pa, pb, "TERRACE_LEDS", "chase", _every(pulse_grid, 1), beat * 0.7, strength * 0.9, [acc, sec][turn % 2])
                    elif name == "vocals":
                        show.pattern(sid, pa, pb, mapping["vocals"], _turn(["alternate", "sequential"], turn), _every(downbeats_in(downbeats, pa, pb), 1), beat * 3, 0.6, pal[3])
                    else:
                        show.pattern(sid, pa, pb, target, "alternate", _every(pulse_grid, 2), beat, strength, acc)
                    expression += 1

                # a short fill closes the phrase, and the two sides of the room answer each other
                if den["fills"] and rhythmic and not calm and pb - pa > beat * 8 and p % 2 == 1:
                    eighths = _grid(beats, pb - int(beat * 2), pb, 2, beat)
                    show.pattern(sid, pb - int(beat * 2), pb, mapping["hats"], _turn(["left_right", "right_left"], turn), eighths, beat * 0.4, 1, pal[3])
                    for k, t in enumerate(_grid(beats, pb - int(beat * 2), pb, 1, beat)):
                        show.add(t, "pulse", sid, groups=[["WALL_LEDS", "TERRACE_LEDS"][k % 2]], color=acc, intensity=show.level(0.9), dur=int(beat * 0.6))

                # a small accent where a later phrase of a big section begins
                if big and p and p % 2 == 0:
                    if o["flashes"]:
                        show.add(pa, "flash", sid, groups=["MOVING_HEADS"], color=pal[5], dur=140, intensity=show.level(0.9))
                    if trusted and fx["co2"] and p % 4 == 2:
                        show.majors.append((pa, 8, 1200, "co2", {}, sid))
                    elif trusted and fx["flames"] and p % 4 == 0:
                        show.majors.append((pa, 8, 2500, "flame_burst", {"value": _turn(["DOUBLE BURST", "ALTERNATING FLAMES", "SINGLE BURST"], turn)}, sid))

        beat = show.beat = timing.period(m, a)
        if percussive:
            accents = drum_times(a, b, "snare", "clap", "closed_hat", "open_hat")
            show.pattern(sid, a, b, mapping["hats"], "chase", accents[::2], beat*.6, .96, sec)
        if nuance == "blend":
            if tube_notes:
                follow.keyboard(show, sid, "PIXEL_TUBES", played, keys, 1.0)
            follow.voice(show, sid, sung, keys)
            follow.bloom(show, sid, ["WALL_LEDS", "TERRACE_LEDS"], sung, keys, 0.9)
            follow.held_notes(show, sid, sung, keys)
            follow.stops(show, sid, a, b, [(["HEATING_ELEMENTS"], coil), (WASH, wash), (["MOVING_HEADS"], move), (["FAN_LIGHTING"], fan),
                                           (["DJ_BOOTH_LEDS"], booth), (["FLOOR_LEDS"], strip), (["MAIN_CEILING_LEDS"], ceil), (["PIXEL_TUBES"], tube)])
        elif nuance == "accent":
            follow.voice(show, sid, sung, keys)
            if kind not in ("build", "pre-chorus"):
                follow.stops(show, sid, a, b, [(["HEATING_ELEMENTS"], coil), (WASH, wash), (["MOVING_HEADS"], move), (["FAN_LIGHTING"], fan),
                                               (["DJ_BOOTH_LEDS"], booth), (["FLOOR_LEDS"], strip), (["MAIN_CEILING_LEDS"], ceil), (["PIXEL_TUBES"], tube)])

        # ----- speeding up, fills, and every other player -----
        if o.get("rush", True) and kind != "outro":
            for x, y in rising:
                x, y = max(x, a), min(y, b)
                if y - x > beat * 4:
                    follow.ramp(show, sid, x, y, (dom, sec, acc), o["blackout"] and y == b)
            follow.rushes(show, sid, a, b, drums, (dom, sec, acc), rising)
        if o.get("follow", True) and nuance != "lead":
            follow.layers(show, sid, a, b, drums, keys, nuance == "blend")

        # ----- layer 4: highlights -----
        if choreo:
            if trusted:
                chorus.impact(show, sid, a, main_look, pal[5], final, style == "peak")
        elif big:
            if trusted:
                _drop_impact(show, sid, a, b, (dom, sec, acc), seed + counts[kind], final, grid, style == "peak")
        elif kind in ("breakdown", "bridge") and number:
            show.add(a, "pulse", sid, groups=["SPOTLIGHTS"], color=pal[5], intensity=show.level(0.8), dur=int(min(4000, beat * 4)))
            if fx["smoke"]:
                show.add(a + 100, "smoke", sid, value=2)
        if kind == "outro":
            for i, groups in enumerate((["LASERS", "PIXEL_TUBES", "DANCE_FLOOR"], ["MOVING_HEADS", "SPOTLIGHTS", "FLOOR_LEDS"], ["ALL"])):
                t = a + length * (0.4 + 0.18 * i)
                show.fade(t, sid, groups, 0, None, max(500, min(b - t - 100, length * 0.35)))

        following = sections[number + 1] if number + 1 < len(sections) else None
        if o["blackout"] and following and following["type"] in ("drop", "chorus") and kind not in ("build", "pre-chorus", "pre-drop", "drop", "chorus"):
            show.fade(b - beat * 4, sid, ["ALL"], 0.1, None, beat * 3)

        # new instruments announce themselves; slow arrivals are followed instead
        for name, layer in layers.items() if nuance != "lead" else ():
            if name in ("kick", "snare", "hats", "bass", "ambient"):
                continue
            for seg in layer["segments"]:
                if not (a <= seg["start"] < b - 1000) or seg["start"] < 1000 or seg["confidence"] < low:
                    continue
                target = mapping.get(name, "SPOTLIGHTS")
                if seg["entrance"] == "gradual":
                    show.fade(seg["start"], sid, [target], min(1, 0.5 + seg["intensity"]), acc, max(3000, seg["fade_ms"]))
                elif seg["end"] - seg["start"] > 4000:
                    show.pattern(sid, seg["start"], min(b, seg["start"] + beat * 4), target, "center_out", _grid(beats, seg["start"], seg["start"] + int(beat * 4), 2, beat), beat * 0.45, 1, pal[3])
        last = -9000
        for i, v in enumerate(vocals if not nuance else []):
            quiet_before = v["start"] - (vocals[i - 1]["end"] if i else -9000)
            if a <= v["start"] < b and v["confidence"] >= high and quiet_before >= 700 and v["start"] - last > 6000:
                show.add(v["start"], "pulse", sid, groups=[mapping["vocals"], "DJ_BOOTH_LEDS"], color=pal[3], intensity=show.level(0.95), dur=int(min(4000, max(800, v["end"] - v["start"]))))
                last = v["start"]

    # never more major effects at once than the operator allows
    running, last_flame = [], -30000
    for t, _, ms, kind, extra, sid in sorted(show.majors, key=lambda x: (x[0], x[1])):
        if sum(end > t + 10 for end in running) >= o["max_major"]:
            continue
        if kind == "flame_burst":
            if t - last_flame < 3000:
                continue
            if extra["value"] == "FULL STAGE IGNITION" and t - last_flame < 22000:
                extra = {"value": "DOUBLE BURST"}
            last_flame = t
        running.append(t + ms)
        show.add(t, kind, sid, **copy.deepcopy(extra))
    events = sorted(moments.apply(show.events, m, o, only), key=lambda e: e["t"])
    events = _stage_cues(events, m)
    _style_lasers(events, m, o, stretch)
    _harmonize(events, m, o)
    _full_floor(events, m, o)
    for e in events:  # a colour chosen for one moment is already there and stays
        key = next((k for k, (_, kinds) in TINTS.items() if e["type"] in kinds), "confetti_colour" if e["type"] == "confetti" else None)
        wanted = o.get(key, "usual") if key and "color" not in e else "usual"
        if wanted not in ("usual", "multi"):
            e["color"] = palette(o)[0] if wanted == "song" else wanted
        if "color" in e and e["type"] in TINTS["strobe_colour"][1]:
            e["color"] = safe_flash(e["color"])
    from . import stagefx
    stagefx.arrange(events, m, o, stretch, palette(o)[0])
    stagefx.phrases(events, m, o)
    _limit_flashes(events)
    if o["mode"] == "manual":
        for e in events:
            e["suggested"] = e["off"] = True
    return events


def repaint_lasers(events, section, settings):
    """Your own laser events of a part take the colours chosen for the part, too (the others are generated again)."""
    mode = section.get("lasers")
    for e in events:
        if mode and e["type"] == "lasers" and e["value"] != "off" and section["start"] <= e["t"] < section["end"]:
            if mode == "single":
                e.pop("colors", None)
            else:
                e["colors"] = "rainbow" if mode == "rainbow" else list(dict.fromkeys(section_palette(section, settings)[:4]))


def laser_look(events, section):
    """The colours the beams have in a part: "rainbow", a list, [] for one colour, or None without lasers."""
    found = [e.get("colors") for e in events if e["type"] == "lasers" and e["value"] != "off" and not e.get("off")
             and section["start"] <= e["t"] < section["end"]]
    if "rainbow" in found:
        return "rainbow"
    return next((c for c in found if c), []) if found else None


CHORUS_LASERS = ["fan", "bloom", "cross", "circle", "tunnel", "wave"]


def _stage_cues(events, m):
    """Resolve simultaneous state changes before colouring and export, never in manual imports."""
    by_time = {}
    kept = []
    for e in events:
        if e["type"] in ("lasers", "movement", "smoke", "fan_speed", "fog", "mirrorball"):
            by_time[e["t"], e["type"]] = e
        else:
            kept.append(e)
    kept.extend(by_time.values())
    screens = [e for e in kept if e["type"] == "screen_strobe"]
    flames = {e["t"] for e in kept if e["type"] in ("fire", "flame_burst")}
    ends = {s["id"]:s["end"] for s in m["sections"]}
    for e in kept:
        t = e["t"]
        kind = e["type"]
        if kind not in ("co2", "confetti", "sparks"):
            continue
        screen = next((s for s in screens if s["t"] <= t < s["t"]+s["dur"]), None)
        step = timing.period(m, t)
        if screen:
            target = screen["t"] + screen["dur"] + round(step * {"co2":.5,"confetti":0,"sparks":1}[kind])
        elif t in flames and kind == "co2":
            target = t + round(step*.5)
        else:
            continue
        if target+150 < ends.get(e["section"],t) and not any(
                other is not e and other["type"] == kind and abs(other["t"]-target)<3000 for other in kept):
            e["t"] = target
    return sorted(kept, key=lambda e:e["t"])


def _style_lasers(events, m, o, stretch=1):
    """Use the 3.6 peak rotation, timed to local bars rather than duplicate cues."""
    by_id = {s["id"]: s for s in m["sections"]}
    found = moments.blocks(m, o)
    final = found[-1] if found else None
    rotation = o.get("variation_seed", 0)
    cues = [e for e in events if e["type"] == "lasers"]
    previous = None
    for i, e in enumerate(cues):
        s = by_id[e["section"]]
        kind = s["type"]
        big = kind in ("chorus", "drop")
        if not o["fx"]["lasers"] or (e["value"] == "off" and not big):
            e["value"] = "off"
            previous = None
            continue
        end = min(s["end"], cues[i+1]["t"] if i+1<len(cues) else s["end"])
        beat = timing.period(m, e["t"])
        build = kind in ("build", "pre-drop", "pre-chorus")
        calm = kind in ("breakdown", "bridge", "interlude", "intro", "outro")
        interval = (8 if build else 16) * stretch
        seq = [e]
        if o["density"] != "minimal":
            for bar in m["bars"]:
                t = bar["start"]
                if t >= end-2*beat:
                    break
                if t-seq[-1]["t"] >= (interval-.55)*beat:
                    seq.append(dict(e,t=t))
        events.extend(seq[1:])
        pal = section_palette(s,o)
        colors = s.get("colors") or pal
        mode = s.get("lasers") or o.get("laser_colours", "auto")
        shapes = (CHORUS_LASERS if big else ("sweep","fan","cross","tunnel") if build
                  else ("liquid","circle","wave") if calm else ("sweep","wave","cross","circle"))
        for cue in seq:
            rotation += 1
            shape = shapes[rotation % len(shapes)]
            cue["value"] = previous = shape
            cue.pop("colors",None)
            peak = big and final and final["start"]-60 <= cue["t"] < final["end"]
            finale = peak and (abs(cue["t"]-final["start"])<65 or
                               cue["t"] >= final["end"]-8*beat)
            if mode == "rainbow" or (mode == "auto" and finale and moments.rainbow_allowed(final, o)):
                cue["colors"] = "rainbow"
            elif mode == "palette" or (mode == "auto" and (big or build) and rotation%3):
                pair = list(dict.fromkeys(colors[:4] if mode=="palette" else [colors[0],colors[2]]))
                if len(pair)>1:
                    cue["colors"] = pair
    events.sort(key=lambda e:e["t"])


def _harmonize(events, m, o):
    """Confine large surfaces to a common pair. Save highlights for small sources and impacts."""
    sections = {s["id"]:s for s in m["sections"]}
    broad = {"WALL_LEDS","TERRACE_LEDS","FLOOR_LEDS","MAIN_CEILING_LEDS",
             "DANCE_FLOOR","HEATING_ELEMENTS","DECORATIVE_LEDS","AMBIENT"}
    for e in events:
        s = sections.get(e["section"])
        if not s or not e.get("color") or s.get("colors") or e["type"]=="flash":
            continue
        groups = set(e.get("groups",()))
        if groups.intersection(o.get("group_colors",{})):
            continue
        pal = section_palette(s,o)
        c = e["color"]
        if c not in pal:
            continue
        big = s["type"] in ("drop","chorus")
        if groups & broad:
            if big and c==pal[5] and e["type"] in ("pattern","hits","pulse"):
                continue
            e["color"] = pal[0] if c in (pal[0],pal[3],pal[4]) else pal[2 if big else 1]
        elif c in (pal[3],pal[4]):
            e["color"] = pal[2 if c==pal[3] else 0]


def _full_floor(events, m, o):
    """Reserve full tile output for the peaks, leaving the space between kicks visible."""
    loud = {s["id"] for s in m["sections"] if s["type"] in ("drop","chorus")}
    for e in events:
        if e["type"] in ("pattern","hits") and e["groups"] == ["DANCE_FLOOR"]:
            if e["section"] in loud:
                e["intensity"] = round(min(1.0, o["intensity"]), 3)


def downbeats_in(downbeats, a, b):
    return [t for t in downbeats if a - 30 <= t < b - 30] or [a]


def _limit_flashes(events):
    """Never more than three flashes in a second."""
    kept = []
    for e in list(events):
        if e["type"] == "flash":
            if len(kept) >= 3 and e["t"] - kept[-3] < 1010:
                events.remove(e)
            else:
                kept.append(e["t"])


def _build(show, sid, s, a, b, colors, den, grid, seed, peak=False):
    """Four stages: more fixtures, faster steps, narrowing movement, then a breath before the release."""
    dom, sec, acc = colors
    o, beat, beats, mapping, pal = show.o, show.beat, show.m["beats_ms"], show.mapping, show.pal
    end = b - beat if o["blackout"] else b
    quarter = (end - a) / 4
    edges = [a + int(quarter * i) for i in range(4)] + [int(end)]
    rates = [0.5, 1, 2, 4 if den["layers"] >= 2 else 2]
    paths = [("sweep", 0.45, 1.8), ("eight", 0.8, 1.4), ("circle", 1.3, 0.9), ("circle", 2.2, 0.4)]  # the beams close in
    for i in range(4):
        sa, sb = edges[i], edges[i + 1]
        strength = 0.55 + 0.15 * i
        show.add(sa, "movement", sid, pattern=paths[i][0], speed=show.speed(paths[i][1]), range=paths[i][2])
        ticks = _grid(beats, sa, sb, rates[i], beat)
        show.pattern(sid, sa, sb, mapping["kick"], ["sequential", "outside_in", "center_out", "chase"][i], _grid(beats, sa, sb, min(2, rates[i]), beat), beat / rates[i] * 1.2, strength, [dom, dom, sec, acc][i])
        show.pattern(sid, sa, sb, mapping["hats"], ["wave", "center_out", "alternate", "chase"][(i + seed) % 4], ticks, beat / rates[i] * 1.1, strength, [sec, sec, acc, pal[3]][i])
        show.fade(sa, sid, ["MAIN_CEILING_LEDS"], 0.25 + 0.2 * i, [sec, sec, acc, pal[3]][i], sb - sa)
        show.fade(sa, sid, ["HEATING_ELEMENTS"], 0.45 + 0.15 * i, [dom, dom, sec, acc][i], sb - sa)
        if i >= 1:
            show.pattern(sid, sa, sb, mapping["energy"], "outside_in", _grid(beats, sa, sb, rates[i] / 2, beat), beat / rates[i] * 1.6, strength, acc)
        if i >= 2:
            show.pattern(sid, sa, sb, "WALL_LEDS", "center_out", ticks, beat / rates[i], strength, acc)
            show.pattern(sid, sa, sb, "SPOTLIGHTS", "alternate", _grid(beats, sa, sb, min(2, rates[i]), beat), beat / rates[i], strength, pal[5])
    show.fade(a, sid, ["DJ_BOOTH_LEDS", "FAN_LIGHTING"], 0.95, acc, end - a)
    show.fade(edges[2], sid, ["MOVING_HEADS"], 0.95, acc, edges[4] - edges[2])
    if o["fx"]["lasers"]:
        show.add(edges[3], "lasers", sid, value="cross")
        show.fade(edges[3], sid, ["LASERS"], 0.8, acc, edges[4] - edges[3])
    if o["fx"]["smoke"]:
        show.add(edges[3], "smoke", sid, value=3)
    trusted = s["user"] or s["confidence"] >= o["high_confidence"]  # blinders and strobes need a section we believe
    if trusted and o["fx"]["blinders"]:
        t = b - int(4 * beat)
        show.add(t, "pulse", sid, groups=["BLINDERS"], color=pal[5], intensity=show.level(0.45), dur=int(min(2000, beat)))
    if o["flashes"]:
        t = b - 4 * beat
        while t < end - 50:
            show.add(t, "flash", sid, groups=["SPOTLIGHTS"], color=pal[5], dur=120, intensity=show.level(0.85))
            t += max(beat / (1 if t < b - 2 * beat else 2), 360)
    trusted_strobes = trusted and s["type"] == "build"  # a sung lead-in lifts without strobes
    if trusted_strobes and peak and o["fx"]["strobes"]:  # the strobes speed up into the release, never above 3 a second
        for start, length, rate in ((b - 8 * beat, 2 * beat, 2.0), (b - 4 * beat, 3 * beat, 3.0)):
            if start > a:
                show.add(start, "strobe", sid, groups=[o["strobe"]["group"]], dur=int(min(3000, length)), rate=rate, intensity=o["strobe"]["intensity"])
    elif trusted_strobes and o["fx"]["strobes"]:
        st = o["strobe"]
        show.majors.append((b - int(2 * beat) - 0, 5, beat, "strobe", {"groups": [st["group"]], "dur": int(min(3000, beat)), "rate": st["rate"], "intensity": st["intensity"]}, sid))
    if o["blackout"]:
        show.fade(b - int(beat * 5), sid, [*WASH, "HEATING_ELEMENTS", "MAIN_CEILING_LEDS", "DJ_BOOTH_LEDS", "FLOOR_LEDS"], 0.14, None, beat * 3)
        show.add(b - beat, "set_intensity", sid, groups=["ALL"], intensity=0)


def _peak_phrase(show, sid, pa, pb, p, turn, colors, den, kicks, snares, pulse_grid, beats, trusted):
    """Four bars flat out. The room swings on the kick; movers, tubes and floor keep travelling in between."""
    dom, sec, acc = colors
    o, fx, beat, pal, mapping = show.o, show.o["fx"], show.beat, show.pal, show.mapping
    bar = beat * 4
    hits = kicks
    spaced, last = [], -10 ** 9
    for t in hits:  # a swing of the whole room at most three times a second
        if t - last >= 340:
            spaced.append(t)
            last = t
    if not spaced:
        return
    hold = int(min(400, max(110, beat * 0.55)))
    if p % 2 == 0:  # the whole room together
        show.hits(sid, spaced, HALF_A + HALF_B, 1.0, hold)
    else:  # one half answers the other
        show.hits(sid, spaced[0::2], HALF_A, 1.0, hold)
        show.hits(sid, spaced[1::2], HALF_B, 1.0, hold)
    first, second = [(dom, sec), (acc, dom), (sec, pal[3])][turn % 3]
    show.fade(pa, sid, HALF_A, None, first, 150)
    show.fade(pa, sid, HALF_B, None, second, 150)
    show.fade(pa, sid, ["MOVING_HEADS", "PIXEL_TUBES"], None, [pal[5], acc, dom][turn % 3], 150)
    eighths = _grid(beats, pa, pb, 2, beat)
    show.pattern(sid, pa, pb, mapping["kick"], ["alternate", "center_out", "rotate", "outside_in"][turn % 4], spaced, beat * 0.9, 1.0, pal[3] if p % 2 else dom)
    show.pattern(sid, pa, pb, mapping["hats"], ["chase", "alternate", "sequential", "center_out"][turn % 4], eighths, beat * 0.45, 1.0, [acc, pal[5], sec][turn % 3])
    show.pattern(sid, pa, pb, "SPOTLIGHTS", "alternate", snares or spaced[1::2], beat * 0.6, 1.0, pal[5])
    half = pa + (pb - pa) // 2
    for k, t in enumerate((pa, half)):  # the movers change course every two bars
        show.add(t, "movement", sid, pattern=["circle", "alternate", "crowd", "random", "eight"][(turn * 2 + k) % 5], speed=show.speed(1.9 + 0.2 * (turn % 3)), range=2.0)
    show.add(pa, "lasers", sid, value=["fan", "cross", "tunnel"][turn % 3] if fx["lasers"] else "off")
    if fx["smoke"] and p % 2 == 0:
        show.add(pa, "smoke", sid, value=3)
    if not p:
        return  # the first phrase has the drop's own impact
    if o["flashes"]:
        show.add(pa, "flash", sid, groups=["MOVING_HEADS", "SPOTLIGHTS"], color=pal[5], dur=160, intensity=show.level(1))
    if trusted and fx["blinders"]:
        show.majors.append((pa, 6, 600, "pulse", {"groups": ["BLINDERS"], "color": pal[5], "intensity": show.level(1), "dur": int(min(1500, beat * 2))}, sid))
    if trusted and p % 2 == 0 and fx["flames"]:
        show.majors.append((pa, 7, 2500, "flame_burst", {"value": _turn(["DOUBLE BURST", "ALTERNATING FLAMES", "SINGLE BURST"], turn)}, sid))
    elif trusted and p % 2 == 1 and fx["co2"]:
        show.majors.append((pa, 7, 1200, "co2", {}, sid))
    if trusted and fx["strobes"]:  # two beats of strobe lead into the next phrase
        start = int(pb - beat * 2)
        show.add(start, "strobe", sid, groups=[o["strobe"]["group"]], dur=int(min(3000, max(300, beat * 2))), rate=3.0, intensity=o["strobe"]["intensity"])


def _drop_impact(show, sid, a, b, colors, variant, final, grid, peak=False):
    """The release at a drop or chorus. Three different combinations, so no two in a row look the same."""
    dom, sec, acc = colors
    o, fx, beat, beats, pal = show.o, show.o["fx"], show.beat, show.m["beats_ms"], show.pal
    bar = int(beat * 4)
    variant %= 3
    if o["flashes"]:
        show.add(a, "flash", sid, groups=["MOVING_HEADS", "SPOTLIGHTS"], color=pal[5], dur=200, intensity=show.level(1))
    if peak and fx["strobes"]:  # a full bar of strobe on the release
        show.add(a, "strobe", sid, groups=[o["strobe"]["group"]], dur=int(min(3000, beat * 4)), rate=3.0, intensity=o["strobe"]["intensity"])
        show.add(a, "strobe", sid, groups=["PIXEL_TUBES"], dur=int(min(3000, beat * 2)), rate=3.0, intensity=0.9)
    if fx["blinders"]:
        show.majors.append((a, 0, 900, "pulse", {"groups": ["BLINDERS"], "color": pal[5], "intensity": show.level(1), "dur": int(min(2000, max(500, beat * 2)))}, sid))
    # everything opens from the centre for one bar
    show.pattern(sid, a, min(b, a + bar), "MAIN_CEILING_LEDS", "center_out", _grid(beats, a, a + bar, 2, beat), beat * 0.6, 1, pal[5])
    show.pattern(sid, a, min(b, a + bar), "WALL_LEDS", ["center_out", "alternate", "outside_in"][variant], _grid(beats, a, a + bar, 2, beat), beat * 0.6, 1, acc)
    show.pattern(sid, a, min(b, a + bar), "TERRACE_LEDS", ["outside_in", "sequential", "center_out"][variant], _grid(beats, a, a + bar, 2, beat), beat * 0.6, 1, pal[3])
    show.add(a, "movement", sid, pattern=["circle", "alternate", "crowd"][variant], speed=show.speed(1.6), range=2.0)
    first = [("flame_burst", {"value": "FULL STAGE IGNITION" if final else "DOUBLE BURST"}), ("co2", {}), ("flame_burst", {"value": "ALTERNATING FLAMES"})]
    if final:
        first = [first[0]] * 3
    order = [first[variant], first[(variant + 1) % 3]]
    for priority, (kind, extra) in enumerate(order, start=1):
        key = "flames" if kind == "flame_burst" else "co2"
        if fx[key]:
            show.majors.append((a, priority, 2500 if kind == "flame_burst" else 1200, kind, extra, sid))
    if fx["strobes"] and variant == 2 and not peak:
        st = o["strobe"]
        show.majors.append((a, 3, st["duration"] * 1000, "strobe", {"groups": [st["group"]], "dur": int(min(3, max(.1, st["duration"])) * 1000), "rate": st["rate"], "intensity": st["intensity"]}, sid))
    mid = a + (b - a) // 2
    if b - a > 24 * beat:
        near = min(grid, key=lambda t: abs(t - mid)) if grid else mid
        if fx["flames"]:
            show.majors.append((near, 7, 2500, "flame_burst", {"value": "ALTERNATING FLAMES"}, sid))
        if fx["blinders"]:
            show.majors.append((near, 7, 700, "pulse", {"groups": ["BLINDERS"], "color": pal[5], "intensity": show.level(0.8), "dur": int(min(1500, beat))}, sid))
