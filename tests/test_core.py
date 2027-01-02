"""Run with:  python -m unittest discover tests"""
import copy
import os
import tempfile
import unittest
from unittest import mock

from cooker import chorus, design, follow, models, moments, palettes, pipeline, preset, quality, rig
from cooker.ui.common import fmt, parse_time
from tests import synth


class CoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        path, cls.beats, cls.kicks = synth.write(cls.folder.name, "two drops 132")
        cls.signals, cls.map = pipeline.analyze(path, {"device": "cpu"})

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def show(self, **changes):
        o = copy.deepcopy(design.DEFAULTS)
        o.update(changes)
        return o, design.generate(self.map, o)

    def test_time_format(self):
        self.assertEqual(fmt(83450), "00:01:23.450")
        self.assertEqual(parse_time("00:01:23.450"), 83450)
        self.assertEqual(parse_time("83.45"), 83450)
        self.assertIsNone(parse_time("abc"))

    def test_tempo(self):
        self.assertAlmostEqual(self.map["tempo"]["bpm"], 132, delta=0.6)

    def test_times_are_whole_milliseconds(self):
        for t in self.map["beats_ms"] + [h["t"] for h in self.map["drums"]]:
            self.assertIsInstance(t, int)

    def test_sections_cover_track(self):
        s = self.map["sections"]
        self.assertEqual(s[0]["start"], 0)
        self.assertEqual(s[-1]["end"], self.map["track"]["duration_ms"])
        for a, b in zip(s, s[1:]):
            self.assertEqual(a["end"], b["start"])

    def test_export_is_valid_and_round_trips(self):
        o, events = self.show()
        data = preset.export(self.map, events, o)
        self.assertEqual(preset.validate(data, o)[0], [])
        _, again = preset.import_preset(preset.dumps(data))
        self.assertEqual(preset.export(self.map, again, o)["events"], data["events"])

    def test_disabled_effects_are_never_generated(self):
        fx = {k: False for k in design.DEFAULTS["fx"]}
        _, events = self.show(fx=fx, density="intense")
        banned = {"flame_burst", "co2", "sparks", "confetti", "strobe", "smoke", "mirrorball", "fire", "fog", "screen_strobe"}
        self.assertFalse(banned & {e["type"] for e in events})
        self.assertTrue(all(e["value"] == "off" for e in events if e["type"] == "lasers"))

    def test_mirror_ball_needs_permission(self):
        fx = {**design.DEFAULTS["fx"], "mirror": True}
        self.assertNotIn("mirrorball", {e["type"] for e in self.show(fx=fx, auto_mirror=False)[1]})
        self.assertIn("mirrorball", {e["type"] for e in self.show(fx=fx, auto_mirror=True)[1]})

    def test_low_confidence_gets_no_major_effects(self):
        fx = {k: True for k in design.DEFAULTS["fx"]}
        _, events = self.show(fx=fx, high_confidence=1.01)
        self.assertFalse({"flame_burst", "co2", "sparks", "confetti", "strobe", "fire", "screen_strobe"} & {e["type"] for e in events})

    def test_floor_tiles_start_dark(self):
        state = preset.look_at([], "#FF6A00", 1.0)
        self.assertFalse(state["groups"]["DANCE_FLOOR"]["on"])

    def test_deterministic(self):
        self.assertEqual(self.show()[1], self.show()[1])

    def test_validation_catches_problems(self):
        o, events = self.show()
        data = preset.export(self.map, events, o)
        data["events"] = [{"time": 1.0, "type": "pulse", "groups": ["NOPE"], "duration": 1}, {"time": 2.0, "type": "lua", "code": "x"}]
        errors = preset.validate(data, o)[0]
        self.assertTrue(any("unknown fixture group" in e for e in errors))
        self.assertTrue(any("unsupported command" in e for e in errors))



class ShowTests(unittest.TestCase):
    """Properties of the 3.1 show engine, on the same synthetic map."""
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        path, _, _ = synth.write(cls.folder.name, "two drops 132")
        cls.signals, cls.map = pipeline.analyze(path, {"device": "cpu"})

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def measure(self, **changes):
        o = copy.deepcopy(design.DEFAULTS)
        o.update(changes)
        events, _ = quality.improve(design.generate(self.map, o), self.map, o)
        data = preset.export(self.map, events, o)
        self.assertEqual(preset.validate(data, o)[0], [])
        return quality.evaluate(data, self.map, o)[0], data

    def test_balanced_fills_the_room_and_keeps_changing(self):
        result, _ = self.measure()
        self.assertGreater(result["groups_active_average"], 7)
        self.assertLess(result["longest_static_s"], 17)
        self.assertEqual(result["colours_outside_palette"], 0)

    def test_density_changes_how_full_the_room_is(self):
        low, _ = self.measure(density="minimal")
        high, _ = self.measure(density="intense")
        self.assertLess(low["brightness_average"], high["brightness_average"])
        self.assertLess(low["composition_changes_per_minute"], high["composition_changes_per_minute"])

    def test_same_seed_same_show_new_seed_differs(self):
        self.assertEqual(self.measure()[1], self.measure()[1])
        self.assertNotEqual(self.measure()[1]["events"], self.measure(variation_seed=1)[1]["events"])

    def test_layers_that_are_switched_off_are_ignored(self):
        everything = list(self.map["instruments"]["layers"])
        _, data = self.measure(layers_off=everything)
        self.assertTrue(data["events"])


class FollowTests(unittest.TestCase):
    """Note following on a hand-made map: no audio and no models needed."""

    def show(self, **changes):
        beats = list(range(0, 32000, 500))
        notes = [{"t": 1000 + 500 * i, "d": 300 if i % 3 else 900, "p": 55 + i % 14, "s": 0.8} for i in range(50)]
        m = {"track": {"name": "quiet", "duration_ms": 32000, "loudness_db": -18.0}, "tempo": {"bpm": 120.0}, "beats_ms": beats,
             "bars": [{"start": t, "end": t + 2000, "loud": 0.4, "bass": 0.3, "kick": 0.0} for t in beats[::4]],
             "sections": [{"id": "s1", "type": "breakdown", "start": 0, "end": 32000, "energy": 0.3, "confidence": 0.8, "user": False, "name": "Breakdown"}],
             "drums": [], "vocals": [], "harmony": {"chords": [{"start": 0, "end": 32000, "chord": "Am", "confidence": 0.8}]},
             "expression": {"step_ms": 100, "loud": [0.5] * 320, "voice": [], "melody": notes, "vocal": notes[::2], "bass": notes[::4],
                            "stops": [{"t": 16000, "end": 17000}], "swells": []}}
        o = design.merged_settings(changes)
        events = design.generate(m, o)
        data = preset.export(m, events, o)
        self.assertEqual(preset.validate(data, o)[0], [])
        return data

    def test_each_note_reaches_its_own_lights(self):
        keys = [e for e in self.show()["events"] if e["type"] == "pattern" and "fixtures" in e and e["groups"] == ["PIXEL_TUBES"]]
        self.assertGreater(len(keys), 3)
        self.assertTrue(all(1 <= f <= 42 for e in keys for f in e["fixtures"]))
        unit = rig.group("PIXEL_TUBES")
        columns = [{unit[f - 1]["col"] for f in e["fixtures"]} for e in keys]
        low, high = min(columns, key=min), max(columns, key=min)
        self.assertLess(max(low), min(high))  # low notes in the middle, high notes out by the walls

    def test_both_sides_of_the_room_always_match(self):
        chosen = [e for e in self.show()["events"] if "fixtures" in e]
        self.assertTrue(chosen)
        for e in chosen:
            unit = rig.group(e["groups"][0])
            lit = {f - 1 for f in e["fixtures"]}
            self.assertEqual(lit, {unit[i]["mirror"] for i in lit})

    def test_the_room_goes_dark_when_the_band_stops(self):
        data = self.show()
        self.assertTrue(any(e["type"] == "fade" and e["time"] == 16.0 and e.get("intensity") == 0 for e in data["events"]))

    def test_following_can_be_switched_off(self):
        self.assertFalse(any("fixtures" in e for e in self.show(follow=False)["events"]))


def build_map():
    """Verse, build-up, chorus: eight, eight and eight bars at 120 BPM."""
    beats = list(range(0, 48000, 500))
    drums = [{"t": t, "type": "kick", "confidence": 0.9} for t in beats if t < 16000 or t >= 32000]
    drums += [{"t": 15000 + 125 * i, "type": "snare", "confidence": 0.9} for i in range(8)]  # a fill at the end of the verse
    drums += [{"t": 32000, "type": "cymbal", "confidence": 0.9}]
    section = lambda i, kind, a, b: {"id": i, "type": kind, "start": a, "end": b, "energy": 0.6, "confidence": 0.8, "user": False, "name": kind}
    return {"track": {"name": "rise", "duration_ms": 48000, "loudness_db": -12.0}, "tempo": {"bpm": 120.0}, "beats_ms": beats,
            "bars": [{"start": t, "end": t + 2000, "loud": 0.6, "bass": 0.5, "kick": 0.5} for t in beats[::4]],
            "sections": [section("v", "verse", 0, 16000), section("b", "build", 16000, 32000), section("c", "chorus", 32000, 48000)],
            "drums": sorted(drums, key=lambda h: h["t"]), "vocals": [], "harmony": {"chords": []},
            "expression": {"step_ms": 100, "loud": [0.5] * 480, "voice": [], "melody": [], "vocal": [], "bass": [], "stops": [], "swells": []}}


def blink_times(events, group):
    return sorted(e["t"] + t for e in events if e["type"] == "hits" and group in e["groups"] for t in e.get("times", []))


class RushTests(unittest.TestCase):
    def test_the_blinking_speeds_up_towards_the_chorus(self):
        events = design.generate(build_map(), design.merged_settings({}))
        times = blink_times(events, "WALL_LEDS")
        early, late = [t for t in times if 16000 <= t < 20000], [t for t in times if 27500 <= t < 31500]
        self.assertGreater(len(late), len(early))
        sparks = [e for e in events if e["type"] == "pattern" and e["groups"] == ["PIXEL_TUBES"] and e["pattern"] == "random"]
        self.assertTrue(any(16000 <= e["t"] < 32000 for e in sparks))

    def test_it_can_be_switched_off(self):
        on = design.generate(build_map(), design.merged_settings({}))
        off = design.generate(build_map(), design.merged_settings({"rush": False}))
        self.assertGreater(len(blink_times(on, "WALL_LEDS")), len(blink_times(off, "WALL_LEDS")))

    def test_half_a_room_never_blinks_faster_than_three_times_a_second(self):
        m = build_map()
        show = design._Show(m, design.merged_settings({}))
        follow.ramp(show, "b", 16000, 32000, ("#FF0000", "#00FF00", "#0000FF"), True)
        for group in ("WALL_LEDS", "HEATING_ELEMENTS"):
            times = blink_times(show.events, group)
            self.assertTrue(times)
            self.assertTrue(all(b - a >= 333 for a, b in zip(times, times[1:])), group)


class PaletteTests(unittest.TestCase):
    def test_parts_wear_their_own_colours(self):
        o = design.merged_settings({"palette": "Cooker Room"})
        verse, _, chorus = build_map()["sections"]
        self.assertNotEqual(design.section_colors(verse, o), design.section_colors(chorus, o))
        self.assertEqual(design.section_palette(chorus, o), design.PALETTES["Cooker Room"])

    def test_one_palette_for_the_whole_song_is_still_possible(self):
        o = design.merged_settings({"journey": False, "palette": "Cooker Room"})
        for s in build_map()["sections"]:
            self.assertEqual(design.section_palette(s, o), design.PALETTES["Cooker Room"])

    def test_your_palette_for_one_part_or_one_section(self):
        mine = ["#010203", "#040506", "#070809", "#0A0B0C", "#0D0E0F", "#101112"]
        o = design.merged_settings({"custom_palettes": {"Mine": mine}, "part_palettes": {"verse": "Mine"}})
        verse, build, _ = build_map()["sections"]
        self.assertEqual(design.section_palette(verse, o), mine)
        self.assertEqual(design.section_palette({**build, "palette": "Mine"}, o), mine)
        events = design.generate(build_map(), o)
        self.assertTrue(any(e.get("color") in mine for e in events if e["t"] < 16000))

    def test_saved_palettes_survive_and_broken_ones_are_ignored(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(os.environ, {"COOKER_CACHE": folder}):
            self.assertEqual(palettes.load(), {})
            palettes.save({"Mine": ["#FF0000"] * 6, "Broken": ["red"]})
            self.assertEqual(palettes.load(), {"Mine": ["#FF0000"] * 6})


def renamed(music_map, name):
    out = copy.deepcopy(music_map)
    out["track"]["name"] = name
    return out


class ChorusTests(unittest.TestCase):
    setUpClass = classmethod(ShowTests.setUpClass.__func__)
    tearDownClass = classmethod(ShowTests.tearDownClass.__func__)

    def chorus_events(self, music_map, **changes):
        o = design.merged_settings(changes)
        events = design.generate(music_map, o)
        big = [x for x in music_map["sections"] if x["type"] in ("drop", "chorus")]
        return o, [e for e in events if any(x["start"] <= e["t"] < x["end"] for x in big)]

    def test_filename_does_not_change_show(self):
        self.assertEqual(self.chorus_events(self.map)[1], self.chorus_events(renamed(self.map, "different"))[1])

    def test_variations_have_distinct_choruses_and_palettes(self):
        picked = set()
        for i in range(24):
            m = self.map
            o = design.merged_settings({"variation_seed": i})
            design.tune(m, o)
            picked.add((chorus.choose(m, o, design.track_power(m))[0], o["song_palette"]))
        self.assertGreaterEqual(len({look for look, _ in picked}), 4)
        self.assertGreaterEqual(len({colours for _, colours in picked}), 4)

    def test_the_same_song_always_gets_the_same_chorus(self):
        self.assertEqual(self.chorus_events(self.map)[1], self.chorus_events(copy.deepcopy(self.map))[1])

    def test_new_variation_moves_on_to_another_look(self):
        first, second = (chorus.choose(self.map, design.merged_settings({"variation_seed": n}), 0.5)[0] for n in (0, 1))
        self.assertNotEqual(first, second)

    def test_every_look_is_its_own_valid_show(self):
        seen = []
        fx = {k: True for k in design.DEFAULTS["fx"]}
        for key in chorus.LOOKS:
            o, events = self.chorus_events(self.map, chorus_look=key, fx=fx, energy="peak", max_major=3)
            data = preset.export(self.map, design.generate(self.map, o), o)
            self.assertEqual(preset.validate(data, o)[0], [], key)
            self.assertLessEqual(room_rises_per_second(data), 3, key)
            for e in events:
                if "fixtures" in e:  # both sides match
                    unit = rig.group(e["groups"][0])
                    lit = {f - 1 for f in e["fixtures"]}
                    self.assertEqual(lit, {unit[i]["mirror"] for i in lit}, key)
            shape = {(e["groups"][0], tuple(e.get("fixtures", ()))) for e in events if e["type"] in ("hits", "pattern")}
            self.assertNotIn(shape, seen, key)
            seen.append(shape)


class SafetyTests(unittest.TestCase):
    setUpClass = classmethod(ShowTests.setUpClass.__func__)
    tearDownClass = classmethod(ShowTests.tearDownClass.__func__)
    measure = ShowTests.measure

    def test_unsure_sections_get_no_blinders_or_strobes(self):
        fx = {k: True for k in design.DEFAULTS["fx"]}
        _, data = self.measure(fx=fx, high_confidence=1.01)
        banned = {"flame_burst", "co2", "sparks", "confetti", "strobe", "fire", "screen_strobe"}
        self.assertFalse(banned & {e["type"] for e in data["events"]})
        self.assertFalse(any(e["type"] == "pulse" and e["groups"] == ["BLINDERS"] for e in data["events"]))

class PreChorusTests(unittest.TestCase):
    def part(self, a, b, kind, density=0.6, e=0.7):
        return {"a": a, "b": b, "type": kind, "confidence": 0.6, "density": density, "e": e, "song_like": True}

    def kinds(self, info, vocal=0.9):
        from cooker import structure
        bars = [{"vocal": vocal} for _ in range(info[-1]["b"])]
        return [s["type"] for s in structure.mark_pre_choruses(bars, info)]

    def test_sung_lead_in_between_verse_and_chorus(self):
        info = [self.part(0, 8, "verse"), self.part(8, 16, "build", 0.1, 0.4), self.part(16, 24, "chorus", 0.6, 1.0)]
        self.assertEqual(self.kinds(info), ["verse", "pre-chorus", "chorus"])

    def test_instrumental_build_stays_a_build(self):
        info = [self.part(0, 8, "verse"), self.part(8, 16, "build", 0.1, 0.4), self.part(16, 24, "chorus")]
        self.assertEqual(self.kinds(info, vocal=0.1), ["verse", "build", "chorus"])

    def test_verse_cut_in_two_is_not_a_lead_in(self):
        info = [self.part(0, 8, "verse"), self.part(8, 12, "verse"), self.part(12, 20, "chorus")]
        self.assertEqual(self.kinds(info), ["verse", "verse", "chorus"])


class MomentTests(unittest.TestCase):
    """The big moments: fire through a chorus, confetti, the full-screen strobe, and what the app can switch off."""
    setUpClass = classmethod(ShowTests.setUpClass.__func__)
    tearDownClass = classmethod(ShowTests.tearDownClass.__func__)

    def make(self, **changes):
        o = copy.deepcopy(design.DEFAULTS)
        o.update(changes)
        return o, design.generate(self.map, o)

    def test_every_other_chorus_burns_and_the_last_one_always(self):
        self.assertEqual(moments.fire_blocks(1), {0})
        self.assertEqual(moments.fire_blocks(2), {1})
        self.assertEqual(moments.fire_blocks(3), {0, 2})
        self.assertEqual(moments.fire_blocks(4), {1, 3})

    def test_fire_repeats_through_a_chorus_and_stays_out_of_the_rest(self):
        o, events = self.make()
        burning = [x for x in moments.plan(self.map, o) if x["kind"] == "fire"]
        self.assertTrue(burning)
        last = burning[-1]
        inside = [e for e in events if e["type"] in ("flame_burst", "fire") and last["t"] - 100 <= e["t"] < last["end"]]
        self.assertGreaterEqual(len(inside), 3)
        hooks = moments.blocks(self.map, o)
        for e in events:
            if e["type"] in ("flame_burst", "fire"):
                self.assertTrue(any(x["start"] - 100 <= e["t"] < x["end"] for x in hooks), e)

    def test_effects_wear_a_colour_only_when_asked(self):
        kinds = {"flame_burst", "fire", "strobe", "screen_strobe", "mirrorball"}
        o = copy.deepcopy(design.DEFAULTS)
        plain = design.generate(self.map, o)
        self.assertFalse([e for e in plain if e["type"] in kinds and "color" in e])
        o.update(fire_colour="#22D3EE", ball_colour="song", strobe_colour="#FF0000")
        fire = next(x for x in moments.plan(self.map, o) if x["kind"] == "fire")
        o["moment_colours"] = {fire["id"]: "#3DF58A"}
        worn = {}
        for e in design.generate(self.map, o):
            if e["type"] in kinds:
                worn.setdefault(e["type"], set()).add(e.get("color"))
        self.assertEqual(worn["mirrorball"], {design.palette(o)[0]})
        self.assertEqual(worn["screen_strobe"], {"#FFF4E8"}, "never a red flash")
        self.assertTrue({"#3DF58A"} <= worn["flame_burst"] | worn["fire"] <= {"#3DF58A", "#22D3EE"})
        self.assertEqual(moments.colour(fire, o, "#000000"), "#3DF58A")
        errors, _ = preset.validate(preset.export(self.map, design.generate(self.map, o), o), o)
        self.assertEqual(errors, [])

    def test_rainbow_lasers_can_be_seen_and_refused(self):
        m = copy.deepcopy(self.map)
        o = copy.deepcopy(design.DEFAULTS)
        rainbow = lambda: [e["t"] for e in design.generate(m, o) if e.get("colors") == "rainbow"]
        row = next(x for x in moments.plan(m, o) if x["kind"] == "rainbow")
        self.assertTrue(rainbow())
        o["moments"] = {row["id"]: False}
        self.assertEqual(rainbow(), [])
        o["moments"] = {}
        final = next(s for s in m["sections"] if s["start"] <= row["t"] < s["end"])
        self.assertEqual(design.laser_look(design.generate(m, o), final), "rainbow")
        final["lasers"] = "single"
        self.assertEqual(rainbow(), [])
        self.assertEqual(design.laser_look(design.generate(m, o), final), [])
        first = m["sections"][0]
        mine = [{"t": first["start"], "type": "lasers", "value": "fan", "colors": "rainbow"}]
        design.repaint_lasers(mine, {**first, "lasers": "palette"}, o)
        self.assertIsInstance(mine[0]["colors"], list)

    def test_confetti_is_shot_more_than_once(self):
        _, events = self.make()
        self.assertGreaterEqual(sum(e["type"] == "confetti" for e in events), 2)

    def test_screen_strobes_are_few_slow_enough_and_apart(self):
        o, events = self.make()
        strobes = [e for e in events if e["type"] == "screen_strobe"]
        self.assertTrue(strobes)
        self.assertLessEqual(len(strobes), 3)
        self.assertTrue(all(e["rate"] <= 3 and e["dur"] <= 3000 for e in strobes))
        data = preset.export(self.map, events, o)
        data["events"].append({**next(e for e in data["events"] if e["type"] == "screen_strobe"), "time": strobes[0]["t"] / 1000 + 2})
        data["events"].sort(key=lambda e: e["time"])
        self.assertTrue(any("8 s apart" in x for x in preset.validate(data, o)[0]))

    def test_a_moment_can_be_switched_off(self):
        o, events = self.make()
        first = next(x for x in moments.plan(self.map, o) if x["kind"] == "confetti")
        _, without = self.make(moments={first["id"]: False})
        self.assertEqual(sum(e["type"] == "confetti" for e in without), sum(e["type"] == "confetti" for e in events) - 1)

    def test_lasers_show_several_colours_and_fluid_shapes(self):
        _, events = self.make()
        lasers = [e for e in events if e["type"] == "lasers" and e["value"] != "off"]
        self.assertTrue(any(e.get("colors") == "rainbow" for e in lasers))
        self.assertTrue({"wave", "circle", "bloom", "liquid"} & {e["value"] for e in lasers})
        _, plain = self.make(laser_colours="single")
        self.assertFalse(any("colors" in e for e in plain if e["type"] == "lasers"))

    def test_floor_tiles_hit_at_full_power_in_choruses(self):
        _, events = self.make()
        choruses = {s["id"] for s in self.map["sections"] if s["type"] in ("chorus", "drop")}
        floor = [e for e in events if e["type"] == "pattern" and e["groups"] == ["DANCE_FLOOR"] and e["section"] in choruses]
        self.assertTrue(all(e["intensity"] == 1.0 for e in floor))

    def test_screen_strobe_fills_the_whole_preview(self):
        events = [{"time": 1.0, "type": "screen_strobe", "duration": 2.0, "rate": 2}]
        lit, dark = preset.look_at(events, "#FF6A00", 1.05), preset.look_at(events, "#FF6A00", 1.3)
        self.assertTrue(lit["screen"]["on"])
        self.assertTrue(all(g["on"] for g in lit["groups"].values()))
        self.assertFalse(any(g["on"] for g in dark["groups"].values()))
        self.assertIsNone(preset.look_at(events, "#FF6A00", 3.5)["screen"])


def room_rises_per_second(data):
    """Most large jumps in whole-room brightness within any one second."""
    playback = preset.Playback([e for e in data["events"] if e["type"] != "strobe"], "#FF6A00")
    low, rises, t = 1.0, [], 0.0
    while t < data["track"]["duration"]:
        groups = playback.at(t)["groups"]
        level = sum(groups[g]["bright"] for g in quality.ROOM if groups[g]["on"]) / len(quality.ROOM)
        low = min(low, level)
        if level - low >= 0.2:
            rises.append(t)
            low = level
        t += 0.04
    return max((sum(a <= r < a + 1 for r in rises) for a in rises), default=0)


class PeakTests(unittest.TestCase):
    setUpClass = classmethod(ShowTests.setUpClass.__func__)
    tearDownClass = classmethod(ShowTests.tearDownClass.__func__)
    measure = ShowTests.measure

    def test_peak_show_stays_under_three_flashes_a_second(self):
        fx = {k: True for k in design.DEFAULTS["fx"]}
        _, data = self.measure(energy="peak", fx=fx, density="intense", max_major=3)
        self.assertLessEqual(room_rises_per_second(data), 3)
        self.assertTrue(all(e["rate"] <= 3 for e in data["events"] if e["type"] == "strobe"))

    def test_strobes_only_when_switched_on(self):
        _, data = self.measure(energy="peak", fx={**design.DEFAULTS["fx"], "strobes": False, "screen_strobe": False})
        self.assertFalse(any(e["type"] in ("strobe", "screen_strobe") for e in data["events"]))

    def test_a_fifteen_minute_track_still_fits_the_game(self):
        long = copy.deepcopy(self.map)
        one = long["track"]["duration_ms"]
        times = 900000 // one + 1
        keep = lambda items, key: [x for x in items if x[key] < 899000]
        for k in ("beats_ms", "downbeats_ms"):
            long[k] = [t + i * one for i in range(times) for t in self.map[k] if t + i * one < 900000]
        for k, keys in (("bars", ("start", "end")), ("drums", ("t",)), ("vocals", ("start", "end"))):
            long[k] = keep([{**x, **{a: x[a] + i * one for a in keys}} for i in range(times) for x in self.map[k]], keys[0])
        long["sections"] = keep([{**x, "start": x["start"] + i * one, "end": x["end"] + i * one, "id": x["id"] + 100 * i} for i in range(times) for x in self.map["sections"]], "start")
        long["sections"][-1]["end"] = long["track"]["duration_ms"] = 900000
        long["bass"]["level"] = self.map["bass"]["level"] * times
        o = copy.deepcopy(design.DEFAULTS)
        o.update(energy="peak", density="intense", fx={k: True for k in o["fx"]}, max_major=3)
        data = preset.export(long, design.generate(long, o), o)
        self.assertEqual(preset.validate(data, o)[0], [])


if __name__ == "__main__":
    unittest.main()
