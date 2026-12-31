import unittest
from cooker import design
import test_core


class DirectionTests(unittest.TestCase):
    def test_voice_does_not_drive_tiles(self):
        data = test_core.FollowTests().show(mapping={"vocals":"DANCE_FLOOR"})
        tiles = [e for e in data["events"] if e["type"]=="pattern"
                 and e["groups"]==["DANCE_FLOOR"]]
        self.assertTrue(tiles)
        # Bass every 2 seconds, voice every second in the fixture.
        for e in tiles:
            for dt in e["times"]:
                self.assertEqual(round((e["time"]+dt)*1000)%2000, 1000)

    def test_laser_phrases(self):
        m = {"sections":[dict(id=1,type="verse",start=0,end=30000,energy=.4)],
             "tempo":{"bpm":120}, "bars":[{"start":t} for t in range(0,30000,2000)]}
        events = [dict(t=0,section=1,type="lasers",value="sweep")]
        design._style_lasers(events,m,design.merged_settings({}))
        self.assertEqual([e["t"] for e in events],[0,8000,16000,24000])
        self.assertTrue(all("colors" not in e for e in events))
        self.assertTrue(all(a["value"]!=b["value"] for a,b in zip(events,events[1:])))

    def test_default_palette_is_stable(self):
        o = design.merged_settings({})
        self.assertEqual(o["calm_colours"],"palette")
        for kind in ("verse","intro","drop","build"):
            self.assertEqual(design.section_palette({"type":kind},o),design.palette(o))
