import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from cooker.studio import Clock, decode, target


class StudioTests(unittest.TestCase):
    track = dict(name="Go", duration_ms=120000)
    sample = dict(name="Go", stamp=100000, duration=120, loaded=True, playing=True, at=10)
    prefix = b"[FLog::CreatorOutput] COOKER_CLOCK_37 "

    def test_seek_offset_and_pause(self):
        self.assertEqual(target(self.sample, self.track, -80, 100.25), ("Playing", True, 10170))
        paused = dict(self.sample, playing=False)
        self.assertEqual(target(paused, self.track, 300, 103), ("Paused", False, 10000))
        self.assertEqual(target(dict(paused, at=0), self.track, 0, 100), ("Ready", False, 0))

    def test_disconnected_or_wrong_track(self):
        for packet in [None, dict(self.sample, name="Other"), dict(self.sample, duration=105),
                       dict(self.sample, loaded=False)]:
            self.assertEqual(target(packet, self.track, 0, 101)[1:], (False, 0))

    def test_invalid_or_stale_log(self):
        for data in [b"{}", b"{", b"[]", json.dumps(dict(self.sample, at=float("nan"))).encode()]:
            self.assertIsNone(decode(self.prefix+data, 100))
        self.assertIsNone(decode(self.prefix+json.dumps(self.sample).encode(), 106))

    def test_partial_lines_and_timeout(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"local_Studio_001_last.log"
            sample = dict(self.sample, stamp=int(time.time()*1000))
            p.write_bytes(b"other\n"+self.prefix)
            clock = Clock(Path(d))
            try:
                self.assertIsNone(clock.read())
                with p.open("ab") as f:
                    f.write(json.dumps(sample).encode()+b"\n")
                self.assertEqual(clock.read(), sample)
                with patch("cooker.studio.time.time", return_value=time.time()+6):
                    self.assertIsNone(clock.read())
            finally:
                clock.close()
