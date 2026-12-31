"""Choruses and drops: eight different choreographies, chosen from the song.

Each one moves light through the room in its own way, with its own base levels, movers, lasers and effects. A song gets a
main look and a second one that answers it, so two songs do not share a chorus and one song's choruses stay related.
Everything is mirrored left to right. Whole-room swings stay at three a second or fewer."""
import hashlib

from . import follow, rig

# wash, coils, ceiling, fan, booth, movers, spots, tubes, floor strips, lasers
LOOKS = {
    "shockwave": dict(name="Shockwave: rings burst from the middle", family="travel",
                      base=(.08, .2, .1, .5, .25, .8, .3, .1, .05, .8), paths=("circle", "eight"), speed=1.3, lasers="fan", effect="flames"),
    "tidal": dict(name="Tidal wave: rolls up and down the room", family="travel",
                  base=(.12, .2, .1, .5, .25, .85, .3, .1, .1, .75), paths=("sweep", "eight"), speed=0.8, lasers="sweep", effect="co2"),
    "runway": dict(name="Runway: floor runs out, tubes run in", family="travel",
                   base=(.06, .2, .12, .6, .3, .75, .3, .08, .15, .95), paths=("eight", "alternate"), speed=1.6, lasers="tunnel", effect="co2"),
    "slam": dict(name="Slam: the whole room on the kick", family="blocks",
                 base=(.1, .22, .14, .35, .2, .95, .4, .2, .14, 1.0), paths=("crowd", "random"), speed=2.0, lasers="cross", effect="flames"),
    "updown": dict(name="High and low: ceiling answers the floor", family="blocks",
                   base=(.2, .19, .11, .45, .26, .89, .41, .12, .12, .88), paths=("alternate", "sweep"), speed=1.2, lasers="cross", effect="flames"),
    "checker": dict(name="Checkerboard: two colours trade places", family="blocks",
                    base=(.4, .25, .2, .5, .3, .7, .3, .12, .2, 0), paths=("random", "crowd"), speed=1.1, lasers="off", effect="co2"),
    "beams": dict(name="Beams in the dark: movers and lasers lead", family="mood",
                  base=(.02, .1, .03, .7, .15, 1.0, .7, .12, .02, 1.0), paths=("eight", "circle"), speed=1.5, lasers="fan", effect="co2"),
    "staircase": dict(name="Staircase: every bar fills the room", family="mood",
                      base=(.19, .26, .17, .55, .34, .93, .46, .22, .18, .92), paths=("alternate", "circle"), speed=1.0, lasers="sweep", effect="flames"),
}
# vivid palettes to choose from when the palette is left on automatic
SONG_PALETTES = ["Cooker Room", "Neon Night", "Electric Blue", "Sunset", "Acid", "Cold Contrast"]
# which palette colours lead, answer and highlight: the first chorus, the second, the third
COLOURS = [(0, 2, 5), (2, 1, 5), (0, 1, 3)]
ARCHITECTURE = ["HEATING_ELEMENTS", "MAIN_CEILING_LEDS", "WALL_LEDS", "FAN_LIGHTING", "ENTRANCE_LEDS",
                "TERRACE_LEDS", "FLOOR_LEDS", "DJ_BOOTH_LEDS", "DECORATIVE_LEDS", "AMBIENT", "COOLING_ZONE_LEDS"]


def _hash(music_map, what):
    track = music_map["track"]
    fingerprint = track.get("digest") or str(music_map.get("beats_ms", [])[:128])
    text = f"{fingerprint}|{track['duration_ms']}|{what}"
    return hashlib.sha1(text.encode("utf-8")).digest()[0] / 255


def character(music_map):
    """What the choruses sound like: hits per beat, how much is sung, how hard it goes."""
    big = [s for s in music_map["sections"] if s["type"] in ("drop", "chorus")] or music_map["sections"]
    inside = lambda t: any(s["start"] <= t < s["end"] for s in big)
    beats = max(1, sum(inside(t) for t in music_map["beats_ms"]))
    per_beat = lambda *kinds: sum(h["type"] in kinds and inside(h["t"]) for h in music_map["drums"]) / beats
    length = max(1, sum(s["end"] - s["start"] for s in big))
    sung = sum(max(0, min(v["end"], s["end"]) - max(v["start"], s["start"])) for v in music_map["vocals"] for s in big)
    return dict(kick=min(1.0, per_beat("kick")), hats=min(1.0, per_beat("closed_hat", "open_hat") / 2),
                snare=min(1.0, per_beat("snare", "clap") * 2), voice=min(1.0, sung / length))


def ranking(music_map, power):
    """Every look, best fit first. The song's character decides, and its own fingerprint breaks the ties."""
    c = character(music_map)
    tempo = min(1.0, max(0.0, (music_map["tempo"]["bpm"] - 95) / 55))
    fit = {"slam": power * 0.8 + c["kick"] * 0.4, "shockwave": c["kick"] * 0.9, "runway": c["hats"] * 0.6 + tempo * 0.5,
           "checker": c["hats"] * 0.5 + (1 - c["kick"]) * 0.6, "tidal": c["voice"] * 0.6 + (1 - power) * 0.4,
           "updown": c["snare"] * 0.6 + 0.25, "beams": (1 - power) * 0.6 + (1 - c["hats"]) * 0.3,
           "staircase": c["voice"] * 0.5 + 0.35}
    # Syncopated bass benefits from an onset-led pattern. Fast hats can carry
    # a travelling wave while a strong backbeat can alternate ceiling and floor.
    sync = music_map["tempo"].get("syncopation", 0)
    fit["slam"] += .22 * sync + .13 * c["voice"] - .28 * c["hats"]
    fit["shockwave"] += .25 * c["kick"] * (1 - c["voice"])
    fit["runway"] += .42 * c["hats"] * tempo
    fit["updown"] += .33 * c["snare"] * (1 - sync)
    fit["staircase"] += .31 * c["voice"] * (1 - c["hats"])
    return sorted(LOOKS, key=lambda k: -(fit[k] + 0.085 * _hash(music_map, k)))


def choose(music_map, settings, power):
    """(main look, answering look) for this song. "New variation" moves on to the next one."""
    order = ranking(music_map, power)
    wanted = settings.get("chorus_look", "auto")
    main = wanted if wanted in LOOKS else order[settings.get("variation_seed", 0) % len(order)]
    start = order.index(main)
    others = order[start + 1:] + order[:start]
    answer = next((k for k in others if LOOKS[k]["family"] != LOOKS[main]["family"]), others[0])
    return main, answer


def song_palette(music_map, settings):
    c = character(music_map)
    high = music_map["tempo"]["bpm"] >= 140
    if music_map["tempo"].get("syncopation", 0) > .42:
        first = "Acid"
    elif c["snare"] >= .95 and c["kick"] < .7:
        first = "Cooker Room"
    elif c["hats"] > .52:
        first = "Acid" if high else "Neon Night"
    elif c["voice"] > .75:
        first = "Sunset" if high else "Electric Blue"
    elif c["kick"] > .65:
        first = "Cooker Room" if high else "Cold Contrast"
    else:
        first = "Neon Night" if high else "Sunset"
    return SONG_PALETTES[(SONG_PALETTES.index(first) + settings.get("variation_seed", 0)) % len(SONG_PALETTES)]


def bands(group, field, n):
    """The group's lights cut into n mirrored bands by column, row or ring, from the first to the last."""
    steps = rig.steps(group, field)
    out = [rig.fixtures(group, field, steps * i // n, steps * (i + 1) // n) for i in range(n)]
    return [b for b in out if b]


def checker_sets():
    units = rig.group("DANCE_FLOOR")
    sets = ([], [])
    for u in units:
        sets[(u["col"] * 4 // u["cols"] + u["row"] * 5 // u["rows"]) % 2].append(u["lr"] + 1)
    return sorted(sets[0]), sorted(sets[1])


class Phrase:
    """One phrase of a chorus: its beats and drums, the three colours, and the two ways of lighting things."""

    def __init__(self, show, sid, a, b, beats, downbeats, kicks, snares, colors, strength, layers=2):
        self.show, self.sid, self.a, self.b = show, sid, a, b
        self.beats, self.kicks, self.snares, self.beat = beats, kicks, snares, show.beat
        self.use_kick = bool(kicks) and layers > 1
        self.layers = layers
        if layers <= 1:  # minimal density: the same look at half the speed
            self.beats, self.kicks, self.beat = beats[0::2], [], show.beat * 2
            downbeats = downbeats[0::2]
        self.A, self.B, self.W = colors
        self.strength = strength
        # the place of every beat in its bar
        self.place = []
        for t in self.beats:
            start = max((d for d in downbeats if d <= t + 60), default=a)
            self.place.append(int(round((t - start) / self.beat)) % 4)
        # beats far enough apart for the whole room to swing on
        self.swing = self.beats if self.beat >= 340 else self.beats[0::2]

    def at(self, *places):
        return [t for t, p in zip(self.beats, self.place) if p in places]

    def whole(self, groups, times, color, hold=0.55, level=1.0):
        if times:
            self.show.hits(self.sid, [int(t) for t in times], groups, level * self.strength, min(700, max(90, self.beat * hold)), color)

    def some(self, group, fixtures, times, color, hold=0.35, level=1.0):
        times = [t for t in times if t < self.b - 30]
        if times and fixtures:
            follow._triggers(self.show, self.sid, group, times, max(70, self.beat * hold), level * self.strength, color, fixtures)

    def run(self, group, parts, times, color, step, hold=0.3, delay=0.0):
        """Light the parts one after another, starting at each of `times`."""
        for k, part in enumerate(parts):
            self.some(group, part, [t + self.beat * (delay + k * step) for t in times], color, hold)


def _shockwave(p):
    rings, tubes = bands("DANCE_FLOOR", "ring", 5), bands("PIXEL_TUBES", "col", 3)
    for color, times in ((p.A, p.beats[0::2]), (p.B, p.beats[1::2])):
        p.run("DANCE_FLOOR", rings, times, color, 1 / 7, 0.28)
        p.run("PIXEL_TUBES", tubes, times, color, 1 / 7, 0.3, delay=3 / 7)
    p.whole(["WALL_LEDS", "TERRACE_LEDS"], p.at(1, 3), p.W, 0.45, 0.9)
    p.whole(["HEATING_ELEMENTS"], p.at(0, 2), p.A, 0.6)


def _tidal(p):
    rows, tubes = bands("DANCE_FLOOR", "row", 6), bands("PIXEL_TUBES", "row", 4)
    starts = p.beats[0::2]
    for color, times, floor, top in ((p.A, starts[0::2], rows, tubes), (p.B, starts[1::2], rows[::-1], tubes[::-1])):
        p.run("DANCE_FLOOR", floor, times, color, 2 / 7, 0.55)
        p.run("PIXEL_TUBES", top, times, color, 2 / 5, 0.6)
    p.whole(["MAIN_CEILING_LEDS"], p.at(0), p.W, 1.0)
    p.whole(["HEATING_ELEMENTS", "DJ_BOOTH_LEDS"], p.beats, p.A, 0.5, 0.8)
    p.whole(["SPOTLIGHTS"], p.snares, p.W, 0.4)


def _runway(p):
    floor, tubes = bands("DANCE_FLOOR", "col", 4), bands("PIXEL_TUBES", "col", 4)
    half = len(p.beats) // 2
    for first, second, times in ((p.A, p.B, p.beats[:half]), (p.B, p.A, p.beats[half:])):
        p.run("DANCE_FLOOR", floor, times, first, 1 / 4, 0.3)
        p.run("PIXEL_TUBES", tubes[::-1], times, second, 1 / 4, 0.3)
    p.whole(["WALL_LEDS", "TERRACE_LEDS"], p.at(0, 2), p.W, 0.35, 0.85)
    p.whole(["HEATING_ELEMENTS", "FLOOR_LEDS"], p.at(1, 3), p.B, 0.45)


def _slam(p):
    spaced, last = [], -10 ** 9
    for t in (p.kicks if p.use_kick else p.beats):
        if t - last >= 340:
            spaced.append(t)
            last = t
    ones = [t for t in spaced if any(abs(t - d) < 90 for d in p.at(0))]
    everything = ARCHITECTURE + ["DANCE_FLOOR"]
    p.whole(everything, ones, p.W)
    p.whole(everything, [t for t in spaced if t not in ones], p.A)
    p.whole(["SPOTLIGHTS"], p.snares or p.at(1, 3), p.W, 0.5)
    eighths = [t + k * p.beat / 2 for t in p.beats for k in (0, 1)]
    p.show.pattern(p.sid, p.a, p.b, "PIXEL_TUBES", "random", eighths, p.beat * 0.3, p.strength, p.B)


def _updown(p):
    even, odd = p.swing[0::2], p.swing[1::2]
    p.whole(["MAIN_CEILING_LEDS", "HEATING_ELEMENTS", "PIXEL_TUBES"], even, p.A, 0.6)
    p.whole(["DANCE_FLOOR", "FLOOR_LEDS", "DJ_BOOTH_LEDS"], odd, p.B, 0.6)
    p.whole(["WALL_LEDS", "TERRACE_LEDS"], p.at(0), p.W, 0.8)
    p.whole(["SPOTLIGHTS"], p.snares, p.W, 0.4)


def _checker(p):
    one, two = checker_sets()
    offs = [t + p.beat / 2 for t in p.beats]
    p.some("DANCE_FLOOR", one, p.beats, p.A, 0.45)
    p.some("DANCE_FLOOR", two, offs, p.B, 0.45)
    units = rig.group("PIXEL_TUBES")
    for parity, times, color in ((0, p.beats, p.B), (1, offs, p.A)):
        p.some("PIXEL_TUBES", sorted(u["lr"] + 1 for u in units if u["col"] % 2 == parity), times, color, 0.45)
    p.whole(["DJ_BOOTH_LEDS", "FLOOR_LEDS"], p.beats, p.B, 0.4, 0.8)
    p.whole(["MAIN_CEILING_LEDS"], p.at(0), p.W, 0.7)


def _beams(p):
    inner, outer = bands("MOVING_HEADS", "ring", 2)[:2]
    p.some("MOVING_HEADS", inner, p.beats[0::2], p.A, 0.7)
    p.some("MOVING_HEADS", outer, p.beats[1::2], p.B, 0.7)
    spots = rig.group("SPOTLIGHTS")
    offs = [t + p.beat / 2 for t in p.beats]
    for parity, times in ((0, offs[0::2]), (1, offs[1::2])):
        p.some("SPOTLIGHTS", sorted(u["lr"] + 1 for u in spots if u["col"] % 2 == parity), times, p.W, 0.3)
    p.some("DANCE_FLOOR", bands("DANCE_FLOOR", "ring", 5)[0], p.at(0), p.A, 1.6)
    p.show.pattern(p.sid, p.a, p.b, "PIXEL_TUBES", "wave", None, p.beat * 2, 0.5 * p.strength, p.B)
    p.whole(["HEATING_ELEMENTS"], p.at(0), p.A, 1.5, 0.7)


def _staircase(p):
    rings = bands("DANCE_FLOOR", "ring", 3)
    for place, fixtures in enumerate(rings):
        p.some("DANCE_FLOOR", fixtures, p.at(place), p.A, 0.7)
    p.whole(["FLOOR_LEDS"], p.at(0), p.A, 0.7)
    p.whole(["WALL_LEDS", "TERRACE_LEDS", "PIXEL_TUBES"], p.at(1), p.B, 0.7)
    p.whole(["HEATING_ELEMENTS", "DJ_BOOTH_LEDS", "WALL_LEDS", "PIXEL_TUBES"], p.at(2), p.A, 0.7)
    p.whole(ARCHITECTURE + ["DANCE_FLOOR", "PIXEL_TUBES", "SPOTLIGHTS", "MOVING_HEADS"], p.at(3), p.W, 0.6)


DRAW = {"shockwave": _shockwave, "tidal": _tidal, "runway": _runway, "slam": _slam, "updown": _updown,
        "checker": _checker, "beams": _beams, "staircase": _staircase}


def response(main, answer, p, bars, previous, number, final):
    """Keep the hook recognisable. Let a change of instrumentation lead the response."""
    if not number or p.layers < 2:
        return main
    if p.show.o.get("chorus_look", "auto") != "auto":
        return answer if number % 4 == 2 else main
    avg = lambda name: sum(b.get(name, 0) for b in bars) / max(1, len(bars))
    kick = len(p.kicks) / max(1, len(p.beats))
    if number % 4 == 0:
        return main
    if number % 4 == 2:
        return answer if previous != answer else main
    if avg("high") > .64:
        options = ("runway", "checker", "shockwave")
    elif avg("vocal") > .55 and kick < .68:
        options = ("tidal", "beams", "updown")
    elif kick > .75:
        options = ("shockwave", "slam", "staircase")
    else:
        options = ("updown", "staircase", "tidal")
    if not final and number == 1 and p.show.o.get("variation", .6) < .3:
        return main
    return next(k for k in options if k not in (previous, main))


def phrase(show, sid, key, number, p, trusted):
    """Light phrase `number` of a section with the look `key`."""
    o, fx, look = show.o, show.o["fx"], LOOKS[key]
    DRAW[key](p)
    # A small central response on unlit kicks keeps the floor in contact with the bass.
    # Do not fill the dark spaces of an intentional whole-room strobe.
    if p.layers >= 2 and trusted and key != "slam":
        anchors = []
        for t in p.kicks:
            if key in ("runway","shockwave") and any(abs(t-b)<62 for b in p.beats):
                continue
            if not anchors or t - anchors[-1] >= max(180, .39 * p.beat):
                anchors.append(t)
        if anchors:
            p.some("DANCE_FLOOR", bands("DANCE_FLOOR", "ring", 3)[0], anchors, p.B, .40)
    if trusted and p.layers >= 2 and number and len(p.beats) >= 8:
        # Send the last two beats from the stage to the back, or back to the stage.
        end = p.beats[-2]
        times = [end, p.beats[-1]]
        order = ("DJ_BOOTH_LEDS", "WALL_LEDS", "TERRACE_LEDS")
        if number % 2 == 0:
            order = order[::-1]
        for j, g in enumerate(order):
            pulses = [x + (y-x)*j/3 for x, y in zip(times, [times[1], p.b]) if y-x >= 180]
            start = len(show.events)
            p.whole([g], pulses, p.B if j == 1 else p.A, .46, .92)
            for e in show.events[start:]:
                e["_echo"] = p.a
    if p.layers >= 3:  # denser shows answer on the off-beats too
        offs = [t + p.beat / 2 for t in p.beats]
        p.whole(["SPOTLIGHTS"], offs[1::2], p.B, 0.3, 0.8)
        p.whole(["DECORATIVE_LEDS", "ENTRANCE_LEDS"], offs, p.W, 0.25, 0.7)
    if p.layers >= 4:
        eighths = [t + k * p.beat / 2 for t in p.beats for k in (0, 1)]
        show.pattern(sid, p.a, p.b, "FAN_LIGHTING", "rotate", eighths, p.beat * 0.4, p.strength, p.B)
    show.add(p.a, "movement", sid, pattern=look["paths"][number % 2], speed=show.speed(look["speed"]), range=2.0 if number % 2 else 1.6)
    show.add(p.a, "lasers", sid, value=look["lasers"] if fx["lasers"] else "off")
    if fx["smoke"] and number % 2 == 0:
        show.add(p.a, "smoke", sid, value=3 if look["family"] == "mood" else 2)
    if not number:
        return  # the first phrase has the chorus's own impact
    if o["flashes"] and number % 2 == 0:
        show.add(p.a, "flash", sid, groups=["MOVING_HEADS"], color=p.W, dur=150, intensity=show.level(0.95))
    if trusted and number % 2 == 0:
        _effect(show, sid, p.a, look, 7, number)
    if trusted and fx["strobes"]:  # two beats of strobe lead into the next phrase
        show.add(int(p.b - show.beat * 2), "strobe", sid, groups=[o["strobe"]["group"]], dur=int(min(3000, max(300, show.beat * 2))), rate=3.0,
                 intensity=o["strobe"]["intensity"])


def _effect(show, sid, t, look, priority, turn):
    fx = show.o["fx"]
    if look["effect"] == "flames" and fx["flames"]:
        value = ["DOUBLE BURST", "ALTERNATING FLAMES", "SINGLE BURST"][turn % 3]
        show.majors.append((t, priority, 2500, "flame_burst", {"value": value}, sid))
    elif look["effect"] == "co2" and fx["co2"]:
        show.majors.append((t, priority, 1200, "co2", {}, sid))


def impact(show, sid, a, key, white, final, peak):
    """The first hit of a chorus: flash and blinders, then the look's own effect. The last chorus gets everything."""
    o, fx, beat, look = show.o, show.o["fx"], show.beat, LOOKS[key]
    if o["flashes"]:
        show.add(a, "flash", sid, groups=["MOVING_HEADS", "SPOTLIGHTS"], color=white, dur=200, intensity=show.level(1))
    if peak and fx["strobes"]:
        show.add(a, "strobe", sid, groups=[o["strobe"]["group"]], dur=int(min(3000, beat * 4)), rate=3.0, intensity=o["strobe"]["intensity"])
    if fx["blinders"]:
        show.majors.append((a, 0, 900, "pulse", {"groups": ["BLINDERS"], "color": white, "intensity": show.level(1),
                                                 "dur": int(min(2000, max(500, beat * 2)))}, sid))
    if final:
        if fx["flames"]:
            show.majors.append((a, 1, 2500, "flame_burst", {"value": "FULL STAGE IGNITION"}, sid))
        if fx["co2"]:
            show.majors.append((a, 2, 1200, "co2", {}, sid))
    else:
        _effect(show, sid, a, look, 1, 0)
