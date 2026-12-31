"""Compare analysers on the synthetic set:  python -m tests.evaluate [--old path/to/old-analyzer.html]"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

from cooker import models, pipeline
from tests import synth

OLD_JS = r"""
const fs=require('fs');const html=fs.readFileSync(process.argv[2],'utf8');
const core=html.split('<script>')[1].split('</script>')[0];
const lib=new Function(core+';return {listen,interpret,SR};')();
(async()=>{const raw=fs.readFileSync(process.argv[3]);const s=new Float32Array(raw.buffer,raw.byteOffset,raw.length/4);
const a=await lib.listen(s,{});const m=lib.interpret(a,{});
console.log(JSON.stringify({bpm:m.bpm,beats:m.beats.map(x=>x*1000),kicks:m.hits.kick.map(x=>x.t*1000)}));})();
"""


def score(found, truth, tolerance=70):
    found, truth = np.array(found, float), np.array(truth, float)
    if not len(found) or not len(truth):
        return 0.0
    recall = np.mean([np.min(np.abs(found - t)) <= tolerance for t in truth])
    precision = np.mean([np.min(np.abs(truth - f)) <= tolerance for f in found])
    return float(2 * precision * recall / (precision + recall + 1e-9))


def main():
    old = sys.argv[sys.argv.index("--old") + 1] if "--old" in sys.argv else None
    rows = []
    with tempfile.TemporaryDirectory() as folder:
        for name in synth.CASES:
            path, beats, kicks = synth.write(folder, name)
            truth_ms = [b * 1000 for b in beats]
            true_bpm = 60 / float(np.median(np.diff(beats)))
            results = {}
            _, m = pipeline.analyze(path, {"device": "cpu"})
            results["current"] = (m["tempo"]["bpm"], m["beats_ms"], [h["t"] for h in m["drums"] if h["type"] == "kick"])
            if old:
                from cooker import audio, dsp
                raw = Path(folder) / "x.raw"
                audio.load(path).mono(dsp.SR).astype("<f4").tofile(raw)
                script = Path(folder) / "old.js"
                script.write_text(OLD_JS)
                r = json.loads(subprocess.check_output(["node", str(script), old, str(raw)]))
                results["2.0 browser"] = (r["bpm"], r["beats"], r["kicks"])
            for version, (bpm, found, found_kicks) in results.items():
                rows.append((name, version, true_bpm, bpm, score(found, truth_ms), score(found_kicks, [k * 1000 for k in kicks])))
                print(f"{name:30} {version:16} bpm {bpm:7.2f} (true {true_bpm:6.1f})  beat F {rows[-1][4]:.2f}  kick F {rows[-1][5]:.2f}", flush=True)
    for version in sorted({r[1] for r in rows}):
        part = [r for r in rows if r[1] == version]
        print(f"AVERAGE {version:16} beat F {np.mean([r[4] for r in part]):.3f}  kick F {np.mean([r[5] for r in part]):.3f}  "
              f"tempo within 0.5 BPM: {sum(abs(r[2] - r[3]) < 0.5 for r in part)}/{len(part)}")


if __name__ == "__main__":
    main()
