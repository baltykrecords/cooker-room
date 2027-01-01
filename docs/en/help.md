# When something is off

[← Read-me](../../README.md) · **English** · [Po polsku](../pl/help.md)

## Problems
| Problem | What to do |
|---|---|
| A bridge or verse recognised as a chorus | **Sections** → change **Type**. The show rebuilds itself. |
| Lights off the rhythm | **Music**: **First beat here**, **Half/Double time**, **Beats ±10 ms**. |
| Bars start one beat early or late | **Music**: **+1 beat** or **−1 beat**. |
| The game rejects the preset | The place has old scripts: see [In the game](game.md#what-the-place-needs). |
| No fire or confetti | Check that **Sections** has a chorus/drop with high confidence (or set one yourself) and that the effect is on in **Effects**. |
| Too much of everything | **Density: Minimal**, **Energy: Relaxed**, untick moments in **Special effects**. |
| No strobes, please | **Remove strobes** on the card after analysis, or untick **Strobe lamps** and **Full-screen strobe**. |
| Bottom of the window not visible | Maximise the window and drag the horizontal divider between preview and timeline. |
| A project from an older version | It keeps the old effect settings. To get the new features, open the song with **Open track** (quick; results are cached). |

## What the program can and cannot recognise
| Element | Method | Trust |
|---|---|---|
| Beats, bars | Beat This! | good; check by ear |
| Vocals, piano, bass, drums | Spleeter separation, helped by musicnn | fairly good |
| Kick, snare, hi-hat | signal analysis on the drum stem | approximate |
| Synth, guitar, strings, background | musicnn | weak to medium |
| Chords, key | chroma templates | rough |
| Song parts (including pre-chorus and bridge) | rules, **not** an AI model: energy, rhythm, vocals, repeating melody | medium; can be wrong, especially in hip-hop |
| Electric piano, backing vocals | **not recognised** | |

More on the measurements: [VALIDATION.md](../VALIDATION.md). Preset format: [PRESET_FORMAT.md](../PRESET_FORMAT.md).
