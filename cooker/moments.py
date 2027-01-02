"""The big moments of a show: fire through a whole chorus, confetti, sparks, the full-screen strobe, fog, the mirror ball.

They are planned from the whole song, not phrase by phrase, so that every machine in the club gets its turn and the
strongest ones stay rare. The app lists them as suggestions, and each one can be switched off on its own."""

from .timing import period

CHORUS = ("chorus", "drop")
QUIET = ("intro", "breakdown", "bridge")
FIRE_CYCLE = [("flame_burst", "ALTERNATING FLAMES"), ("fire", "columns"), ("flame_burst", "LEFT TO RIGHT"), ("fire", "jets"),
              ("flame_burst", "DOUBLE BURST"), ("fire", "rings"), ("flame_burst", "RIGHT TO LEFT"), ("fire", "jets"),
              ("flame_burst", "SINGLE BURST"), ("fire", "columns")]
# which switch on the Effects page each kind of moment belongs to
SWITCH = {"fire": "flames", "confetti": "confetti", "sparks": "sparks", "co2": "co2", "screen_strobe": "screen_strobe",
          "fog": "fog", "mirrorball": "mirror", "rainbow": "lasers"}
# the colour each effect has by itself, for the list in the app
USUAL = {"fire": "#FFB030", "confetti": "multi", "sparks": "#FFF2C0", "co2": "#E8F4FF", "screen_strobe": "#FFFFFF", "fog": "#CFC6C4",
         "mirrorball": "#CDD6E6", "rainbow": "rainbow"}
COLOUR_SETTING = {"fire": "fire_colour", "confetti": "confetti_colour", "screen_strobe": "strobe_colour", "mirrorball": "ball_colour"}

TITLES = {"fire": "Fire through the whole chorus", "confetti": "Confetti", "sparks": "Spark fountains", "co2": "CO2 jets",
          "screen_strobe": "Full-screen strobe", "fog": "Thick floor fog", "mirrorball": "Mirror ball",
          "rainbow": "Rainbow lasers"}


def _trusted(section, settings):
    """Flames, confetti and strobes only go where the part is really what it says."""
    return section["user"] or section["confidence"] >= settings["high_confidence"]


def blocks(m, settings):
    """Choruses and drops that follow each other count as one stretch."""
    out = []
    for s in m["sections"]:
        if s["type"] not in CHORUS or not _trusted(s, settings):
            continue
        if out and s["start"] - out[-1]["end"] < 100:
            out[-1]["end"] = s["end"]
        else:
            after_build = any(p["type"] in ("build", "pre-chorus", "pre-drop") and abs(p["end"] - s["start"]) < 100 for p in m["sections"])
            out.append({"start": s["start"], "end": s["end"], "after_build": after_build})
    return out


def fire_blocks(count):
    """Which choruses burn all the way through: the last one and every second one before it."""
    return set(range(count - 1, -1, -2))


def _section_at(m, t):
    return next((s for s in m["sections"] if s["start"] <= t < s["end"]), m["sections"][-1])


def _big_moments(m, found, burning, inside, moment, bar, beat):
    final = found[-1]
    for i, block in enumerate(found):
        a, b = block["start"], block["end"]
        name = "final chorus" if block is final else f"chorus {i + 1}"
        if i in burning:
            starts = inside(block)
            step = 2 if len(starts) >= 6 else 1
            events = [{"t": a, "type": "flame_burst", "value": "FULL STAGE IGNITION"}] if block is final else []
            for k, t in enumerate(starts[step::step]):
                kind, value = FIRE_CYCLE[(k + i * 3) % len(FIRE_CYCLE)]
                events.append({"t": t, "type": kind, "value": value})
            if events:
                moment("fire", a, b, f"{name} keeps burning: a different flame or fire effect every {'two bars' if step == 2 else 'bar'}", events)
        else:
            events = [{"t": t, "type": "sparks", "dur": 3000} for t in inside(block)[::8]] or [{"t": a, "type": "sparks", "dur": 3000}]
            moment("sparks", a, b, f"{name} has no long fire, so it gets spark fountains", events)
        for t in [a] + inside(block, 8)[::8]:
            moment("co2", t, t + 1200, f"a burst of CO2 on {name}", [{"t": t, "type": "co2"}])
    # confetti: the last chorus twice, the first one once
    moment("confetti", final["start"], final["start"] + 4000, "the final chorus starts", [{"t": final["start"], "type": "confetti"}])
    middle = inside(final, 0)
    if len(middle) >= 8:
        t = middle[len(middle) // 2]
        moment("confetti", t, t + 4000, "second shot halfway through the final chorus", [{"t": t, "type": "confetti"}])
    else:
        t = max(final["start"] + 6000, final["end"] - bar * 2)
        if t < final["end"]:
            moment("confetti", t, t + 4000, "second shot as the final chorus ends", [{"t": t, "type": "confetti"}])
    early = next((x for x in found[:-1] if x["after_build"]), found[0] if len(found) > 1 else None)
    if early:
        moment("confetti", early["start"], early["start"] + 4000, "the first big release", [{"t": early["start"], "type": "confetti"}])
    if burning >= set(range(len(found))) and len(middle) >= 8:  # every chorus burns: the sparks still need one place
        moment("sparks", middle[4], middle[4] + 3000, "spark fountains inside the final chorus", [{"t": middle[4], "type": "sparks", "dur": 3000}])
    elif burning >= set(range(len(found))):
        moment("sparks", final["start"], final["start"] + 3000, "spark fountains with the final chorus", [{"t": final["start"], "type": "sparks", "dur": 3000}])

    # full-screen strobe: a few times a song at most, on the beat, never above three flashes a second
    wanted = [(final["start"], "the final chorus hits")]
    wanted += [(x["start"], "the drop after a build-up") for x in found[:-1] if x["after_build"]]
    wanted += [(x["start"], "a chorus hits") for x in found[:-1]]
    taken = []
    for t, why in wanted:
        if len(taken) < 3 and all(abs(t - other) >= 30000 for other in taken):
            beat = period(m, t)
            rate = 1000 / beat
            while rate < 1:
                rate *= 2
            while rate > 3:
                rate /= 2
            rate = round(rate, 2)
            length = int(min(2600, max(1400, beat * 4)))
            taken.append(t)
            moment("screen_strobe", t, t + length, why, [{"t": t, "type": "screen_strobe", "dur": length, "rate": rate}])


def plan(m, settings):
    """Every suggested moment, in time order. Each carries the events it would add."""
    beat = 60000 / m["tempo"]["bpm"]
    bar = beat * 4
    bars = [x["start"] for x in m["bars"]]
    found = blocks(m, settings)
    if not found:  # no chorus recognised: the strongest later part we are sure of stands in for one
        later = [s for s in m["sections"] if s["start"] > 8000 and s["type"] not in ("outro", "intro") + QUIET and _trusted(s, settings)]
        if later:
            peak = max(later, key=lambda s: s.get("energy", 0))
            found = [{"start": peak["start"], "end": peak["end"], "after_build": False}]
    burning = fire_blocks(len(found))
    final = found[-1] if found else None
    out = []

    def moment(kind, t, end, why, events):
        t = int(round(t))
        sid = _section_at(m, t)["id"]
        out.append({"id": f"{kind}@{round(t / 1000)}", "kind": kind, "t": t, "end": int(round(end)), "section": sid, "title": TITLES[kind],
                    "why": why, "switch": SWITCH[kind],
                    "events": [{**e, "t": int(round(e["t"])), "section": _section_at(m, e["t"])["id"]} for e in events]})

    def inside(block, first=0):
        bar = period(m, block["start"]) * m["tempo"].get("beats_per_bar", 4)
        return [t for t in bars if block["start"] + first * bar - 60 <= t < block["end"] - bar * 0.5]

    if found:
        _big_moments(m, found, burning, inside, moment, bar, beat)

    # the beams in every colour: design._style_lasers does it, here it can be seen and switched off
    trusted = blocks(m, settings)
    if trusted and settings.get("laser_colours", "auto") == "auto" and not _section_at(m, trusted[-1]["start"]).get("lasers"):
        moment("rainbow", trusted[-1]["start"], trusted[-1]["end"], "the last chorus opens and closes in every colour", [])

    # thick fog where the light can play in it
    foggy = [(s["start"], s["end"], s["type"]) for s in m["sections"] if s["type"] in QUIET]
    if final:
        foggy.append((final["start"], final["end"], "final chorus"))
    merged = []
    for a, b, what in sorted(foggy):
        if merged and a - merged[-1][1] < 100:
            merged[-1][1] = max(b, merged[-1][1])
        else:
            merged.append([a, b, what])
    for a, b, what in merged:
        events = [{"t": a, "type": "fog", "value": 1.0 if what in ("bridge", "final chorus") else 0.85}]
        if b < m["track"]["duration_ms"] - 1000:
            events.append({"t": b, "type": "fog", "value": 0})
        moment("fog", a, b, f"the floor fills up for the {what}", events)

    # mirror ball over the quiet parts
    calm = [s for s in m["sections"] if s["type"] in ("breakdown", "bridge")]
    if not calm:
        verses = [s for s in m["sections"] if s["type"] in ("verse", "main") and s["start"] > (found[0]["start"] if found else 0)]
        calm = [max(verses, key=lambda s: s["end"] - s["start"])] if verses else m["sections"][:1]
    for s in calm:
        moment("mirrorball", s["start"], s["end"], f"slow sparkle over the {s['type']}",
               [{"t": s["start"], "type": "mirrorball", "value": 0.8}, {"t": s["end"] - 100, "type": "mirrorball", "value": 0}])
    return sorted(out, key=lambda x: (x["t"], x["kind"]))


def rainbow_allowed(final, settings):
    return settings.get("moments", {}).get(f"rainbow@{round(int(round(final['start'])) / 1000)}", True)


def colour(moment, settings, main):
    """What the moment looks like: "#RRGGBB", "multi" or "rainbow". `main` is the song's main colour."""
    kind = moment["kind"]
    chosen = settings.get("moment_colours", {}).get(moment["id"]) if kind in COLOUR_SETTING else None
    chosen = chosen or settings.get(COLOUR_SETTING.get(kind), "usual")
    return USUAL[kind] if chosen in ("usual", "multi") else main if chosen == "song" else chosen


def enabled(moment, settings):
    if moment["kind"] == "mirrorball" and not settings.get("auto_mirror", True):
        return False
    return bool(settings["fx"].get(moment["switch"])) and settings.get("moments", {}).get(moment["id"], True)


def apply(events, m, settings, only=None):
    """Add the switched-on moments to the composed events, and keep the fire for where it belongs."""
    openings = [x["start"] for x in blocks(m, settings)]
    # a flame in every other phrase made fire ordinary: outside the moments it only marks a chorus starting
    events = [e for e in events if e["type"] != "flame_burst" or any(-60 <= e["t"] - t <= 1500 for t in openings)]
    end = m["track"]["duration_ms"] - 20
    for moment in plan(m, settings):
        if not enabled(moment, settings):
            continue
        own = settings.get("moment_colours", {}).get(moment["id"]) if moment["kind"] in COLOUR_SETTING else None
        for e in moment["events"]:
            if e["t"] >= end or (only is not None and e["section"] not in only):
                continue
            if e.get("value") == "FULL STAGE IGNITION":  # it replaces whatever smaller burst was planned for that hit
                events = [o for o in events if not (o["type"] == "flame_burst" and abs(o["t"] - e["t"]) < 2300)]
            gap = {"co2": 2000, "sparks": 3000, "confetti": 3000, "flame_burst": 2300, "fire": 500}.get(e["type"])
            if gap and any(o["type"] == e["type"] and abs(o["t"] - e["t"]) < gap for o in events):
                continue
            events.append({**e, "color": own} if own else dict(e))
    return events
