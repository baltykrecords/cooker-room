# Effects and figures

[← Read-me](../../README.md) · **English** · [Po polsku](../pl/effects.md)

## What happens when
| Effect | When |
|---|---|
| Fire through a whole chorus | The last chorus and every second one before it: every two bars another nozzle layout or stage fire. The other choruses only get a hit as they open; verses get no fire. |
| Confetti | The start of the last chorus, a second shot during it, and the first big chorus. |
| Spark fountains | Choruses without the long fire. |
| CO2 | As a chorus opens and then every eight bars of it, with single shots elsewhere. |
| Smoke | Almost everywhere in small amounts, more in choruses; it makes the beams visible. |
| Full-screen strobe | At most 3 times a song, at least 30 s apart (the game requires at least 8 s), about 2 s, on the beat, at most 3 flashes a second. |
| Floor fog | Intro, breakdown, bridge and the last chorus. |
| Mirror ball | Breakdown and bridge (without them, the longest verse). |
| Lasers | Flowing shapes in calm parts (liquid, circle, wave), many shapes and figures in choruses. One or two colours at a time, rainbow only in the final chorus (you can change it per part in [Sections](tabs.md#sections)). |
| Floor tiles | Outside the calm parts they hit at full power. |
| Verses with few drum hits | If the floor is calm, movement appears on the ceiling, walls or heaters. The floor never follows the voice. |

**Warning:** flashing lights can trigger epileptic seizures. The limit of 3 flashes a second lowers the risk but does
not remove it. Warn your guests. In the game everyone can switch on **Reduce Flash** (then the full-screen strobe and
the strobe hits do not appear).

## Figures
The program adds figures by itself when **Design → Studio FX** is on. To choose one yourself:

1. Click an active **lasers** event in a chorus on the timeline. If it is **off**, give it a laser mode first.
2. In **Inspector → Studio figure** pick a figure.
3. To compare, press **Pin A** before the change and **View A** after it.

Turning **Studio FX** off only stops new ones from being added. Imported events and your own edits keep theirs.
Old presets have no figures: **Import preset** keeps them as they were, so for a new show start from the audio file.

| Figure | What it does |
|---|---|
| **Wall** | A sheet of beams rises and falls during a build. |
| **Vortex** | Beams rotate around an axis. Try an eight-beat cycle with **Side** set to **base** and **Rear** to **wall**. |
| **Cage** | Corner beams frame the floor. Try it when the bass comes in. |
| **Punch** | Fans open sharply every two beats. The pulse stays on that interval even when you change **Cycle**. |
| **Scissors** | Two sheets of beams cross each other like blades. |
| **Ceiling** | A flat sheet of beams sweeps overhead. |
| **Helix** | Two spirals turn in opposite directions. |
| **Bloom** | A narrow bundle opens into a wide fan. |
| **Focus**, **Arch**, **Pendulum** | Moving heads converge and open, form an arch or swing across the room. Select a **movement** cue. |
| **Ring**, **Runway** | A ring travels across the dance floor or a stripe sweeps along the floor or floor LEDs. Automatic accents start on a kick and need a gap between patterns. |
| **Heat**, **Reactor**, **Comet** | A wave on heaters or main ceiling LEDs, rotating fan lights or a trail on pixel tubes. Select one compatible group in a **pattern** cue. |
| **Inward Sweep**, **Stage Echo** | Flames move in from the sides or travel out from the stage. Use **flame_burst → Setting**. Automatic sequences reuse existing burst times. |

## Motion and colour
- **Cycle** sets 2–64 beats per cycle. Eight beats take four seconds at 120 BPM. **Direction** reverses travel. Laser **Spread** and **Lift** (height) range from 0.5 to 1.4.
- **Blend** sets how long the lasers take to change from one figure to the next, from 0.15 to 4 beats.
- **Front**, **Side**, **Rear** and **Corners** can override the main figure. **auto** inherits it and **base** uses the underlying pattern. Corners support only **cage** as an added figure.
- **Laser colours → Solo / duo, rainbow finale** limits colour changes through most of the track. Use **One colour** to judge movement in isolation.
- For spatial patterns, **hold** controls travel time and **step** or **times** controls the next start. Try two seconds for both hold and step.

## Example shows
[`Pokazy/`](../../Pokazy/) holds ready shows (JSON, without music). `00-Laser-Lab` needs no song: Wall, Vortex, Cage, Punch,
Scissors, Ceiling, Helix and Bloom for 8 seconds each, then a finale. The others need the same recording, starting at the
same moment. In **2 Die 4** look for Wall around 0:22 and Vortex at 0:25.7. Shows may contain intense flashes.
