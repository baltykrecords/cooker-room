# Tabs (right side)

[← Read-me](../../README.md) · **English** · [Po polsku](../pl/tabs.md)

[Inspector](#inspector) · [Sections](#sections) · [Special effects](#special-effects) · [Layers](#layers) · [Show quality](#show-quality) · [Design](#design) · [Effects](#effects) · [Colours](#colours) · [Music](#music) · [Analysis](#analysis) · [Performance](#performance)

## Inspector
Edits whatever you click on the timeline. With nothing selected: a list of types and **Add at cursor**.

| Field | For | Meaning |
|---|---|---|
| Type | everything | Kind of command (list below). |
| Start, End, Duration | most | When and for how long. |
| Transition | colour, brightness, fade | Transition time; 0 = instant. |
| Intensity | lights | Brightness in %. |
| Colour | lights | Colour; "section colour" = the colour of that part of the song. |
| Pattern and direction | pattern | The shape the lights run in. |
| Delay between steps, Repetitions | pattern | Step speed. **Use a fixed delay** replaces the steps taken from the music with even ones. |
| Each light stays on | pattern | How long each lamp stays lit. |
| Single lights | pattern | Specific lamps, e.g. `1-4,7` (counted from the left). |
| Path, Speed, Size | movement | Movement of the moving heads. |
| Effect, Speed | effect | A continuous group effect (pulse, wave, chase…). |
| Flashes per second | strobe, screen_strobe | 1–3. |
| Beam colours | lasers | **One colour**, **Rainbow**, **Palette colours**. |
| Setting | flame_burst, lasers, fan_speed, fire | Flame layout, laser mode, fan speed, kind of fire. |
| Studio figure | lasers, movement, pattern | One of the [figures](effects.md#figures); **base** keeps the plain pattern. Not offered for lasers that are **off**. |
| Direction, Cycle (beats) | events with a figure | Which way it travels; 2–64 beats per cycle. |
| Spread, Lift, Blend (beats) | lasers with a figure | Width, height, and how many beats the change of figure takes. |
| Front, Side, Rear, Corners | lasers with a figure | Another figure for some of the lasers. |
| Paper colour | confetti | One colour for this shot. |
| Fire, Strobe, Mirror ball colour | flame_burst, fire, strobe, screen_strobe, mirrorball | A colour of its own for this event; **Usual colour** takes it back. |
| Smoke (0-4) | smoke | Amount of smoke. |
| Mirror ball (0-1) | mirrorball | 0 hides the ball. |
| Floor fog (0-1) | fog | Fog on the floor. |
| Fixture groups | lights | Which lamp groups receive the command. |

With several events selected (Shift): **Move by**, **Intensity**, **Colour**, **Send to group** for all at once.
At the bottom you see where an event comes from: *Made by the generator*, *Your edit* (a rebuild leaves it alone),
*Disabled*, *Suggestion*.

Clicking an instrument bar shows: start, end, fade-in, activity, confidence, the "evidence" from the models and
**Delete segment** for when the program was wrong.

**Event types:** `pattern` (running lights), `pulse` (flash and fade), `hits` (hits on the rhythm), `fade` (smooth
change), `set_color`, `set_intensity`, `effect`, `flash` (short flash), `strobe` (strobe lamps), `screen_strobe`
(the whole room and screen flash), `movement` (moving heads), `lasers`, `mirrorball`, `smoke`, `fog` (floor fog),
`fan_speed`, `flame_burst` (floor nozzles), `fire` (stage fire: jets, columns, rings, finale), `co2`,
`sparks` (spark fountains), `confetti`.

## Sections
The parts of the song: intro, verse, pre-chorus, build, pre-drop, chorus, drop, breakdown, bridge, main, interlude,
transition, outro. The whole show depends on them, so check them.

A **pre-chorus** is a sung lead-in to the chorus: a short part between verse and chorus, or the end of a long verse
that returns before another chorus too. The lights rise as in a build, without strobes. A **build** is a rise
without clear singing (typical for club music).

| Column | Meaning |
|---|---|
| Name | Name (editable). |
| Type | Kind of part. Changing it rebuilds the show. |
| Start, End | Boundaries; type a time or drag on the timeline. |
| Sure | How confident the program is; "yours" = set by you. |
| Palette | A separate palette for this part. |
| Colours | The three colours of this part; click to change. |
| Lasers | Beam colours in this part: **Auto** follows **Design → Laser colours**. The sample next to it shows what the beams really do, so a rainbow is easy to spot; choose **One colour** to get rid of it. |
| Character | A description of the sound. |

Buttons over the table: **Split at cursor** / **New at cursor** (splits at the cursor), **Merge with next**, **Duplicate** (copies
this part's lights onto the next one), **Delete**, **Regenerate selected** (rebuilds only the selected parts,
also discarding your changes in them).

**When "chorus" matters:** fire, confetti, sparks and the full-screen strobe only go to chorus/drop parts the
program is sure of (by default from 60%) or that you set yourself.

## Special effects
The "big moments" the program suggests for this song: time, effect, its colour and why there.

- The tick next to the time switches a moment on or off (the show rebuilds at once).
- Double-click a row or **▶ Watch selected**: plays from 3 seconds before the moment.
- **Colour** shows what the effect looks like. For fire, confetti, the full-screen strobe and the mirror ball click it to choose another colour for this moment; **×** gives the usual one back.
- **Rainbow lasers** is the moment when the last chorus opens and closes in every colour. Untick it to keep the ordinary colours.
- **Use all** / **Use none**: ticks or unticks every suggestion.
- A greyed-out row: that kind of effect is switched off in the **Effects** tab.

This list covers the big moments. Ordinary accents (a single flame as a chorus opens, or an extra shot of CO2) are part of the show;
to get rid of them completely, switch the effect off in **Effects**.

## Layers
One row per instrument. **Show**: shows its bar on the timeline. **Use**: whether it affects the lights.
**Add segment at cursor**: add an instrument the program did not hear.

## Show quality
- **Evaluate show**: measures, among others, the average number of lit groups, contrast, the longest stretch without
  change, empty seconds and how much brighter a chorus is than what comes before. The chart shows which groups are
  lit over time (click = jump).
- It also counts lasers that change too quickly or stop in the middle of a cycle.
- **Repair weak spots**: fixes empty stretches and ones that stay the same too long.
- **New variation**: builds the show again in another variant (other choreographies and colours).

Double-click a "weak spot" in the list to jump to it. A good score does not mean the show looks good. Watch it.

## Design
| Setting | What it does |
|---|---|
| **Chorus look** | Chorus choreography (8 to choose from) or **Auto** (from the song). |
| **Laser colours** | **Solo / duo, rainbow finale** (default: one or two colours, rainbow in the final chorus), **Always rainbow**, **Several palette colours**, **One colour**. |
| **Overall intensity** | Overall brightness. |
| **Movement intensity** | Speed of movement. |
| **Transition smoothness** | How soft the changes between parts are. |
| **Fixture variation** | How much the shapes change from phrase to phrase. |
| **Major effects at once** | How many big choreography effects may run together. |
| **Confidence needed for major effects** | How sure the program must be of a part before it gets fire, confetti, strobes. |
| **Ignore predictions below** | Detections under this threshold are skipped. |
| **Blackout before a drop** | Darkness just before the drop. |
| **Flash accents** | Short flashes on accents. |
| **Follow the notes, voice and stops** | In calm parts the lights play note by note and go dark on a pause. |
| **Blink faster when the music speeds up** | Faster blinking in builds and drum fills. |
| **Studio FX** | Adds the [figures](effects.md#figures) to chosen moments. With **Density: Minimal** none are added. |
| **Colourful quiet parts** | Blues and purples in the calm parts. |
| **Check the show and repair weak spots after generating** | Automatic check after building. |
| **Which fixtures answer to the music** | Which lamps react to kick, bass, snare, hi-hat, vocals, melody, energy, piano, synth, long notes, lead melody, guitar, strings. |

## Effects
What the program may use. A switched-off effect disappears from the show, including your own events of that kind.

| Field | What it is |
|---|---|
| Smoke | Stage smoke. |
| Floor fog | Thick low fog at chosen moments. |
| CO2 jets | CO2 bursts. |
| Flames and stage fire | Floor nozzles and stage fire (jets, columns, rings, finale). **Fire colour**. |
| Spark fountains | Spark fountains. |
| Confetti | Confetti cannons. **Confetti colour**: many colours, the song's main colour or one of your choice. |
| Strobe lamps | Strobe lamps under the ceiling. **Strobe colour** covers the full-screen strobe, too. |
| Full-screen strobe | The whole room and the player's screen flash together (a few times a song). |
| Blinders | Strong lamps facing the crowd. |
| Lasers | Lasers. |
| Mirror ball | Mirror ball. **Mirror ball colour**. **Let the show deploy the mirror ball by itself** lets the program lower it on its own. |

Fire, strobes and the mirror ball keep their **Usual colour** unless you choose the song's main colour or one of your own. In the browser
the choice is next to the tick, in the desktop app under the list. Flashes are never red: red turns warm white. Switching strobes on
asks for a confirmation.

The **Strobe** box (for the strobe lamps): **Flashes per second** (1–3), **Seconds**, **Intensity**, **Lights**.

## Colours
- **New palette**, **Edit**, **Delete** (your own palettes only).
- Six squares: click to change a colour. A built-in palette is first copied as "(mine)".
- **Change colours from part to part**: verses, builds and calm parts use other palettes than the chorus.
- The lists **Verses, Build-ups and pre-choruses, Choruses and drops, Breakdowns and bridges, Intro and outro**:
  a palette per kind of part.
- At the bottom, a fixed colour for a chosen lamp group (**×** returns it to the palette).

## Music
Corrections for when the program counted the rhythm wrong. The models do not run again, so it takes seconds.

| Element | When to use it |
|---|---|
| **BPM** | Type the correct tempo. |
| **Half time** / **Double time** | The tempo came out twice too fast or too slow. |
| **First beat here** | Put the cursor on the first beat and click. |
| **Bar starts here** | Put the cursor on beat one of a bar and click. |
| **−1 beat / +1 beat** | The bars start a beat too late or too early. The sound and the beats stay where they are; **Bar starts here** clears the shift. |
| **Beats −10 ms / +10 ms** | Lights slightly late or early. |
| **Time signature** | 4/4 or 3/4. |
| **Undo corrections** | Reverts the corrections. |
| **detection** sliders | How easily the program accepts what it heard: drums, bass, vocals, melody, sections, build-ups and drops. Raise one when it misses something, lower it when it hears too much. |

## Analysis
What the program heard: tempo, key, instruments, chords and arrangement. The **Uncertain predictions** list:
double-click to listen to an unsure spot. **Export Musical Map** saves the analysis, **Compare with another map**
compares two.

## Performance
| Setting | Meaning |
|---|---|
| **Run models on** | Automatic, CPU or GPU. |
| **Instrument analysis** | **Fast**, **Balanced** (default), **Detailed** (more exact, slower). |
| **Source separation** | Splitting vocals, piano, drums and bass. Switching it off makes results much worse. |
| **Low memory mode** | For computers with little RAM; slower. |

Settings in this tab apply from the next song you open.
