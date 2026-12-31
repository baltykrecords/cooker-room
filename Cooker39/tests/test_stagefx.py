from unittest.mock import patch
import unittest
from cooker import preset, stagefx, design, rig


class StageFX(unittest.TestCase):
    def setUp(self):
        self.m = dict(track=dict(duration_ms=12000,name="Test"),tempo=dict(bpm=120),
                      beats_ms=[0,500,1000,1600],bars=[],sections=[
                          dict(id=1,start=0,end=12000,type="drop",name="Drop")],
                      drums=[dict(t=i*500,type="kick",confidence=.9) for i in range(10)])
        self.o = design.merged_settings({"palette":"Cooker Room"})
        self.events = [dict(t=0,type="lasers",value="fan",section=1),
                       dict(t=0,type="movement",pattern="circle",section=1)]

    def test_arrange(self):
        stagefx.arrange(self.events,self.m,self.o,1,"#FFFFFF")
        self.assertEqual(self.events[-1]["stage"],"ring")
        self.assertIn(self.events[0]["stage"],stagefx.LASERS)
        self.assertIn(self.events[1]["stage"],stagefx.HEADS)

    def test_off(self):
        self.o["studio_fx"]=False
        stagefx.arrange(self.events,self.m,self.o,1,"#FFFFFF")
        self.assertFalse(any("stage" in e for e in self.events))

    def test_beat(self):
        times = stagefx.grid(self.m,self.o)
        self.assertAlmostEqual(stagefx.beat(times,120,1.3),2.5)
        self.assertAlmostEqual(stagefx.beat([],120,1.3),2.6)

    def test_wire(self):
        e = dict(self.events[0],stage="cage",banks={"side":"base"},cycle=8,spread=.8,direction=-1)
        with patch("cooker.preset.tune"):
            data = preset.export(self.m,[e],self.o)
        self.assertFalse(preset.validate(data)[0])
        self.assertEqual(data["track"]["beatSeconds"][-1],1.6)
        _,events = preset.import_preset(preset.dumps(data))
        self.assertEqual(preset.to_wire(events[0]),data["events"][0])
        data["events"][0]["banks"]["corners"]="wall"
        self.assertTrue(preset.validate(data)[0])

    def test_geometry(self):
        u=rig.units([(0,0)])[0]
        for mode in stagefx.GROUPS:
            self.assertTrue(0 <= stagefx.weight({"stage":mode},u,.5) <= 1)
        self.assertEqual(stagefx.weight({"stage":"ring"},u,0),1)
