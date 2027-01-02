"""One open editor: the state the desktop window keeps, and the same operations on it.

Each method follows the method of the same job in cooker/ui/main.py. The browser only draws the result, so the two
versions make the same show from the same clicks (tests/test_web_parity.py checks that)."""
import copy
import json
import threading

import numpy as np

from .. import chorus, design, instruments, moments, palettes, pipeline, preset, quality, stagefx, structure, timing
from ..editing import (FX_TYPES, LANE_NAMES, QUALITY_LABELS, TEMPLATES, compose, duration_words, fmt, parse_list, signature)

PALETTE_LOCK = threading.Lock()  # the palettes are shared by everyone who uses this server


class Refused(ValueError):
    """A request the editor cannot carry out; the message is shown to the user."""


def number(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value != value:
        raise Refused("A number is expected.")
    return min(hi, max(lo, value))


def one_of(value, choices):
    if value not in choices:
        raise Refused("That choice does not exist.")
    return value


def colour(value):
    if not isinstance(value, str) or len(value) != 7 or value[0] != "#" or any(c not in "0123456789abcdefABCDEF" for c in value[1:]):
        raise Refused("A colour must look like #FF6A00.")
    return value.upper()


def beat_grid_fits(beats, seconds):
    return (isinstance(beats, list) and 2 <= len(beats) <= 4000
            and all(isinstance(t, (int, float)) and not isinstance(t, bool) and 0 <= t <= seconds for t in beats)
            and all(b - a >= 0.15 for a, b in zip(beats, beats[1:])))


# the settings a control can change directly, with what it may hold
SETTING_CHECKS = {
    "mode": lambda v: one_of(v, ("automatic", "professional", "manual")),
    "density": lambda v: one_of(v, design.DENSITY), "energy": lambda v: one_of(v, design.ENERGY),
    "chorus_look": lambda v: one_of(v, ("auto", *chorus.LOOKS)), "laser_colours": lambda v: one_of(v, design.LASER_COLOURS),
    "confetti_colour": lambda v: v if v in design.CONFETTI_COLOURS else colour(v),
    **{key: lambda v: v if v in design.TINT_COLOURS else colour(v) for key in design.TINTS},
    "intensity": lambda v: number(v, 0.4, 1.3), "movement": lambda v: number(v, 0.4, 1.8), "fade": lambda v: number(v, 0.25, 3),
    "variation": lambda v: number(v, 0, 1), "max_major": lambda v: int(number(v, 1, 3)),
    "high_confidence": lambda v: number(v, 0.2, 0.9), "low_confidence": lambda v: number(v, 0.2, 0.9),
    "blackout": bool, "flashes": bool, "follow": bool, "rush": bool, "quality_pass": bool, "studio_fx": bool, "auto_mirror": bool, "journey": bool,
    "calm_colours": lambda v: one_of(v, ("contrast", "palette")),
    "layers_off": lambda v: sorted({one_of(n, instruments.LAYERS) for n in v}),
}
SENSITIVITIES = ("drum_sensitivity", "bass_sensitivity", "vocal_sensitivity", "melody_sensitivity", "section_sensitivity",
                 "build_sensitivity", "drop_sensitivity")


class Editor:
    def __init__(self):
        self.map, self.signals, self.wave = None, None, None
        self.events, self.removed, self.history = [], set(), []
        self.settings = copy.deepcopy(design.DEFAULTS)
        self.settings["custom_palettes"] = palettes.load()
        self.analysis_settings = dict(pipeline.DEFAULTS)
        self.corrections = {}
        self.next_id, self.dirty = 1, False
        self.rows, self.map_text, self.uncertain = [], "", []
        self.grid_flags, self.preview_beats = [], []
        self.chorus_info = "Open a track to see what its choruses get."
        self.rev = 0
        self.deselect = False  # the desktop drops the selection when it generates again or undoes
        self.lock = threading.RLock()

    # ---------- after a change ----------
    def changed(self):
        self.events.sort(key=lambda e: e["t"])
        if self.map:
            self.rows = moments.plan(self.map, self.settings)

    def show_chorus_info(self):
        if not self.map:
            self.chorus_info = "Open a track to see what its choruses get."
            return
        design.tune(self.map, self.settings)
        main, answer = chorus.choose(self.map, self.settings, design.track_power(self.map))
        short = lambda key: chorus.LOOKS[key]["name"].split(":")[0]
        self.chorus_info = f"Main motif: {short(main)}. Response: {short(answer)}. Colours: {design.palette_name(self.settings)}."

    def map_changed(self):
        m = self.map
        if not m:
            return
        self.show_chorus_info()
        self.rows = moments.plan(m, self.settings)
        t = m["tempo"]
        counts = {}
        for h in m["drums"]:
            counts[h["type"]] = counts.get(h["type"], 0) + 1
        self.map_text = "\n".join([
            f"Track: {m['track']['name']}  ({fmt(m['track']['duration_ms'])})",
            f"Tempo: {t['bpm']} BPM, confidence {t['confidence']}, {'variable' if t['variable'] else 'steady'} (half {t['half']}, double {t['double']})",
            f"Bars of {t['beats_per_bar']}, rhythm {t['feel']}, syncopation {t['syncopation']}",
            f"Key estimate: {m['harmony']['key']} (confidence {m['harmony']['key_confidence']})",
            f"Probable percussion: {', '.join(f'{v} {k.replace(chr(95), chr(32))}' for k, v in sorted(counts.items()))}",
            f"Vocal regions: {len(m['vocals'])}" + ("" if m["analysis"]["separated_stems"] else " (needs stem separation)"),
            f"Bass: {sum(e['type'] == 'dropout' for e in m['bass']['events'])} dropouts, {sum(e['type'] == 'return' for e in m['bass']['events'])} returns, "
            f"{sum(e['type'] == 'note_change' for e in m['bass']['events'])} note changes",
            f"Models ({m['analysis']['mode']} mode): {', '.join(m['analysis']['models']) or 'none'}",
            f"Chords (estimate): {' '.join(c['chord'] for c in m['harmony'].get('chords', [])[:24])}",
            "",
            "Arrangement:",
            *[f"  {fmt(a['start'])[3:8]}-{fmt(a['end'])[3:8]}  {', '.join(LANE_NAMES[n] for n in a['playing']) or 'nothing recognised'}" for a in m.get("arrangement", [])],
        ])
        self.grid_flags = list(timing.review(m))
        self.map_text += (f"\nGrid: {len(t['filtered_ms']) if 'filtered_ms' in t else 0} double detections filtered. "
                          f"{len(self.grid_flags)} intervals to review (amber markers).")
        low = self.settings["high_confidence"]
        doubtful = [(s["start"], f"section '{s['name']}'", s["confidence"]) for s in m["sections"] if not s["user"] and s["confidence"] < low]
        doubtful += [(v["start"], "vocal", v["confidence"]) for v in m["vocals"] if v["confidence"] < low]
        doubtful += [(h["t"], h["type"].replace("_", " "), h["confidence"]) for h in m["drums"] if h["confidence"] < self.settings["low_confidence"]]
        self.uncertain = [[t_ms, f"{fmt(t_ms)}   Check beat spacing"] for t_ms in self.grid_flags[:50]]
        self.uncertain += [[t_ms, f"{fmt(t_ms)}   {what}   {int(conf * 100)}%"] for t_ms, what, conf in sorted(doubtful)[:300]]

    # ---------- show ----------
    def rebuild(self, only=None):
        """Generate again. Your own and changed events always stay."""
        if not self.map:
            return
        kept = [e for e in self.events if e.get("manual") or e.get("locked") or (only is not None and e.get("section") not in only)]
        taken = {signature(e) for e in kept}
        generated = compose(self.map, self.settings, only)
        fresh = [e for e in generated if signature(e) not in self.removed and signature(e) not in taken]
        for e in fresh:
            e["id"], self.next_id = self.next_id, self.next_id + 1
        self.events = sorted(kept + fresh, key=lambda e: e["t"])
        self.deselect = True

    def auto_rebuild(self):
        if self.map and self.settings["mode"] != "manual":
            self.rebuild()
        self.changed()

    def rebuild_all(self):
        self.snapshot()
        self.rebuild()
        self.changed()

    # ---------- history ----------
    def snapshot(self):
        if self.map:
            self.dirty = True
        self.history.append(copy.deepcopy((self.events, self.map["sections"] if self.map else [], self.removed, self.settings)))
        del self.history[:-40]

    def undo(self):
        if not self.history:
            return
        self.events, sections, self.removed, self.settings = self.history.pop()
        self.deselect = True
        if self.map and sections:
            self.map["sections"] = sections
        self.changed()
        self.map_changed()

    # ---------- settings ----------
    def set_setting(self, key, value):
        if key == "palette":
            value = one_of(value, (design.AUTO, *design.PALETTES, *self.settings["custom_palettes"]))
        elif key == "variation_seed":
            value = int(number(value, 0, 10 ** 9))
        else:
            if key not in SETTING_CHECKS:
                raise Refused("Unknown setting.")
            value = SETTING_CHECKS[key](value)
        if self.settings.get(key) == value:
            return
        self.snapshot()
        self.settings[key] = value
        if key == "mode" and value == "manual":
            self.events = [e for e in self.events if e.get("manual")]
            self.rebuild()
            self.changed()
            return
        self.auto_rebuild()
        if key in ("palette", "variation_seed", "chorus_look", "journey"):
            self.map_changed()

    def set_mapping(self, part, group):
        one_of(part, design.MAPPING), one_of(group, design.GROUPS)
        if part == "vocals" and group in ("DANCE_FLOOR", "FLOOR_LEDS"):
            raise Refused("The voice does not drive the floor.")
        self.settings["mapping"] = {**self.settings["mapping"], part: group}
        self.auto_rebuild()

    def set_strobe(self, key, value):
        if key == "group":
            value = one_of(value, ("STROBES", "MOVING_HEADS", "BLINDERS", "SPOTLIGHTS"))
        else:
            lo, hi = {"rate": (1, 3), "duration": (0.1, 3), "intensity": (0.05, 1)}[one_of(key, ("rate", "duration", "intensity"))]
            value = number(value, lo, hi)
        self.settings["strobe"] = {**self.settings["strobe"], key: value}
        self.auto_rebuild()

    def set_effect(self, key, value):
        one_of(key, self.settings["fx"])
        self.snapshot()
        self.settings["fx"][key] = bool(value)
        if not value:  # off means off: remove it everywhere, including your own events
            self.events = [e for e in self.events if e["type"] not in FX_TYPES.get(key, ()) and not (key == "blinders" and e.get("groups") == ["BLINDERS"])]
        self.auto_rebuild()

    def set_group_color(self, group, color=None):
        one_of(group, design.GROUPS)
        self.snapshot()
        if color:
            self.settings["group_colors"][group] = colour(color)
        else:
            self.settings["group_colors"].pop(group, None)
        self.auto_rebuild()

    def set_part_palette(self, part, name):
        one_of(part, design.PARTS)
        chosen = dict(self.settings["part_palettes"])
        chosen.pop(part, None)
        if name:
            chosen[part] = one_of(name, (design.SONG, *design.PALETTES, *self.settings["custom_palettes"]))
        if self.settings["part_palettes"] == chosen:
            return
        self.snapshot()
        self.settings["part_palettes"] = chosen
        self.auto_rebuild()
        self.map_changed()

    def set_analysis_setting(self, key, value):
        checks = {"device": lambda v: one_of(v, ("auto", "cpu", "gpu")), "analysis_mode": lambda v: one_of(v, ("fast", "balanced", "detailed")),
                  "use_stems": bool, "low_memory": bool}
        if key not in checks:
            raise Refused("Unknown setting.")
        self.analysis_settings[key] = checks[key](value)

    # ---------- palettes ----------
    def _palettes_changed(self, added=None, removed=()):
        """Keep the palettes for next time. Only this change is written, so two people do not undo each other."""
        with PALETTE_LOCK:
            shared = palettes.load()
            for name in removed:
                shared.pop(name, None)
            shared.update(added or {})
            saved = palettes.save(shared)
        self.auto_rebuild()
        self.map_changed()
        return None if saved else "The palette could not be saved for next time; it is kept in this project."

    def _palette_name_free(self, name, keep=None):
        name = str(name).strip()[:40]
        if not name:
            raise Refused("Give the palette a name.")
        if name in design.PALETTES or name == design.SONG or name == design.AUTO or (name in self.settings["custom_palettes"] and name != keep):
            raise Refused("A palette with this name already exists. Choose another name.")
        return name

    def _replace_palette(self, old, name, colors):
        """Store `colors` under `name`; if it was `old` before, everything that used `old` follows the new name."""
        o = self.settings
        kept = {n: c for n, c in o["custom_palettes"].items() if n != old}
        o["custom_palettes"] = {**kept, name: list(colors)}
        o["palette"] = name
        if old and old != name:
            o["part_palettes"] = {p: name if n == old else n for p, n in o["part_palettes"].items()}
            for s in self.map["sections"] if self.map else []:
                if s.get("palette") == old:
                    s["palette"] = name
        return self._palettes_changed({name: list(colors)}, [old] if old and old != name else [])

    def _colors(self, colors):
        if not isinstance(colors, list) or len(colors) != 6:
            raise Refused("A palette has six colours.")
        return [colour(c) for c in colors]

    def new_palette(self, name, colors):
        name, colors = self._palette_name_free(name), self._colors(colors)
        self.snapshot()
        return self._replace_palette(None, name, colors)

    def edit_current_palette(self, name, colors):
        old = design.palette_name(self.settings)
        mine = old in self.settings["custom_palettes"]
        name, colors = self._palette_name_free(name, old if mine else None), self._colors(colors)
        self.snapshot()
        return self._replace_palette(old if mine else None, name, colors)

    def edit_palette(self, index, color):
        """One colour of the song's palette. A built-in palette is copied first, so it stays as it was."""
        old = design.palette_name(self.settings)
        mine = old in self.settings["custom_palettes"]
        colors = list(design.palette(self.settings))
        colors[int(number(index, 0, 5))] = colour(color)
        self.snapshot()
        return self._replace_palette(old if mine else None, old if mine else f"{old} (mine)", colors)

    def delete_palette(self):
        o = self.settings
        name = o["palette"]
        if name not in o["custom_palettes"]:
            return None
        self.snapshot()
        o["custom_palettes"] = {n: c for n, c in o["custom_palettes"].items() if n != name}
        o["part_palettes"] = {p: n for p, n in o["part_palettes"].items() if n != name}
        for s in self.map["sections"] if self.map else []:
            if s.get("palette") == name:
                s.pop("palette")
        o["palette"] = design.AUTO
        return self._palettes_changed(removed=[name])

    # ---------- analysis results ----------
    def load_analysis(self, signals, music_map, events, project=None):
        """What the desktop does when the analysis of a track is done."""
        self.settings.pop("import_beats", None)
        self.signals, self.map = signals, music_map
        hop = 2205
        mono = signals.audio.stereo.mean(axis=1)
        rms = np.sqrt(np.mean(mono[:len(mono) // hop * hop].reshape(-1, hop) ** 2, axis=1))
        self.wave = [round(float(v), 3) for v in np.clip(rms / (np.percentile(rms, 99) + 1e-9), 0, 1)]
        self.history, self.removed, self.events = [], set(), []
        if project:
            self.corrections = dict(project.get("corrections", {}))
            self.settings = design.merged_settings(project["settings"])
            self.settings["custom_palettes"] = {**palettes.load(), **self.settings["custom_palettes"]}
            self.events, self.removed = project["events"], set(project.get("removed", []))
            self.next_id = 1 + max((e["id"] for e in self.events), default=0)
        else:
            self.corrections = {}
            for e in events:
                e["id"], self.next_id = self.next_id, self.next_id + 1
            self.events = events
        self.changed()
        self.map_changed()
        self.dirty = False
        self.rev += 1

    def ready_lines(self, seconds, models, restored):
        """The "Your show is ready" card."""
        m = self.map
        style = design.show_style(m, self.settings)
        lines = [f"{m['track']['name']}  ·  {fmt(m['track']['duration_ms'])[3:8]}  ·  {m['tempo']['bpm']} BPM  ·  {len(m['sections'])} sections  ·  {len(self.events)} lighting events",
                 f"Took {duration_words(seconds)}. Models used: {', '.join(models) or 'none (signal processing only)'}."]
        info = {"lines": lines, "restored": restored, "suggestions": 0, "strobes": any(e["type"] in ("strobe", "screen_strobe") for e in self.events),
                "status": f"{m['track']['name']}: {m['tempo']['bpm']} BPM. Models used: {', '.join(models) or 'none (signal processing only)'}."}
        if restored:
            lines.append("Your saved work was restored.")
        else:
            info["energy"] = design.ENERGY[style].lower()
            info["suggestions"] = len(self.rows)
        return info

    def reinterpret_job(self, changes):
        """Redo drums, bass, vocals and structure from cached stems and beats. No model runs.

        Returns (job, done): `job(signals, progress, cancel)` makes the new map, `done(map)` puts it in place."""
        self.analysis_settings.update({k: v for k, v in changes.items() if k in pipeline.DEFAULTS})
        self.snapshot()
        keep = self.map["sections"] if any(s["user"] or s.get("palette") or s.get("colors") for s in self.map["sections"]) else None
        settings, corrections = dict(self.analysis_settings), dict(self.corrections)
        keep, layers = copy.deepcopy(keep), copy.deepcopy(self.map.get("instruments"))

        def job(signals, progress, cancel):
            return pipeline.interpret(signals, settings, corrections, progress, cancel, keep, layers)

        def done(music_map):
            if keep:  # the last section still has to end with the track
                music_map["sections"][-1]["end"] = music_map["track"]["duration_ms"]
            self.map = music_map
            self.auto_rebuild()
            self.map_changed()
            self.rev += 1
        return job, done

    def correction(self, values):
        """New corrections to apply (None removes one). Returns the dictionary that was there before."""
        before = dict(self.corrections)
        limits = {"tempo_scale": (0.25, 4), "bpm": (40, 220), "first_beat": (-1000, 10 ** 7), "first_downbeat": (-1000, 10 ** 7), "beats_per_bar": (3, 4), "bar_offset": (-3,3)}
        for key, value in values.items():
            if key not in limits:
                raise Refused("Unknown correction.")
            if value is None:
                self.corrections.pop(key, None)
            else:
                value = number(value, *limits[key])
                self.corrections[key] = int(value) if key in ("first_beat", "first_downbeat", "beats_per_bar", "bar_offset") else value
        return before

    # ---------- events ----------
    def chosen(self, ids):
        ids = set(ids)
        return [e for e in self.events if e["id"] in ids]

    def mark_manual(self, e):
        if not e.get("manual"):
            self.removed.add(signature(e))
        e["manual"] = True

    def edit_events(self, ids, fn):
        self.snapshot()
        for e in self.chosen(ids):
            self.mark_manual(e)
            fn(e)
            if e.get("stage") not in stagefx.choices(e):  # the figure no longer fits what the event became
                for key in ("stage", "cycle", "direction", "spread", "banks", "lift", "blendBeats"):
                    e.pop(key, None)
        self.changed()

    def _new(self, data):
        data = {**copy.deepcopy(data), "id": self.next_id, "manual": True}
        self.next_id += 1
        self.events.append(data)
        return data

    def _duration(self):
        return self.map["track"]["duration_ms"]

    def add_event(self, kind, t):
        if not self.map:
            return []
        one_of(kind, TEMPLATES)
        self.snapshot()
        e = self._new({"t": int(number(t, 0, self._duration())), "type": kind, **TEMPLATES[kind]})
        self.changed()
        return [e["id"]]

    def paste_events(self, clipboard, at):
        if not clipboard or not self.map:
            return []
        if len(clipboard) > 2000 or not all(isinstance(c, dict) and c.get("type") in (*TEMPLATES, "hits", "group_enable", "group_disable", "reset")
                                            and isinstance(c.get("t"), (int, float)) for c in clipboard):
            raise Refused("These events cannot be pasted.")
        self.snapshot()
        base = min(e["t"] for e in clipboard)
        at = int(number(at, 0, self._duration()))
        added = []
        for c in clipboard:
            e = self._new({**c, "t": int(min(at + c["t"] - base, self._duration() - 50))})
            e.pop("suggested", None), e.pop("off", None)
            added.append(e["id"])
        self.changed()
        return added

    def duplicate_events(self, ids):
        chosen = self.chosen(ids)
        if not chosen:
            return list(ids)
        return self.paste_events(copy.deepcopy(chosen), min(e["t"] for e in chosen) + int(240000 / self.map["tempo"]["bpm"]))

    def disable_events(self, ids):
        self.edit_events(ids, lambda e: e.__setitem__("off", not e.get("off")))

    def delete_events(self, ids):
        if not ids:
            return
        self.snapshot()
        self.removed |= {signature(e) for e in self.chosen(ids)}
        self.events = [e for e in self.events if e["id"] not in set(ids)]
        self.changed()

    def keep_suggestions(self, ids, everything=False):
        self.snapshot()
        for e in self.events:
            if e.get("suggested") and (everything is True or e["id"] in set(ids)):
                e.pop("suggested"), e.pop("off", None)
                self.mark_manual(e)
        self.changed()

    def move_events(self, times):
        """Events dragged on the timeline: {id: new start}."""
        if not self.map or not times:
            return
        times = {int(k): v for k, v in times.items()}
        self.snapshot()
        for e in self.chosen(times):
            self.mark_manual(e)
            e["t"] = int(number(times[e["id"]], 0, self._duration() - 50))
        self.changed()

    def inspect(self, ids, field, value=None):
        """One change made in the Inspector, to the events in `ids`."""
        ids = list(ids)
        chosen = self.chosen(ids)
        if not chosen:
            return
        edit = lambda fn: self.edit_events(ids, fn)
        set_ = lambda key, v: edit(lambda x: x.__setitem__(key, v))
        if field == "move_by":
            shift = int(number(value, -600, 600) * 1000)
            return edit(lambda e: e.__setitem__("t", max(0, e["t"] + shift)))
        if field == "send_to_group":
            group = one_of(value, design.GROUPS)
            return edit(lambda e: "groups" in e and e.__setitem__("groups", [group]))
        if field == "intensity":
            return set_("intensity", number(value, 0, 100) / 100)
        if field == "color":
            if value is None and all(e["type"] in design.TINTED for e in chosen):  # back to many colours, or the usual one
                return edit(lambda x: x.pop("color", None))
            value = colour(value)
            return edit(lambda x: x.__setitem__("color", design.safe_flash(value) if x["type"] in ("strobe", "screen_strobe") else value))
        e = chosen[0]
        if field == "type":
            kind = one_of(value, TEMPLATES)

            def apply(x):
                keep = {k: x[k] for k in ("id", "t", "manual", "section") if k in x}
                groups, color = x.get("groups"), x.get("color")
                x.clear()
                x.update(keep, type=kind, **copy.deepcopy(TEMPLATES[kind]))
                if groups and "groups" in x:
                    x["groups"] = groups
                if color and "groups" in x:
                    x["color"] = color
            return edit(apply)
        if field in ("stage", "direction", "cycle", "spread", "bank", "lift", "blendBeats"):
            return self._inspect_figure(e, field, value, edit, set_)
        if field == "start":
            return set_("t", int(number(value, 0, 10 ** 7)))
        if field == "end":
            return set_("dur", max(50, int(number(value, 0, 10 ** 7)) - e["t"]))
        if field == "duration":
            return set_("dur", int(number(value, 0.05, 240) * 1000))
        if field == "transition":
            v = number(value, 0, 30)
            return edit(lambda x: x.update(type="fade", dur=int(v * 1000)) if v > 0 else (x["type"] == "fade" and x.__setitem__("dur", 50)))
        if field == "pattern":
            return set_("pattern", one_of(value, design.PATTERNS))
        if field == "fixed_delay":
            return edit(lambda x: (x.pop("times", None), x.__setitem__("step", 500)))
        if field == "step":
            return set_("step", int(number(value, 0.05, 8) * 1000))
        if field == "repetitions":
            return set_("dur", min(240000, int(number(value, 1, 4000)) * e["step"]))
        if field == "hold":
            return set_("hold", int(number(value, 0.05, 8) * 1000))
        if field == "fixtures":
            maximum = design.FIXTURES.get((e.get("groups") or [""])[0])
            if not maximum:
                return
            chosen_lights = parse_list(str(value)[:2000], maximum)
            if chosen_lights == e.get("fixtures", []):
                return
            return edit(lambda x: x.__setitem__("fixtures", chosen_lights) if chosen_lights else x.pop("fixtures", None))
        if field == "path":
            return set_("pattern", one_of(value, design.MOVES))
        if field == "speed":
            return set_("speed", number(value, 0.25, 3))
        if field == "range":
            return set_("range", number(value, 0.25, 2))
        if field == "effect":
            return set_("effect", one_of(value, design.EFFECTS))
        if field == "rate":
            return set_("rate", number(value, 1, 3))
        if field == "beam_colours":
            chosen_colours = {"rainbow": "rainbow", "palette": design.palette(self.settings)[:4], "one": None}[one_of(value, ("one", "rainbow", "palette"))]
            return edit(lambda x: x.__setitem__("colors", chosen_colours) if chosen_colours else x.pop("colors", None))
        if field == "setting":
            choices = {"flame_burst": design.FLAMES, "lasers": design.LASER_MODES, "fan_speed": design.FANS, "fire": design.FIRES}.get(e["type"])
            if choices:
                return set_("value", one_of(value, choices))
        if field == "amount":
            if e["type"] == "smoke":
                return set_("value", int(number(value, 0, 4)))
            if e["type"] in ("fog", "mirrorball"):
                return set_("value", number(value, 0, 1))
        if field == "group":
            group, on = one_of(value[0], design.GROUPS), bool(value[1])
            return edit(lambda x: x.__setitem__("groups", [q for q in x["groups"] if q not in (group, "ALL")] + ([group] if on else [])))
        raise Refused("That cannot be changed here.")

    def _inspect_figure(self, e, field, value, edit, set_):
        """Studio FX figures: which one, and how it travels."""
        options = stagefx.choices(e)
        if field == "stage":
            one_of(value, ("base", *options))

            def change(x):
                x.pop("banks", None)
                if value == "base":
                    x.pop("stage", None)
                else:
                    x["stage"] = value
            return edit(change)
        if not e.get("stage"):
            raise Refused("Choose a Studio figure first.")
        if field == "direction":
            return set_("direction", one_of(value, (1, -1)))
        if field == "cycle" and e["type"] != "pattern":
            return set_("cycle", number(value, 2, 64))
        if e["type"] != "lasers":
            raise Refused("That cannot be changed here.")
        if field=="lift":
            return set_(field,number(value,.5,1.4))
        if field=="blendBeats":
            return set_(field,number(value,.15,4))
        if field == "spread":
            return set_("spread", number(value, 0.5, 1.4))
        if field != "bank" or not isinstance(value, list) or len(value) != 2:
            raise Refused("That cannot be changed here.")
        bank, figure = one_of(value[0], ("front", "side", "rear", "corners")), value[1]
        one_of(figure, ("auto", "base", *(("cage",) if bank == "corners" else options)))
        banks = dict(e.get("banks", {}))
        if figure == "auto":
            banks.pop(bank, None)
        else:
            banks[bank] = figure
        return set_("banks", banks)

    # ---------- sections ----------
    def sections_changed(self):
        for n, s in enumerate(self.map["sections"]):
            s["id"] = s.get("id") or n + 100
        self.auto_rebuild()
        self.map_changed()

    def _section(self, i):
        if not self.map or not isinstance(i, int) or not 0 <= i < len(self.map["sections"]):
            raise Refused("That part of the song does not exist.")
        return self.map["sections"][i]

    def rename_section(self, i, name):
        s = self._section(i)
        name = str(name)
        if name.strip() and name != s["name"]:
            self.snapshot()
            s["name"], s["user"] = name.strip()[:16], True
            self.changed()

    def set_section_type(self, i, kind):
        s = self._section(i)
        one_of(kind, structure.TYPES)
        self.snapshot()
        if s["name"] == s["type"]:
            s["name"] = kind
        s["type"], s["user"], s["character"] = kind, True, structure.CHARACTER[kind]
        self.sections_changed()

    def set_boundary(self, i, ms):
        sections = self.map["sections"]
        if not 0 < i < len(sections):
            return self.map_changed()
        ms = int(number(ms, 0, 10 ** 7))
        self.snapshot()
        value = min(max(ms, sections[i - 1]["start"] + 100), sections[i]["end"] - 100)
        sections[i - 1]["end"] = sections[i]["start"] = value
        sections[i - 1]["user"] = sections[i]["user"] = True
        self.sections_changed()

    def drag_boundary(self, i, ms):
        """An edge dragged on the timeline (the desktop keeps half a second on both sides)."""
        sections = self.map["sections"]
        if not 0 < i < len(sections):
            return
        ms = int(number(ms, 0, 10 ** 7))
        self.snapshot()
        value = min(max(ms, sections[i - 1]["start"] + 500), sections[i]["end"] - 500)
        sections[i]["start"] = sections[i - 1]["end"] = value
        sections[i]["user"] = sections[i - 1]["user"] = True
        self.sections_changed()

    def set_section_palette(self, i, name):
        s = self._section(i)
        if name:
            one_of(name, (*design.PALETTES, *self.settings["custom_palettes"]))
        self.snapshot()
        s.pop("colors", None)
        if name:
            s["palette"] = name
        else:
            s.pop("palette", None)
        self.sections_changed()

    def set_section_lasers(self, i, mode):
        s = self._section(i)
        one_of(mode, design.SECTION_LASERS)
        self.snapshot()
        if mode:
            s["lasers"] = mode
            design.repaint_lasers(self.events, s, self.settings)
        else:
            s.pop("lasers", None)
        self.sections_changed()

    def set_section_color(self, i, k, color):
        s = self._section(i)
        colors = list(design.section_colors(s, self.settings))
        colors[int(number(k, 0, len(colors) - 1))] = colour(color)
        self.snapshot()
        s["colors"] = colors
        self.sections_changed()

    def _rows(self, rows, t):
        if not self.map:
            return []
        rows = sorted({r for r in rows if isinstance(r, int) and 0 <= r < len(self.map["sections"])})
        return rows or [i for i, s in enumerate(self.map["sections"]) if s["start"] <= t < s["end"]]

    def _new_id(self):
        return 1 + max(s["id"] for s in self.map["sections"])

    def split_section(self, t):
        if not self.map:
            return
        t = int(number(t, 0, 10 ** 7))
        for i, s in enumerate(self.map["sections"]):
            if s["start"] + 200 < t < s["end"] - 200:
                self.snapshot()
                new = {**copy.deepcopy(s), "id": self._new_id(), "start": t, "user": True}
                s["end"], s["user"] = t, True
                self.map["sections"].insert(i + 1, new)
                return self.sections_changed()

    def merge_section(self, rows, t):
        rows = self._rows(rows, t)
        if rows and rows[0] + 1 < len(self.map["sections"]):
            self.snapshot()
            s = self.map["sections"]
            s[rows[0]]["end"], s[rows[0]]["user"] = s[rows[0] + 1]["end"], True
            del s[rows[0] + 1]
            self.sections_changed()

    def delete_section(self, rows, t):
        rows = self._rows(rows, t)
        if rows and len(self.map["sections"]) > 1:
            self.snapshot()
            s, i = self.map["sections"], rows[0]
            if i:
                s[i - 1]["end"], s[i - 1]["user"] = s[i]["end"], True
            else:
                s[1]["start"], s[1]["user"] = 0, True
            del s[i]
            self.sections_changed()

    def duplicate_section(self, rows, t):
        """Put a copy of this section's lights onto the section that follows it."""
        rows = self._rows(rows, t)
        if not rows or rows[0] + 1 >= len(self.map["sections"]):
            return
        self.snapshot()
        source, target = self.map["sections"][rows[0]], self.map["sections"][rows[0] + 1]
        mine = [e for e in self.events if source["start"] <= e["t"] < source["end"]]
        self.removed |= {signature(e) for e in self.events if target["start"] <= e["t"] < target["end"]}
        self.events = [e for e in self.events if not target["start"] <= e["t"] < target["end"]]
        for e in mine:
            when = target["start"] + e["t"] - source["start"]
            if when < target["end"]:
                self._new({**e, "t": when, "section": target["id"]})
        target.update(type=source["type"], colors=source.get("colors"), user=True, name=source["name"])
        if source.get("palette"):
            target["palette"] = source["palette"]
        if source.get("lasers"):
            target["lasers"] = source["lasers"]
        self.changed(), self.map_changed()

    def regenerate_sections(self, rows, t):
        rows = self._rows(rows, t)
        if not rows:
            return
        self.snapshot()
        ids = {self.map["sections"][i]["id"] for i in rows}
        inside = [(self.map["sections"][i]["start"], self.map["sections"][i]["end"]) for i in rows]
        hit = lambda e: any(a <= e["t"] < b for a, b in inside)
        self.removed = {r for r in self.removed if not any(a <= int(r.split("|")[1]) < b for a, b in inside)}
        self.events = [e for e in self.events if not hit(e)]
        self.rebuild(only=ids)
        self.changed()

    # ---------- instrument layers ----------
    def add_segment(self, name, t):
        if not self.map:
            return None
        one_of(name, instruments.LAYERS)
        t = int(number(t, 0, self._duration()))
        self.snapshot()
        layers = self.map["instruments"]["layers"]
        step = self.map["instruments"]["step_ms"]
        layer = layers.setdefault(name, {"label": instruments.LAYERS[name], "intensity": [0] * (self._duration() // step),
                                         "confidence": [0] * (self._duration() // step), "segments": [], "sources": []})
        layer["segments"].append({"start": t, "end": min(t + 8000, self._duration()), "intensity": 0.7, "confidence": 0.98,
                                  "trend": "stable", "entrance": "immediate", "fade_ms": 0, "user": True, "evidence": {"you": 1.0}})
        layer["segments"].sort(key=lambda s: s["start"])
        picked = next(i for i, s in enumerate(layer["segments"]) if s["start"] == t)
        self.segment_changed(name)
        return [name, picked]

    def segment_changed(self, name):
        """A hand-edited layer is redrawn from its segments and kept through re-analysis."""
        layer, step = self.map["instruments"]["layers"][name], self.map["instruments"]["step_ms"]
        layer["edited"] = True
        n = len(layer["intensity"])
        layer["intensity"], layer["confidence"] = [0] * n, [0] * n
        for s in layer["segments"]:
            for i in range(max(0, s["start"] // step), min(n, (s["end"] + step - 1) // step)):
                ramp = min(1, max(0.15, (i * step - s["start"]) / s["fade_ms"])) if s["fade_ms"] else 1
                layer["intensity"][i], layer["confidence"][i] = round(s["intensity"] * ramp, 3), s["confidence"]
        self.auto_rebuild()

    def change_segment(self, name, k, field, value=None):
        segments = ((self.map or {}).get("instruments", {}).get("layers", {}).get(name) or {}).get("segments", [])
        if not isinstance(k, int) or not 0 <= k < len(segments):
            raise Refused("That segment does not exist.")
        s = segments[k]
        if field == "delete":
            self.snapshot()
            del self.map["instruments"]["layers"][name]["segments"][k]
            return self.segment_changed(name)
        v = number(value, 0, 10 ** 7)
        if field == "start":
            values = dict(start=min(int(v), s["end"] - 500))
        elif field == "end":
            values = dict(end=max(int(v), s["start"] + 500))
        elif field == "fade_ms":
            values = dict(fade_ms=int(v), entrance="gradual" if v else "immediate")
        elif field == "activity":
            values = dict(intensity=min(100, v) / 100)
        else:
            raise Refused("That cannot be changed here.")
        self.snapshot()
        self.map["instruments"]["layers"][name]["segments"][k].update(values, user=True, confidence=0.98)
        self.segment_changed(name)

    # ---------- show quality ----------
    def evaluate_show(self):
        if not self.map:
            return None
        data = preset.export(self.map, self.events, self.settings)
        result, issues, timeline = quality.evaluate(data, self.map, self.settings)
        lines = [[f"{label}: {result[key]}", None] for key, label in QUALITY_LABELS.items()]
        lines += [["Weak spot: " + text, int(t * 1000)] for _kind, t, _amount, text in issues]
        if not issues:
            lines.append(["No empty, static or flat stretches found. That does not prove the show is good; watch it.", None])
        return {"lines": lines, "timeline": timeline}

    def repair_show(self):
        if not self.map:
            return None, None
        self.snapshot()
        repaired, done = quality.improve(self.events, self.map, self.settings)
        for e in repaired[:]:
            if "id" not in e:
                e["id"], self.next_id = self.next_id, self.next_id + 1
        self.events = repaired
        self.changed()
        return self.evaluate_show(), f"{len(done)} weak spots repaired." if done else "Nothing to repair."

    def new_variation(self):
        self.set_setting("variation_seed", self.settings["variation_seed"] + 1)
        return self.evaluate_show()

    # ---------- moments and strobes ----------
    def set_moments(self, chosen):
        self.snapshot()
        self.settings["moments"] = {**self.settings.get("moments", {}), **{str(k)[:60]: bool(v) for k, v in chosen.items()}}
        self.auto_rebuild()

    def set_moment_colour(self, id, color=None):
        """One suggested moment in a colour of its own; None gives it its usual one back."""
        kind = str(id).split("@")[0]
        one_of(kind, moments.COLOUR_SETTING)
        chosen = {k: v for k, v in self.settings.get("moment_colours", {}).items() if k != id}
        if color is not None:
            color = colour(color)
            chosen[str(id)[:60]] = design.safe_flash(color) if kind == "screen_strobe" else color
        self.snapshot()
        self.settings["moment_colours"] = chosen
        self.auto_rebuild()

    def remove_strobes(self):
        self.snapshot()
        for key in ("strobes", "screen_strobe"):
            self.settings["fx"][key] = False
        self.events = [e for e in self.events if e["type"] not in ("strobe", "screen_strobe")]
        self.auto_rebuild()

    def add_peak_effects(self):
        self.snapshot()
        self.settings["fx"].update(strobes=True, screen_strobe=True, sparks=True, confetti=True)
        self.settings["max_major"] = 3
        self.auto_rebuild()

    # ---------- files ----------
    def preview_events(self):
        if not self.map:
            return None
        data = preset.export(self.map, self.events, self.settings)
        self.preview_beats = data["track"].get("beatSeconds", [])
        return data["events"]

    def project_data(self, audio_name):
        return {"format": "COOKER_PROJECT", "version": 1, "audio": audio_name, "map": self.map, "events": self.events,
                "removed": sorted(self.removed), "settings": self.settings, "corrections": self.corrections}

    def load_preset(self, text):
        try:
            imported, events = preset.import_preset(text)
        except Exception as error:
            raise Refused(str(error)) from None
        beats = imported.get("track", {}).get("beatSeconds", [])
        if beats and not beat_grid_fits(beats, self._duration() / 1000 if self.map else 900):
            raise Refused("Check beatSeconds and the length of the loaded audio.")
        if len(events) > 2000:
            raise Refused("A preset has at most 2000 events.")
        self.snapshot()
        before, self.events = self.events, []
        self.settings["import_beats"] = beats
        try:
            for e in events:
                self._new(e)
            self.settings["mode"] = "manual"
            self.changed()
            self.preview_events()
        except Exception:
            self.events, self.settings = before, self.history.pop()[3]
            raise Refused("This preset cannot be read.") from None
        return f"Imported {len(events)} events. Manual assisted mode keeps them as they are."

    def export_report(self):
        data = preset.export(self.map, self.events, self.settings)
        errors, warnings = preset.validate(data, self.settings)
        suggested = sum(bool(e.get("suggested")) for e in self.events)
        lines = [f"{len(data['events'])} events, {len(preset.dumps(data)) // 1000} KB, format version {data['version']}"]
        lines += [f"ERROR: {x}" for x in errors] + [f"Warning: {x}" for x in warnings]
        if suggested:
            lines.append(f"{suggested} suggestions are not kept and will not be exported.")
        if not errors and not warnings:
            lines.append("No problems found.")
        if any(e["type"] in ("strobe", "flash") for e in data["events"]):
            lines.append("This show flashes. Warn visitors about photosensitivity before they see it.")
        return {"report": "\n".join(lines), "preset": None if errors else preset.dumps(data), "name": self.map["track"]["name"]}

    def compare_map(self, text):
        try:
            other = json.loads(text)
            assert other.get("format") == "COOKER_MUSICAL_MAP"
        except Exception:
            raise Refused("This file is not a Musical Map.") from None
        lines = ["", "--- compared with the chosen map ---"]
        try:
            for label, fn in (("BPM", lambda m: m["tempo"]["bpm"]), ("Models", lambda m: ", ".join(m["analysis"]["models"]) or "none"),
                              ("Kicks", lambda m: sum(h["type"] == "kick" for h in m["drums"])), ("Vocal regions", lambda m: len(m["vocals"])),
                              ("Sections", lambda m: " ".join(f"{s['start'] // 1000}:{s['type']}" for s in m["sections"]))):
                lines.append(f"{label}\n  this:  {fn(self.map)}\n  other: {fn(other)}")
        except Exception:
            raise Refused("This Musical Map is incomplete.") from None
        self.map_text += "\n" + "\n".join(lines)

    # ---------- what the browser draws ----------
    def palette_view(self):
        o = self.settings
        names = [{"name": n, "colors": design.named_palette(n, o)} for n in [*design.PALETTES, *o["custom_palettes"]]]
        return {"names": names, "custom": o["palette"] in o["custom_palettes"], "current": design.palette_name(o), "colors": design.palette(o),
                "picked": f"Auto: {design.palette_name(o)}" if o["palette"] == design.AUTO else o["palette"],
                "part_auto": {part: design.part_palette_name(part, {**o, "part_palettes": {}}) for part in design.PARTS},
                "sections": [{"auto": design.part_palette_name(design.PART_OF.get(s["type"], "verse"), o), "colors": design.section_colors(s, o),
                              "lasers": design.laser_look(self.events, s)}
                             for s in self.map["sections"]] if self.map else []}

    def view(self, known_rev=None):
        rows, main = [], design.palette(self.settings)[0]
        for m in self.rows:
            available = bool(self.settings["fx"].get(m["switch"])) and (m["kind"] != "mirrorball" or self.settings.get("auto_mirror", True))
            why = m["why"][0].upper() + m["why"][1:] + ("" if available else " (switched off on the Effects tab)")
            rows.append({"colour": moments.colour(m, self.settings, main), "own": m["id"] in self.settings.get("moment_colours", {}), "can_colour": m["kind"] in moments.COLOUR_SETTING,
                         "id": m["id"], "t": m["t"], "title": m["title"], "why": why, "available": available, "on": moments.enabled(m, self.settings)})
        out = {"rev": self.rev, "events": self.events, "preview": self.preview_events(), "settings": self.settings,
               "analysis_settings": self.analysis_settings, "corrections": self.corrections, "suggestions": rows, "palette": self.palette_view(),
               "chorus_info": self.chorus_info, "map_text": self.map_text, "uncertain": self.uncertain, "grid_flags": self.grid_flags,
               "preview_beats": self.preview_beats, "dirty": self.dirty,
               "can_undo": bool(self.history), "has_map": self.map is not None}
        if known_rev != self.rev:
            out["map"], out["wave"] = self.map, self.wave
        return out
