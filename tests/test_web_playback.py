"""The browser preview (cooker/web/static/playback.js) must show the same lights as the desktop preview.

The same events are played through preset.Playback + Stage.level and through the JavaScript port, moment by moment, and every
light's colour and brightness is compared. Needs Node.js and PySide6:  python -m unittest tests.test_web_playback"""
import copy
import json
import os
import random
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from cooker import design, editing, pipeline, preset, stagefx  # noqa: E402
from tests import synth  # noqa: E402

try:
    from cooker.ui.stage import Stage
except ImportError as error:  # pragma: no cover
    raise unittest.SkipTest(f"needs PySide6: {error}")

MODULE = Path(__file__).resolve().parents[1] / "cooker" / "web" / "static" / "playback.js"
SCRIPT = """
import { readFileSync } from "node:fs";
const source = readFileSync(process.argv[2], "utf8");
const { Playback, level } = await import("data:text/javascript," + encodeURIComponent(source));
const data = JSON.parse(readFileSync(0, "utf8"));
const player = new Playback(data.events, data.color, data.groups);
const out = data.times.map((t) => {
  const s = player.at(t);
  const lights = {};
  for (const g of data.groups) lights[g] = (data.fixtures[g] || []).flatMap((item) => [false, true].map((calm) => level(s, g, item, t, calm, data.bpm)));
  return { lights, move: s.move, fan: s.fan, smoke: s.smoke, laser: s.laser, laser_colors: s.laser_colors, laser_cue: s.laser_cue, flame_mode: s.flame_mode, fog: s.fog, screen: s.screen,
           fire: s.fire, ball: s.ball, flame: s.flame, co2: s.co2, confetti: s.confetti, confetti_color: s.confetti_color, flame_color: s.flame_color, fire_color: s.fire_color, ball_color: s.ball_color, sparks: s.sparks };
});
process.stdout.write(JSON.stringify(out));
"""


def extra_events(duration, rng):
    """Every kind of event at least a few times, including ones the generator rarely uses."""
    groups = [g for g in design.GROUPS]
    out = []
    for n in range(120):
        t = rng.randrange(0, max(1, duration - 6000))
        some = rng.sample(groups, rng.randrange(1, 4)) if n % 5 else ["ALL"]
        kind = ["set_color", "set_intensity", "effect", "fade", "fade", "pattern", "pattern", "pulse", "flash", "strobe", "screen_strobe",
                "group_disable", "group_enable", "fog", "fire", "mirrorball", "smoke", "lasers", "fan_speed", "flame_burst", "co2", "confetti",
                "sparks", "movement"][n % 24]
        e = {"id": 100000 + n, "t": t, "type": kind, **copy.deepcopy(editing.TEMPLATES.get(kind, {}))}
        if "groups" in e or kind.startswith("group_"):
            e["groups"] = some
        if kind in ("set_color", "fade", "pulse", "flash", "pattern") and rng.random() < 0.7:
            e["color"] = f"#{rng.randrange(1 << 24):06X}"
        if kind == "pattern":
            e["pattern"] = rng.choice(design.PATTERNS)
            if rng.random() < 0.3:
                e["fixtures"] = [1, 2, 4]
        if kind == "effect":
            e["effect"] = rng.choice(design.EFFECTS)
        if kind in ("pattern", "lasers", "movement") and rng.random() < 0.8:
            if kind == "pattern":
                e["groups"] = [rng.choice([g for groups in stagefx.GROUPS.values() for g in groups])]
            e.update(stage=rng.choice(stagefx.choices(e)), direction=rng.choice((-1, 1)))
        if kind in design.TINTED and rng.random() < 0.6:
            e["color"] = rng.choice(("#22D3EE", "#FF2010"))
        if kind == "flame_burst":
            e["value"] = rng.choice(design.FLAMES)
        if kind == "screen_strobe":
            e["dur"] = 900
        out.append(e)
    return out


class Preview(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "needs Node.js")
    def test_same_light_at_every_moment(self):
        with tempfile.TemporaryDirectory() as folder:
            path, _, _ = synth.write(folder, "two drops 132")
            os.environ["COOKER_CACHE"] = folder
            try:
                _, music_map = pipeline.analyze(path, {"device": "cpu"})
            finally:
                del os.environ["COOKER_CACHE"]
            script = Path(folder) / "play.mjs"
            script.write_text(SCRIPT, encoding="utf-8")
            rng = random.Random(7)
            settings = copy.deepcopy(design.DEFAULTS)
            settings.update(density="intense", energy="peak")
            settings["fx"] = {k: True for k in settings["fx"]}
            settings["moments"] = {}
            generated = editing.compose(music_map, settings)
            for e in generated:
                e.pop("off", None)  # suggestions too, so that the big effects are played
            for n, e in enumerate(generated):
                e["id"] = n + 1
            duration = music_map["track"]["duration_ms"]
            for label, events in (("generated", generated), ("with every kind of event", generated + extra_events(duration, rng))):
                events = sorted(events, key=lambda e: e["t"])
                wire = preset.export(music_map, events, settings)["events"]
                color = design.palette(settings)[0]
                times = [i * 0.047 for i in range(int(duration / 47))]
                times += [rng.uniform(0, duration / 1000) for _ in range(150)]  # jumping back and forth, too
                data = {"events": wire, "color": color, "groups": design.GROUPS, "fixtures": editing.FIXTURES, "times": times, "bpm": 132}
                done = subprocess.run(["node", str(script), str(MODULE)], input=json.dumps(data), capture_output=True, text=True, timeout=300)
                self.assertEqual(done.returncode, 0, done.stderr[-2000:])
                self.compare(label, wire, color, times, json.loads(done.stdout))

    def compare(self, label, wire, color, times, theirs):
        player = preset.Playback(wire, color)
        stages = [SimpleNamespace(calm=calm, bpm=132) for calm in (False, True)]
        kinds = {e["type"] for e in wire}
        lit = 0
        for t, other in zip(times, theirs):
            state = player.at(t)
            for group in design.GROUPS:
                got = iter(other["lights"][group])
                for item in editing.FIXTURES.get(group, []):
                    for stage in stages:
                        mine_color, mine = Stage.level(stage, state, group, item, t)
                        their_color, their = next(got)
                        if mine_color.lower() != their_color.lower() or abs(mine - their) > 1e-9:
                            self.fail(f"{label}: {group} at {t:.3f}s calm={stage.calm}: desktop {mine_color} {mine}, browser {their_color} {their}")
                        lit += mine > 0.05
            for key in ("fan", "smoke", "laser", "laser_colors", "laser_cue", "flame_mode", "confetti_color", "flame_color", "fire_color", "ball_color", "fog", "screen", "fire", "ball"):
                self.assertEqual(state[key], other[key], f"{label}: {key} at {t:.3f}s")
            for key in ("flame", "co2", "confetti", "sparks"):
                self.assertAlmostEqual(state[key], other[key], 7, f"{label}: {key} at {t:.3f}s")
            self.assertEqual(state["move"].get("pattern"), other["move"].get("pattern"))
        self.assertGreater(lit, 1000, f"{label}: the comparison saw almost no light")
        self.assertGreater(len(kinds), 8, label)
        print(f"{label}: {len(wire)} events, {len(times)} moments, {len(kinds)} kinds of event: same")


if __name__ == "__main__":
    unittest.main()
