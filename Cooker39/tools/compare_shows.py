"""Compare two shows made from the same Musical Map.

    python -m tools.compare_shows map.json old_preset.json new_preset.json OUTPUT_FOLDER

Writes comparison.md, activation.png and the new show's event timeline (events.csv).
"""
import csv
import json
import os
import sys
from pathlib import Path

from cooker import preset, quality
from cooker.design import LABELS
from cooker.ui.common import fmt

MAJOR = {"flame_burst", "co2", "sparks", "confetti", "strobe", "flash"}


def clock(seconds):
    return f"{int(seconds // 60)}:{int(seconds % 60):02d}"


def window(timeline, samples, a, b):
    """Average groups lit and room fullness between two times."""
    idx = [i for i, t in enumerate(timeline["t"]) if a <= t < b]
    if not idx:
        return 0.0, 0.0
    lit = sum(sum(samples[i]["bright"][g] > 0.18 for g in quality.ROOM) for i in idx) / len(idx)
    return lit, sum(timeline["density"][i] for i in idx) / len(idx)


def response(data, t):
    """What happens in the half second around a section change."""
    out = []
    for e in data["events"]:
        if t - 0.3 <= e["time"] <= t + 0.4:
            if e["type"] in MAJOR:
                out.append(e["type"].replace("_", " ") + (f" ({e['value'].lower()})" if "value" in e else ""))
            elif e["type"] == "pulse" and e["groups"] == ["BLINDERS"]:
                out.append("blinder hit")
            elif e["type"] == "movement":
                out.append(f"movers {e['pattern']}")
    return ", ".join(dict.fromkeys(out)) or "colour and level change only"


def patterns_between(data, a, b):
    seen = {}
    for e in data["events"]:
        if e["type"] == "pattern" and e["time"] < b and e["time"] + e["duration"] > a:
            for g in e["groups"]:
                seen.setdefault(g, []).append(e["pattern"])
    return seen


def render(folder, shows, sections):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication, QLabel, QVBoxLayout, QWidget
    from cooker.ui.common import STYLE
    from cooker.ui.insight import Activation
    app = QApplication.instance() or QApplication([])
    app.setStyleSheet(STYLE)
    page = QWidget()
    layout = QVBoxLayout(page)
    for title, timeline in shows:
        layout.addWidget(QLabel(title))
        chart = Activation()
        chart.setMinimumSize(1180, 360)
        chart.show_data(timeline, sections)
        layout.addWidget(chart)
    page.resize(1200, 790)
    page.grab().save(str(Path(folder) / "activation.png"))


def main(map_path, old_path, new_path, folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    music = json.loads(Path(map_path).read_text(encoding="utf-8"))
    old, new = (json.loads(Path(p).read_text(encoding="utf-8")) for p in (old_path, new_path))
    results = {name: (quality.evaluate(d, music), quality.sample(d), d) for name, d in (("3.0", old), ("3.1", new))}
    sections = music["sections"]
    md = [f"# {music['track']['name'].replace('_', ' ')}: lighting show, 3.0 against 3.1", "",
          "Both shows are built from the same analysis, both on Balanced. Numbers come from simulating the preset with the game's",
          "playback rules. They describe activity and variation. They do not say whether it looks good.", "",
          "## Overall", "", "| Measure | 3.0 | 3.1 |", "|---|---|---|"]
    rows = (("Events", None), ("Fixture groups lit, average", "groups_active_average"), ("Room fullness, 0-1", "brightness_average"),
            ("Contrast over time", "brightness_variation"), ("Composition changes per minute", "composition_changes_per_minute"),
            ("Longest unchanged stretch, s", "longest_static_s"), ("Seconds nearly empty", "empty_seconds"), ("Chorus lift, times brighter", "drop_contrast"),
            ("Phrases identical to the previous one", "repeated_phrases"), ("Fixture groups used", "groups_used"), ("Flashes per minute", "flashes_per_minute"),
            ("Flames, CO2 and similar", "major_effects"))
    for label, key in rows:
        values = [len(results[v][2]["events"]) if key is None else results[v][0][0][key] for v in ("3.0", "3.1")]
        md.append(f"| {label} | {values[0]} | {values[1]} |")
    md += ["", "## Fixture activation and density over time", "", "![activation](activation.png)", "",
           "## Section by section", "", "| Time | Section | Groups lit 3.0 → 3.1 | Fullness 3.0 → 3.1 | 3.1 response at the start |", "|---|---|---|---|---|"]
    for s in sections:
        a, b = s["start"] / 1000, s["end"] / 1000
        (lo, lf), (nl, nf) = (window(results[v][0][2], results[v][1], a, b) for v in ("3.0", "3.1"))
        md.append(f"| {clock(a)}-{clock(b)} | {s['name']} | {lo:.1f} → {nl:.1f} | {lf:.2f} → {nf:.2f} | {response(new, a)} |")
    md += ["", "## Examples of the difference", ""]
    chorus = [s for s in sections if s["type"] in ("chorus", "drop")]
    for s in chorus[:2]:
        a, b = s["start"] / 1000, s["end"] / 1000
        md.append(f"**{s['name'].capitalize()} at {clock(a)}**")
        for name, data in (("3.0", old), ("3.1", new)):
            used = patterns_between(data, a, b)
            text = "; ".join(f"{LABELS[g]}: {' → '.join(dict.fromkeys(p))}" for g, p in used.items()) or "no patterns"
            md.append(f"- {name} runs patterns on {len(used)} groups. {text}.")
        md.append("")
    md += ["## What still looks weak in 3.1", ""]
    result, issues, timeline = results["3.1"][0]
    samples = results["3.1"][1]
    fullness = sorted((window(timeline, samples, s["start"] / 1000, s["end"] / 1000)[1], s) for s in sections)
    md.append("- Flagged by the checker: " + ("; ".join(x[3] for x in issues) if issues else "nothing (no stretch over its limits)") + ".")
    md.append("- Emptiest sections: " + ", ".join(f"{s['name']} at {clock(s['start'] / 1000)} ({f:.2f})" for f, s in fullness[:3]) + ".")
    keys, previous, start, longest = [], None, 0.0, []
    for x in samples:
        key = (x["composition"][0], frozenset(quality.running_patterns(new, x["t"])))
        if key != previous:
            if previous is not None:
                longest.append((x["t"] - start, start))
            previous, start = key, x["t"]
    md.append("- Longest stretches with the same movement and patterns: " + ", ".join(f"{d:.0f} s from {clock(t)}" for d, t in sorted(longest, reverse=True)[:3]) + ".")
    for i, later in enumerate(chorus[1:], 1):
        first = chorus[0]
        span = min(first["end"] - first["start"], later["end"] - later["start"]) / 1000
        steps = [k * 2.5 + 1 for k in range(int(span // 2.5))]
        same = sum(quality.running_patterns(new, first["start"] / 1000 + k) == quality.running_patterns(new, later["start"] / 1000 + k) for k in steps)
        md.append(f"- Chorus at {clock(later['start'] / 1000)} repeats the first chorus's patterns in {same} of {len(steps)} checked bars.")
    md += ["- The checker cannot judge taste, timing feel against the music, or how it looks in Roblox. Those need watching.", ""]
    (folder / "comparison.md").write_text("\n".join(md), encoding="utf-8")
    with open(folder / "events.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["time", "type", "groups", "pattern_or_value", "duration_s", "intensity", "colour", "triggers"])
        for e in new["events"]:
            writer.writerow([fmt(e["time"] * 1000), e["type"], " ".join(e.get("groups", [])), e.get("pattern", e.get("value", e.get("effect", ""))),
                             e.get("duration", ""), e.get("intensity", ""), e.get("color", ""), len(e.get("times", []))])
    render(folder, [("3.0 (Balanced)", results["3.0"][0][2]), ("3.1 (Balanced)", results["3.1"][0][2])], sections)
    print("\n".join(md))


if __name__ == "__main__":
    main(*sys.argv[1:5])
