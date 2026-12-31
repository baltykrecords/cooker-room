import unittest

import numpy as np

from cooker.ui.player import Player


class Volume(unittest.TestCase):
    def test_volume_changes_only_what_is_heard(self):
        p = Player()
        p.load(np.ones((1000, 2), dtype=np.float32), 1000)
        p.playing = True
        for volume, heard in ((1.0, 1.0), (0.5, 0.25), (0.0, 0.0)):
            p.volume, p.pos = volume, 0.0
            out = np.zeros((100, 2), dtype=np.float32)
            p._callback(out, 100)
            self.assertTrue(np.allclose(out, heard))
            self.assertEqual(p.pos, 100)
        self.assertEqual(float(p.data.max()), 1.0)
