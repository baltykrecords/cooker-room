import unittest
from types import SimpleNamespace
from cooker import timing, stagefx, preset

class Four(unittest.TestCase):
    def test_sparse_evidence(self):
        self.assertEqual(timing.bar_phase(list(range(40)),[1,1,2],4,SimpleNamespace(separated=False),[]),1)

    def test_motion_fields(self):
        for mode in stagefx.LASERS:
            e=dict(type="lasers",time=0,value="fan",stage=mode,lift=1,blendBeats=1)
            data=dict(format=preset.FORMAT,version=4,track=dict(name="test",duration=8,bpm=120),events=[e])
            self.assertFalse(preset.validate(data)[0])
            e["lift"]=5
            self.assertTrue(preset.validate(data)[0])

    def test_cycle_and_cut(self):
        m=dict(track=dict(duration_ms=8000),tempo=dict(bpm=120),beats_ms=list(range(0,8000,500)),
               sections=[dict(id=1,type="build",start=0,end=8000)])
        cues=[dict(type="lasers",t=t,value="fan",section=1,stage="wall",cycle=16,spread=1) for t in (0,1000,4000)]
        stagefx.phrases(cues,m,dict(studio_fx=True,density="balanced"))
        self.assertEqual([e["cycle"] for e in cues],[8,8])
