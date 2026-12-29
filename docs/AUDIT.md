# Phase 1: audit of the previous analyser (2.0)

A single self-contained HTML page, plain JavaScript, no dependencies, running in the browser.

| Area | 2.0 | Problem | 3.0 |
|---|---|---|---|
| Loading | Web Audio decode | browser only | libsndfile |
| Beats | onset comb / dynamic programming | half-beat errors (put the first beat of the test R&B song 0.3 s late) | Beat This! plus exact grid fit |
| Drums | band thresholds on a median-filtered mix | bass and hats leak into hits | same ideas on a separated drum stem |
| Vocals | optional stem or manual marks | nothing by default | vocal stem |
| Sections | novelty + rules | | novelty + rules with vocals, timbre, neutral fallback |
| Show | 4-level designer in JS | | ported to Python, confidence gating, per-section regeneration |
| Editor | timeline, inspector, palettes | no multi-field editing of project | kept and extended, project files |
| Export | COOKER_LIGHTING_PRESET v3 | | **unchanged**, so the Roblox game needs no update |

Kept: all of loading, tempo, drums, sections, palettes, density, fixture groups, effects, timeline, manual editing,
preset export. Removed: stem upload boxes (separation is built in) and the hold-V vocal marking.

How it talks to Roblox: the operator pastes the preset text into Control → Music sync. The game validates it as data
and never runs it as code.
