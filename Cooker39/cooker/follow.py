"""Playing the room like an instrument: the lights answer each note, syllable, stop and swell.

Used where the drums are not carrying the show (breakdowns, intros, verses). Everything is made of ordinary
preset events, so the game needs nothing new: a "keyboard" is a set of rhythm patterns, one per pitch band,
each limited to its own lights with `fixtures`."""
import bisect

from . import rig, timing

CALM = ("intro", "breakdown", "interlude", "outro", "bridge")
# low notes to high notes
KEYS_CONTRAST = ["#2E5BFF", "#6A3CFF", "#B43CFF", "#FF2D8A", "#FF5A36", "#FF9A1F", "#FFE8CC"]
# chords: a fifth apart gives a neighbouring colour, so a progression travels instead of jumping
CHORDS_CONTRAST = ["#2341D6", "#5A2BD1", "#A01FA8", "#C8105A", "#C81E1E", "#0A7FA8"]
ROOTS = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
WASH = ["AMBIENT", "WALL_LEDS", "TERRACE_LEDS", "DECORATIVE_LEDS", "ENTRANCE_LEDS"]


def _grid(beats, a, b, per_beat, fallback):
    from .design import _grid as grid  # design imports this module, so import late
    return grid(beats, a, b, per_beat, fallback)


def role(section, music_map):
    """'lead': the notes are the show. 'blend': notes over the beat. 'accent': only stops and the voice."""
    if not music_map.get("expression"):
        return None
    kind = section["type"]
    if kind in ("build", "pre-chorus", "pre-drop", "drop", "chorus"):
        return "accent"
    if kind in CALM:
        return "lead"
    a, b = section["start"], section["end"]
    beats = max(1.0, (b - a) / timing.period(music_map, a))
    kicks = sum(a <= h["t"] < b and h["type"] == "kick" for h in music_map["drums"])
    return "lead" if kicks / beats < 0.3 else "blend"


def _within(items, a, b):
    return [x for x in items if a <= x["t"] < b - 40]


def _at(curve, step, t, default=0.5):
    if not curve:
        return default
    return curve[min(len(curve) - 1, max(0, int(t // step)))]


def _chunks(times, size=300):
    return [times[i:i + size] for i in range(0, len(times), size)]


def _triggers(show, sid, group, times, hold, intensity, color, fixtures):
    """A rhythm pattern that lights just `fixtures` of the group at each of `times`."""
    for part in _chunks(sorted(set(int(t) for t in times))):
        start = part[0]
        hold_ms = int(min(8000, max(50, hold)))
        show.add(start, "pattern", sid, groups=[group], pattern="pulse", dur=int(min(240000, part[-1] - start + hold_ms)),
                 hold=hold_ms, intensity=show.level(intensity), color=show.overrides.get(group, color),
                 fixtures=fixtures, times=[t - start for t in part])


def _pitch_bands(notes, bands):
    """Which of `bands` steps, low to high, each note falls in, measured against this passage's own range."""
    pitches = sorted(n["p"] for n in notes)
    low, high = pitches[int(len(pitches) * 0.05)], pitches[min(len(pitches) - 1, int(len(pitches) * 0.95))]
    span = max(7, high - low)
    return [min(bands - 1, max(0, int((n["p"] - low) * bands / (span + 1)))) for n in notes]


def bloom(show, sid, groups, notes, colors, intensity=0.9):
    """Each note washes its own colour over large surfaces and fades as the note does."""
    if not notes:
        return
    bands = _pitch_bands(notes, len(colors))
    lengths = sorted(n["d"] for n in notes)
    hold = int(min(1100, max(380, lengths[len(lengths) // 2] * 1.4)))
    for band, color in enumerate(colors):
        times = sorted({n["t"] for n, b in zip(notes, bands) if b == band})
        for part in _chunks(times):
            show.hits(sid, part, groups, intensity, hold, color)


def keyboard(show, sid, group, notes, colors, intensity=1.0, width=2):
    """Low notes in the middle of the room, high notes out towards both walls: the two sides always match.
    Long notes linger, short ones snap."""
    if not notes:
        return
    columns, bands = rig.steps(group, "col"), len(colors)
    placed = _pitch_bands(notes, bands)
    for long in (False, True):
        for band in range(bands):
            mine = [n for n, b in zip(notes, placed) if b == band and (n["d"] >= 450) == long]
            if not mine:
                continue
            first = min(columns - 1, band * columns // bands)
            last = max(first + 1, (band + width) * columns // bands)
            lengths = sorted(n["d"] for n in mine)
            hold = min(1800, max(700, lengths[len(lengths) // 2] * 1.3)) if long else min(650, max(340, lengths[len(lengths) // 2] * 1.6))
            _triggers(show, sid, group, [n["t"] for n in mine], hold, intensity, colors[band],
                      rig.fixtures(group, "col", first, last))


def keys_for(show, settings):
    if settings.get("calm_colours", "contrast") == "contrast" and settings["palette"] not in ("Monochrome",):
        return KEYS_CONTRAST
    p = show.pal
    return [p[4], p[1], p[0], p[2], p[3], p[5]]


def _chord_color(show, settings, chord):
    root = chord.rstrip("m")
    if root not in ROOTS:
        return None
    step = (ROOTS.index(root) * 7) % 12 // 2
    if settings.get("calm_colours", "contrast") == "contrast" and settings["palette"] not in ("Monochrome",):
        return CHORDS_CONTRAST[step]
    return [show.pal[i] for i in (4, 1, 0, 2, 4, 1)][step]


def voice(show, sid, notes, keys):
    """Only the spotlights follow syllables."""
    if not notes:
        return
    keyboard(show, sid, "SPOTLIGHTS", notes, keys[::2] if len(keys) >= 6 else keys, 1.0)


def held_notes(show, sid, notes, keys):
    """A long note swells the fan and the DJ booth for as long as it is held, then lets go."""
    last = -10 ** 9
    for n in notes:
        if n["d"] < 700 or n["t"] < last:
            continue
        color = keys[n["p"] % len(keys)]
        show.fade(n["t"], sid, ["FAN_LIGHTING", "DJ_BOOTH_LEDS"], 0.55 + 0.45 * n["s"], color, max(150, n["d"] * 0.45))
        show.fade(n["t"] + n["d"], sid, ["FAN_LIGHTING", "DJ_BOOTH_LEDS"], 0.14, None, 600)
        last = n["t"] + n["d"] + 600


def stops(show, sid, a, b, restore):
    """The band cuts out: so do the lights, and they come back with it. `restore` = [(groups, level)]."""
    for s in show.m["expression"]["stops"]:
        if not (a <= s["t"] < b - 200):
            continue
        show.fade(s["t"], sid, ["ALL"], 0.0, None, 60)
        back = min(b - 30, s["end"])
        for groups, level in restore:
            show.fade(back, sid, groups, level, None, 60)


def swells(show, sid, a, b, beat, color):
    """A riser inside a quiet part: the walls run faster and faster and the ceiling opens."""
    for s in show.m["expression"]["swells"]:
        start, end = max(a, s["start"]), min(b, s["end"])
        if end - start < 1500:
            continue
        times, t = [], start
        while t < end - 40:
            times.append(t)
            t += beat / (1 + 3 * (t - start) / (end - start))
        for group in ("WALL_LEDS", "TERRACE_LEDS"):
            show.pattern(sid, start, end, group, "chase", times, beat * 0.45, 1.0, color)
        show.fade(start, sid, ["MAIN_CEILING_LEDS"], 0.75, color, end - start)


def drum_touches(show, sid, a, b, hits, beat, colors):
    """The odd drum hit in a quiet part is an event of its own; a quick run of them is a fill."""
    dom, sec, acc = colors
    kicks = [h["t"] for h in hits if h["type"] == "kick"]
    snaps = [h["t"] for h in hits if h["type"] in ("snare", "clap", "tom")]
    if kicks:
        show.hits(sid, kicks, ["FLOOR_LEDS"], 0.9, min(500, beat * 0.6), dom)
    if snaps:
        show.hits(sid, snaps, ["DECORATIVE_LEDS", "TERRACE_LEDS"], 0.8, min(400, beat * 0.5), acc)
    times = sorted(h["t"] for h in hits)
    i = 0
    while i + 3 < len(times):
        if times[i + 3] - times[i] < beat * 1.1:
            j = i + 3
            while j + 1 < len(times) and times[j + 1] - times[j] < beat * 0.6:
                j += 1
            show.pattern(sid, times[i], min(b, times[j] + int(beat * 0.5)), "WALL_LEDS", "chase", times[i:j + 1], beat * 0.3, 1.0, sec)
            i = j + 1
        else:
            i += 1


def lead(show, settings, section, colors, hits):
    """A whole quiet section, played note by note."""
    m, sid, beat = show.m, section["id"], show.beat
    e = m["expression"]
    a, b = section["start"], section["end"]
    dom, sec, acc = colors
    step = e["step_ms"]
    keys = keys_for(show, settings)
    melody, vocal, bass = (_within(e[k], a, b) for k in ("melody", "vocal", "bass"))

    # darkness first: a note can only be seen against it
    for groups, level in ((["DANCE_FLOOR", "PIXEL_TUBES", "SPOTLIGHTS", "LASERS"], 0.0), (["FLOOR_LEDS"], 0.04),
                          (["MOVING_HEADS"], 0.3), (["FAN_LIGHTING", "DJ_BOOTH_LEDS"], 0.14)):
        show.fade(a, sid, groups, level, None, 350)

    # the room breathes with the loudness, and takes its colour from the chord
    chords = [c for c in m.get("harmony", {}).get("chords", []) if c["chord"] != "-" and c["confidence"] >= 0.2]
    starts = [c["start"] for c in chords]
    beats = [t for t in m["beats_ms"] if a <= t < b - 100] or [a]
    every = 4 if beat <= 60000 / 130 else 2
    last_color = None
    for t in beats[::every]:
        i = bisect.bisect_right(starts, t + beat / 2) - 1
        color = (_chord_color(show, settings, chords[i]["chord"]) if i >= 0 else None) or dom
        level = sum(_at(e["loud"], step, t + k * step) for k in range(4)) / 4
        length = beat * every * 0.9
        changed = color if color != last_color else None
        show.fade(t, sid, WASH, 0.1 + 0.34 * level ** 1.4, changed, length)
        show.fade(t, sid, ["HEATING_ELEMENTS"], 0.14 + 0.36 * level ** 1.4, changed, length)
        show.fade(t, sid, ["MAIN_CEILING_LEDS"], 0.05 + 0.25 * level ** 1.6, changed, length)
        last_color = color

    keyboard(show, sid, "PIXEL_TUBES", melody, keys, 1.0)
    voice(show, sid, vocal, keys)
    # the voice colours the walls and ceiling, the instruments the coils: two players, two parts of the room
    bloom(show, sid, ["WALL_LEDS", "TERRACE_LEDS", "MAIN_CEILING_LEDS"], vocal or melody, keys, 0.95)
    bloom(show, sid, ["HEATING_ELEMENTS", "DECORATIVE_LEDS"], melody, keys, 0.85)
    held_notes(show, sid, vocal or melody, keys)
    # Small alternating rings follow real drum attacks, never syllables.
    from .chorus import bands
    kicks = [h["t"] for h in hits if h["type"]=="kick" and a<=h["t"]<b]
    pulses = kicks if kicks else [n["t"] for n in bass] if "bass" not in settings["layers_off"] else []
    rings = bands("DANCE_FLOOR", "ring", 4)
    for k in range(2):
        if pulses[k::2]:
            _triggers(show, sid, "DANCE_FLOOR", pulses[k::2], beat*.49, .76,
                      dom if not k else sec, rings[k])
    if bass:
        show.hits(sid, [n["t"] for n in bass], ["HEATING_ELEMENTS", "FLOOR_LEDS"], 0.85, min(900, max(180, sorted(n["d"] for n in bass)[len(bass) // 2])))

    # the strongest notes reach the ceiling and turn the moving heads
    accents, last = [], -10 ** 9
    for n in melody + vocal:
        if n["s"] >= 0.75:
            accents.append(n["t"])
    accents = [t for t in sorted(accents) if t - last >= beat * 2 and (last := t) is not None]
    if accents:
        show.hits(sid, accents, ["MAIN_CEILING_LEDS", "MOVING_HEADS"], 0.95, min(900, beat * 1.5))

    # the heads travel with the phrase: slow while it is soft, wider and quicker as it grows
    bars = [x["start"] for x in m["bars"] if a - 30 <= x["start"] < b - 400] or [a]
    for k, t in enumerate(bars[::4] if beat <= 60000 / 130 else bars[::2]):
        level = _at(e["loud"], step, t + 1000)
        show.add(t, "movement", sid, pattern=["sweep", "eight", "circle"][k % 3], speed=show.speed(0.25 + 0.8 * level), range=round(0.7 + 1.1 * level, 2))

    drum_touches(show, sid, a, b, [h for h in hits if a <= h["t"] < b - 40], beat, colors)
    swells(show, sid, a, b, beat, acc)
    stops(show, sid, a, b, [(["HEATING_ELEMENTS"], 0.25), (WASH, 0.2), (["MOVING_HEADS"], 0.3), (["FAN_LIGHTING", "DJ_BOOTH_LEDS"], 0.14)])


# ---------- speeding up: the closer the music gets to something bigger, the faster the room blinks ----------
BIG = ("drop", "chorus")
# two mirrored halves of the rig that answer each other; each blinks at most every other step
SIDE_A = ["WALL_LEDS", "TERRACE_LEDS", "FLOOR_LEDS"]
SIDE_B = ["MAIN_CEILING_LEDS", "HEATING_ELEMENTS"]


def lifts(music_map):
    """(start, end) of every stretch that is heading somewhere bigger: the run-up to a drop or chorus, and risers."""
    beat = 60000 / music_map["tempo"]["bpm"]
    sections = music_map["sections"]
    out = []
    for i, s in enumerate(sections):
        beat = timing.period(music_map, s["end"])
        ahead = next((x for x in sections[i + 1:] if x["type"] != "pre-drop"), None)
        if s["type"] in (*BIG, "pre-drop", "outro") or not ahead or ahead["type"] not in BIG:
            continue
        start = s["start"] if s["type"] in ("build", "pre-chorus") else max(s["start"], s["end"] - beat * 32)
        out.append((int(start), int(s["end"])))
    for w in (music_map.get("expression") or {}).get("swells", []):
        if not any(min(b, w["end"]) - max(a, w["start"]) > (w["end"] - w["start"]) / 2 for a, b in out):
            out.append((int(w["start"]), int(w["end"])))
    return sorted(out)


def ramp(show, sid, a, b, colors, breath):
    """Every beat, then twice a beat, then sparks on top: the blinking accelerates into the release.

    A whole half of the room never flashes more than about twice a second; only the small tubes go faster."""
    beat, beats = show.beat, show.m["beats_ms"]
    end = b - beat if breath else b
    if end - a < beat * 4:
        return
    _, sec, acc = colors
    white = show.pal[5]
    edges = [a, a + (end - a) * 0.4, a + (end - a) * 0.72, end]
    step = 0
    for stage, (rate, level) in enumerate(((1, 0.6), (2, 0.8), (2, 1.0))):
        ticks = _grid(beats, edges[stage], edges[stage + 1], rate, beat)
        halves = ([], [])
        for t in ticks:
            halves[step % 2].append(t)
            step += 1
        for groups, times, color in ((SIDE_A, halves[0], acc if stage < 2 else white), (SIDE_B, halves[1], sec if stage < 2 else white)):
            if times:
                show.hits(sid, times, groups, level, beat * (0.6 if rate == 1 else 0.34), color)
        if stage:
            fine = _grid(beats, edges[stage], edges[stage + 1], 2 if stage == 1 else 4, beat)
            show.pattern(sid, fine[0] if fine else a, int(edges[stage + 1]), "PIXEL_TUBES", "random", fine, beat * (0.35 if stage == 1 else 0.2), 1.0, white)
        if stage == 2:
            show.pattern(sid, int(edges[2]), int(end), "DANCE_FLOOR", "alternate", ticks, beat * 0.4, 1.0, acc)


def rushes(show, sid, a, b, hits, colors, covered=()):
    """A quick run of drum hits (a fill or a roll) is answered hit by hit."""
    beat = show.beat
    times = sorted(h["t"] for h in hits if h["type"] in ("kick", "snare", "clap", "tom") and a <= h["t"] < b - 40)
    i = 0
    while i < len(times):
        j = i
        while j + 1 < len(times) and times[j + 1] - times[j] < beat * 0.6:
            j += 1
        run = times[i:j + 1]
        # a run that goes on for bars is the groove, not a fill
        if len(run) >= 4 and run[-1] - run[0] <= beat * 8 and not any(x <= run[0] < y for x, y in covered):
            spaced = []
            for t in run:
                if not spaced or t - spaced[-1] >= beat * 0.45:
                    spaced.append(t)
            show.hits(sid, spaced[0::2], SIDE_A, 1.0, beat * 0.34, colors[2])
            if spaced[1::2]:
                show.hits(sid, spaced[1::2], SIDE_B, 1.0, beat * 0.34, show.pal[5])
            show.pattern(sid, run[0], int(min(b, run[-1] + beat * 0.5)), "PIXEL_TUBES", "random", run, beat * 0.22, 1.0, show.pal[5])
        i = j + 1


def layers(show, sid, a, b, hits, keys, notes_taken):
    """Everything else the players do, so that no part of the music goes unanswered.

    `notes_taken`: the tubes already follow the notes here, so the melody is not doubled on the moving heads."""
    m, beat = show.m, show.beat
    e = m.get("expression") or {}
    melody, vocal, bass = (_within(e.get(k, []), a, b) for k in ("melody", "vocal", "bass"))
    crashes, last = [], -10 ** 9
    for h in hits:
        if h["type"] == "cymbal" and a - 30 <= h["t"] < b - 40 and h["t"] - last >= beat * 2:
            crashes.append(h["t"])
            last = h["t"]
    if crashes:  # a cymbal crash whitens the whole room for a moment
        show.hits(sid, crashes, ["AMBIENT", "WALL_LEDS", "TERRACE_LEDS", "DECORATIVE_LEDS", "ENTRANCE_LEDS", "MAIN_CEILING_LEDS"], 1.0, beat * 1.5, show.pal[5])
    if bass:
        lengths = sorted(n["d"] for n in bass)
        show.hits(sid, [n["t"] for n in bass], ["FAN_LIGHTING", "DECORATIVE_LEDS"], 0.9, min(700, max(160, lengths[len(lengths) // 2])))
    if melody and not notes_taken:
        keyboard(show, sid, "MOVING_HEADS", melody, keys[::2], 1.0)
    strong, last = [], -10 ** 9
    for n in vocal:
        if n["s"] >= 0.6 and n["t"] - last >= beat * 0.9:
            strong.append(n)
            last = n["t"]
    if strong and not notes_taken:
        bloom(show, sid, ["ENTRANCE_LEDS", "AMBIENT"], strong, keys, 0.9)
