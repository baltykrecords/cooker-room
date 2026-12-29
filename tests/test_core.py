"""Run with:  python -m unittest discover tests"""
import copy
import unittest

from cooker import design, models, pipeline, preset, quality
from cooker.ui.common import fmt, parse_time
import tempfile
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
        banned = {"flame_burst", "co2", "sparks", "confetti", "strobe", "smoke", "mirrorball"}
        self.assertFalse(banned & {e["type"] for e in events})
        self.assertTrue(all(e["value"] == "off" for e in events if e["type"] == "lasers"))

    def test_mirror_ball_needs_permission(self):
        fx = {**design.DEFAULTS["fx"], "mirror": True}
        self.assertNotIn("mirrorball", {e["type"] for e in self.show(fx=fx)[1]})
        self.assertIn("mirrorball", {e["type"] for e in self.show(fx=fx, auto_mirror=True)[1]})

    def test_low_confidence_gets_no_major_effects(self):
        fx = {k: True for k in design.DEFAULTS["fx"]}
        _, events = self.show(fx=fx, high_confidence=1.01)
        self.assertFalse({"flame_burst", "co2", "sparks", "confetti", "strobe"} & {e["type"] for e in events})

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
        lowest = min(keys, key=lambda e: e["fixtures"][0])
        highest = max(keys, key=lambda e: e["fixtures"][0])
        self.assertLess(lowest["fixtures"][-1], highest["fixtures"][0])

    def test_the_room_goes_dark_when_the_band_stops(self):
        data = self.show()
        self.assertTrue(any(e["type"] == "fade" and e["time"] == 16.0 and e.get("intensity") == 0 for e in data["events"]))

    def test_following_can_be_switched_off(self):
        self.assertFalse(any("fixtures" in e for e in self.show(follow=False)["events"]))


class SafetyTests(unittest.TestCase):
    setUpClass = classmethod(ShowTests.setUpClass.__func__)
    tearDownClass = classmethod(ShowTests.tearDownClass.__func__)
    measure = ShowTests.measure

    def test_unsure_sections_get_no_blinders_or_strobes(self):
        fx = {k: True for k in design.DEFAULTS["fx"]}
        _, data = self.measure(fx=fx, high_confidence=1.01)
        banned = {"flame_burst", "co2", "sparks", "confetti", "strobe"}
        self.assertFalse(banned & {e["type"] for e in data["events"]})
        self.assertFalse(any(e["type"] == "pulse" and e["groups"] == ["BLINDERS"] for e in data["events"]))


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
        _, data = self.measure(energy="peak")
        self.assertFalse(any(e["type"] == "strobe" for e in data["events"]))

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
