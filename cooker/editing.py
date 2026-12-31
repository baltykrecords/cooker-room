"""What the editor shares between the desktop window and the web version: names, limits and small pure helpers.

Nothing here needs Qt, so the server can import it."""
import math
import re

from . import design, quality, rig


def compose(music_map, settings, only=None):
    events = design.generate(music_map, settings, only)
    if settings["quality_pass"] and only is None and settings["mode"] != "manual":
        improved, _ = quality.improve(events, music_map, settings)
        if design.fits(improved):
            events = improved
    return events


# ---------- events ----------
TEMPLATES = {
    "pattern": dict(groups=["DANCE_FLOOR"], pattern="center_out", dur=8000, step=500, hold=450, intensity=0.8),
    "pulse": dict(groups=["SPOTLIGHTS"], dur=800, intensity=0.9), "fade": dict(groups=["HEATING_ELEMENTS"], color="#FF6A00", dur=4000, intensity=0.7),
    "set_color": dict(groups=["HEATING_ELEMENTS"], color="#FF6A00"), "set_intensity": dict(groups=["HEATING_ELEMENTS"], intensity=0.5),
    "flash": dict(groups=["MOVING_HEADS"], color="#FFE8CC", dur=150, intensity=1.0), "strobe": dict(groups=["STROBES"], dur=1000, rate=2.0, intensity=0.6),
    "effect": dict(groups=["PIXEL_TUBES"], effect="wave", speed=1.0), "movement": dict(pattern="sweep", speed=0.5, range=1.0),
    "lasers": dict(value="fan"), "mirrorball": dict(value=1.0), "smoke": dict(value=2), "fan_speed": dict(value="HIGH"),
    "flame_burst": dict(value="DOUBLE BURST"), "co2": {}, "sparks": dict(dur=3000), "confetti": {},
    "fire": dict(value="columns"), "fog": dict(value=1.0), "screen_strobe": dict(dur=2000, rate=2.5),
}
FX_NAMES = {"smoke": "Smoke", "fog": "Floor fog", "co2": "CO2 jets", "flames": "Flames and stage fire", "sparks": "Spark fountains",
            "confetti": "Confetti", "strobes": "Strobe lamps", "screen_strobe": "Full-screen strobe", "blinders": "Blinders", "lasers": "Lasers",
            "mirror": "Mirror ball"}
FX_TYPES = {"smoke": ("smoke",), "fog": ("fog",), "co2": ("co2",), "flames": ("flame_burst", "fire"), "sparks": ("sparks",),
            "confetti": ("confetti",), "strobes": ("strobe",), "screen_strobe": ("screen_strobe",), "lasers": ("lasers",), "mirror": ("mirrorball",)}
FLASH_WARNING = ("<b>Photosensitivity warning.</b> Strobes and flashing lights can trigger seizures. If you use them, "
                 "warn visitors before they see the show and let them turn flashing down. Flashes stay at 3 a second or fewer, "
                 "but that does not make them safe for everyone.")


def signature(e):
    return f"{e['type']}|{e['t']}|{','.join(e.get('groups') or [])}"


def parse_list(text, maximum):
    out = set()
    for part in text.split(","):
        a, _, b = part.strip().partition("-")
        if a.isdigit():
            out.update(range(int(a), min(maximum, int(b) if b.isdigit() else int(a)) + 1))
    return sorted(x for x in out if x >= 1)


# ---------- time ----------
def fmt(ms):
    ms = max(0, int(round(ms)))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d}.{ms % 1000:03d}"


def parse_time(text):
    """'00:01:23.450', '1:23.45' or plain seconds -> milliseconds, or None."""
    parts = str(text).strip().replace(",", ".").split(":")
    if not 1 <= len(parts) <= 3 or not all(re.fullmatch(r"\d+(\.\d*)?", p) for p in parts):
        return None
    total = 0.0
    for p in parts:
        total = total * 60 + float(p)
    return int(round(total * 1000))


# ---------- timeline ----------
LANE_ORDER = ["kick", "snare", "hats", "bass", "vocals", "piano", "synth", "pads", "lead", "guitar", "strings", "ambient"]
LANE_NAMES = {"kick": "Kick", "snare": "Snare / clap", "hats": "Hi-hats", "bass": "Bass", "vocals": "Vocals", "piano": "Piano", "synth": "Synth",
              "pads": "Sustained (pad)", "lead": "Melodic (lead)", "guitar": "Guitar", "strings": "Strings", "ambient": "Ambient", "harmony": "Chords"}
LANE_COLORS = {"kick": "#ff9c32", "snare": "#f4e6d0", "hats": "#8fb8c8", "bass": "#c2410c", "vocals": "#e8a0ff", "piano": "#ffd36a",
               "synth": "#59d0b0", "pads": "#7aa0e0", "lead": "#ff6f91", "guitar": "#c9a227", "strings": "#b98a5a", "ambient": "#8888a0"}
LIGHT_LANES = ["Atmosphere", "Floor", "Booth, ceiling", "Movers, spots", "Pixel tubes", "Lasers", "Effects"]
SECTION_COLORS = {"intro": "#3a2a44", "build": "#6e5316", "pre-drop": "#2a1a12", "drop": "#8c2015", "main": "#6b3514", "verse": "#5a2a1c",
                  "pre-chorus": "#86562a", "chorus": "#97401a", "breakdown": "#1d4450", "bridge": "#3f2c52", "interlude": "#2c3a3a", "transition": "#444444", "outro": "#2e2e36"}
EFFECT_TYPES = {"strobe", "screen_strobe", "flame_burst", "fire", "fog", "co2", "sparks", "confetti", "smoke", "fan_speed", "mirrorball", "flash"}
SNAPS = ["Off", "Beat", "Downbeat / bar", "Eighth", "Sixteenth"]

# ---------- progress ----------
# id, what the user reads, stage names reported by the analysis, share of the whole job (from timing runs)
STEPS = [("read", "Reading the audio", ("Reading audio",), 0.02),
         ("separate", "Separating vocals, piano, drums and bass", ("Separating", "Isolating"), 0.38),
         ("beats", "Finding beats and bars", ("Finding beats",), 0.24),
         ("instruments", "Recognizing instruments", ("Recognising instruments",), 0.28),
         ("structure", "Working out the song's structure", ("Drums", "Bass", "Vocals", "Melody", "Instruments and chords", "Structure"), 0.05),
         ("design", "Designing the light show", ("Designing",), 0.03)]


def duration_words(seconds):
    seconds = int(round(seconds))
    return f"{seconds} s" if seconds < 60 else f"{seconds // 60} min {seconds % 60:02d} s"


class Progress:
    """Turns the stage reports into one percentage that only moves forward."""

    def __init__(self):
        self.step, self.value, self.inside = 0, 0.0, 0.0

    def update(self, stage, fraction):
        for i, (key, _label, names, _share) in enumerate(STEPS):
            if stage.startswith(names):
                break
        else:
            return
        if key == "instruments":  # two models run one after the other
            fraction = 0.5 + fraction / 2 if "MSD" in stage else fraction / 2 if "MTT" in stage else 0
        elif key == "structure":
            fraction = max(0.0, min(1.0, (fraction - 0.1) / 0.75))
        if i < self.step:
            return
        self.step, self.inside = i, max(0.0, min(1.0, fraction))
        done = sum(s[3] for s in STEPS[:i]) + STEPS[i][3] * self.inside
        self.value = max(self.value, min(0.995, done))


# ---------- show quality ----------
QUALITY_LABELS = {"groups_active_average": "Fixture groups lit, on average", "brightness_average": "Room fullness (0-1)", "brightness_variation": "Contrast over time",
                  "composition_changes_per_minute": "Composition changes per minute", "longest_static_s": "Longest unchanged stretch (s)", "empty_seconds": "Seconds with the room nearly empty",
                  "laser_conflicts": "Simultaneous laser cues", "drop_contrast": "Opening accent vs previous four beats (ratio)", "repeated_phrases": "Phrases identical to the one before", "groups_used": "Fixture groups used",
                  "colours_outside_palette": "Colours outside the palette", "flashes_per_minute": "Flashes per minute", "major_effects": "Major effects"}

# what each of the six palette colours is used for
PALETTE_SLOTS = (("Main", "floor, heating coils, walls"), ("Second", "ceiling, moving heads, tubes"), ("Accent", "DJ booth, hits, lasers"),
                 ("Highlight", "fills and vocal touches"), ("Deep", "dark base in quiet parts"), ("Flash", "flashes and sparks"))


# ---------- preview ----------
def _layout():
    """Every light as the top view draws it: position, size and the ranks the patterns move by."""
    f = {g: [] for g in design.GROUPS}

    def add(g, x, z, **extra):
        f[g].append(dict(x=x, z=z, **extra))

    sizes = {"DANCE_FLOOR": dict(w=5, h=5)}
    for g, points in rig.POINTS.items():  # as read from the club
        for x, z in points:
            add(g, x, z, **sizes.get(g, {}))
    for k in range(8):
        a = k * math.pi / 4 + math.pi / 8
        add("HEATING_ELEMENTS", math.cos(a) * 16, math.sin(a) * 16, ang=a, len=12)
        add("DJ_BOOTH_LEDS", math.cos(a) * 12.5, -57 + math.sin(a) * 4.5, ang=a + math.pi / 2, len=5)
        add("FLOOR_LEDS", math.cos(a - math.pi / 8) * 19, math.sin(a - math.pi / 8) * 19, ang=a + 3 * math.pi / 8, len=9)
    for x, z in ((3, 0), (9, 6), (6, 9), (15, 12), (12, 15), (15, 0)):  # the short bars in the seams between the tiles
        for sx, sz in {(x, z), (-x, z), (x, -z), (-x, -z), (z, x), (-z, x), (z, -x), (-z, -x)} if z == 0 else {(x, z), (-x, z), (x, -z), (-x, -z)}:
            add("FLOOR_LEDS", sx, sz, ang=math.pi / 2 if abs(sx) > abs(sz) else 0, len=3.5)
    for z in (-55, -43, 43, 52):
        for x in (-30, -8, 8, 30):
            add("HEATING_ELEMENTS", x, z, ang=0, len=11)
    for k in range(-3, 4):
        add("MAIN_CEILING_LEDS", k * 9, -35, w=8, h=1), add("MAIN_CEILING_LEDS", k * 9, 35, w=8, h=1)
    for z in range(-45, 46, 10):
        add("WALL_LEDS", -63, z, w=1, h=6), add("WALL_LEDS", 63, z, w=1, h=6)
        add("TERRACE_LEDS", -44.6, z, w=1, h=9), add("TERRACE_LEDS", 44.6, z, w=1, h=9)
    for k in range(24):
        add("FAN_LIGHTING", math.cos(k * math.pi / 12) * 13, -70 + math.sin(k * math.pi / 12) * 4, w=2, h=1.4)
    for x in (-52, -30, 30, 52):
        add("DECORATIVE_LEDS", x, -62, w=4, h=1)
    for x in (-50, -44, -38):
        add("ENTRANCE_LEDS", x, 70, w=4, h=2)
    for z in (-10, 8, 26):
        add("COOLING_ZONE_LEDS", -74, z, w=2, h=8)
    for group, items in f.items():
        for item, ranks in zip(items, rig.units([(p["x"], p["z"]) for p in items])):
            item.update(ranks)
    return f


FIXTURES = _layout()
