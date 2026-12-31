import unittest

from cooker import design, timing


class MusicalTimeTests(unittest.TestCase):
    def test_isolated_duplicate(self):
        beats = list(range(0, 6000, 500))
        self.assertEqual(timing.clean_beats(sorted(beats+[2110])), (beats, [2110]))

    def test_faster_section_and_manual_review(self):
        beats = list(range(0, 6000, 500)) + list(range(6000, 12000, 375))
        m = dict(tempo=dict(bpm=120), beats_ms=beats.copy())
        self.assertEqual(timing.period(m, 9000), 375)
        self.assertEqual(timing.clean_beats(beats), (beats, []))
        m["beats_ms"].insert(5, 2100)
        self.assertIn(2000, list(timing.review(m)))
        self.assertEqual(m["beats_ms"][5], 2100)

    def test_pack_preserves_absolute_hits(self):
        a = dict(type="hits", t=150, section=1, groups=["PIXEL_TUBES"], times=[0, 250],
                 intensity=.8, dur=80)
        b = dict(a, t=700)
        merged = design._pack([a, b])
        self.assertEqual(merged[0]["times"], [0, 250, 550, 800])
        self.assertEqual(len(design._pack([a, dict(b, locked=True)])), 2)
        self.assertEqual(len(design._pack([a, dict(b, section=2)])), 2)
        self.assertEqual(a["times"], [0, 250])

    def test_screen_then_co2(self):
        m = dict(tempo=dict(bpm=120), sections=[dict(id=1, end=5000)])
        def cue(kind):
            return dict(section=1, type=kind, t=1000, dur=500)
        out = design._stage_cues([cue("lasers"), cue("screen_strobe"),
                                  cue("lasers"), cue("co2")], m)
        self.assertEqual(len(out), 3)
        self.assertEqual(out[-1]["t"], 1750)
