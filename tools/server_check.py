"""Runs the engine the way a server would (no window) and reports time and memory:
    python tools/server_check.py track.wav
"""
import platform
import resource
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cooker import design, ml, pipeline, preset, quality  # noqa: E402

start = time.time()
_, music_map = pipeline.analyze(sys.argv[1], {"device": "cpu"})
settings = design.merged_settings({})
events = design.generate(music_map, settings)
if settings["quality_pass"] and settings["mode"] != "manual":
    better, _ = quality.improve(events, music_map, settings)
    if design.fits(better):
        events = better
data = preset.export(music_map, events, settings)
errors, _ = preset.validate(data, settings)
ran = [str(m).split(" (")[0] for m in music_map["analysis"]["models"]]
assert not errors, errors
assert ml.available() and any("Beat This" in m for m in ran), f"models did not run: {ran}"
assert "PySide6" not in sys.modules, "the engine pulled in the desktop interface"
print(f"OK {platform.machine()}: {data['track']['duration']:.0f} s track analysed in {time.time() - start:.0f} s, "
      f"peak memory {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1048576:.1f} GB, models: {', '.join(ran)}")
