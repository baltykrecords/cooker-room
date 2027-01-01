# Cooker Room Song Analyzer 4.0

## 4.0 · quick test

Start from the root of **analyzer-4.0**. The new figures require matching Music, Shared and CookerRoomMachines scripts. Older parsers may reject them. [Example shows](Pokazy_4.0/) include a silent 81-second Laser Lab. It demonstrates Wall, Vortex, Cage, Punch, Scissors, Ceiling, Helix and Bloom for eight seconds each before the finale. Shows can contain intense light.

In **Music**, try **+1 beat** when the bars start one beat early. The buttons shift the bar phase without moving audio. Protected sections keep their boundaries. **Bar starts here** clears the offset. Automatic phase selection checks the model against changes in bass, drums and other stems.

Enable **Studio 4.0 FX** in **Design**. Choose an active laser event in **Inspector**. Scissors crosses sheets, Ceiling sweeps overhead, Helix counter-rotates and Bloom opens a focused fan. Lift sets height or amplitude. Blend sets transition length in beats. The live display shows the beat within the bar and current figure. The 2D preview approximates movement without full in-game interpolation.

Quality checks measure rapid changes and incomplete cycles. Sparse verses can receive supporting motion on the ceiling, walls or heaters while floor triggers remain independent of vocals.


**English** | [Polski](README.pl.md) · [Six example shows](Pokazy_3.9/) · [Polish Studio Test guide](START-PL.md)

Open a local recording to analyse beats, instruments and sections. The program builds a lighting timeline you can preview, edit and export to Music Sync. The JSON contains show cues. Your audio stays on your computer.

## First show in 3.9

1. Run `start_windows.bat` or `bash start_mac_linux.sh`, or use the [web version](#web-version).
2. Choose **Open track** to generate new choreography. **Import preset** preserves the original cues.
3. In **Design**, enable **Studio 4.0 FX** and use **Balanced** density. **Minimal** skips automatic 3.9 figures. Section type, energy, bass and kick activity guide the choice of accents. Classic patterns continue between them.
4. Click an active **lasers** cue in the chorus and choose **Inspector → Studio figure**. If the cue is **off**, select an active laser mode first.
5. Press **Pin A**, change a setting and use **View A** to compare the same passage. **View edit** returns to the current version. Export always uses the edit. The top view approximates beam movement and omits height.

### Choosing a figure

| Figure | What it does |
|---|---|
| **Wall** | A sheet of beams rises and falls during a build. |
| **Vortex** | Beams rotate around an axis. Try an eight-beat cycle with **Side** set to **base** and **Rear** to **wall**. |
| **Cage** | Corner beams frame the floor. Try it when the bass comes in. |
| **Punch** | Fans open sharply every two beats. The pulse stays on that interval even when you change **Cycle**. |
| **Focus**, **Arch**, **Pendulum** | Moving heads converge and open, form an arch or swing across the room. Select a **movement** cue. |
| **Ring**, **Runway** | A ring travels across the dance floor or a stripe sweeps along the floor or floor LEDs. Automatic accents start on a kick and need a gap between patterns. |
| **Heat**, **Reactor**, **Comet** | A wave on heaters or main ceiling LEDs, rotating fan lights or a trail on pixel tubes. Select one compatible group in a **pattern** cue. |
| **Inward Sweep**, **Stage Echo** | Flames move in from the sides or travel out from the stage. Use **flame_burst → Setting**. Automatic sequences reuse existing burst times. |

### Motion and colour

- **Cycle** sets 2–64 beats per cycle. Eight beats take four seconds at 120 BPM. **Direction** reverses travel. Laser **Spread** ranges from 0.5 to 1.4.
- **Front**, **Side**, **Rear** and **Corners** can override the main figure. **auto** inherits it and **base** uses the underlying pattern. Corners support only **cage** as an added figure.
- **Laser colours → Solo / duo, rainbow finale** limits colour changes through most of the track. Use **One colour** to judge movement in isolation.
- For spatial patterns, **hold** controls travel time and **step** or **times** controls the next start. Try two seconds for both hold and step.
- Turning off **Studio 4.0 FX** affects generation. Imported cues and manual edits retain their settings.

### Volume and confetti

- **Volume** under the preview changes only what you hear. The program remembers it.
- **Effects → Confetti colour** makes all confetti multicoloured, in the song's main colour or in one colour of your choice. One shot can have its own: click it and use **Paper colour** in the Inspector. The club has the same choice in **Control → Fire**.

### Sync and local testing

**Export preset** writes v4 JSON. The optional `track.beatSeconds` grid follows local tempo changes. Music Sync uses BPM when the grid is unavailable or exceeds the 200,000-character preset limit. The new figures require updated **Music**, **Shared**, **Machines** and **Lights** scripts. Older **Shared** versions can reject new flame sequences.

On Windows, enable **Studio Test** and start a local Play session. Click **Copy Lua** in the analyzer. Paste it once into the **Server** command bar. Return to **Client**, import the matching preset in Music Sync and press Play when the analyzer shows **Ready**. Studio controls the local MP3 through its test clock. Try +30 ms for late sound or −30 ms for early sound. For **Wrong preset**, check the recording name and length.

Try **2 Die 4** from the example shows. Look for **Wall** around 0:22 and **Vortex** at 0:25.7. Shows may contain intense flashes. **Calm preview** affects the preview only.

## Contents
1. [Installation](#installation)
2. [Quick start](#quick-start)
3. [Top bar](#top-bar)
4. [Club preview](#club-preview-left-side)
5. [Tabs](#tabs-right-side)
6. [Timeline](#timeline-bottom-of-the-window)
7. [Keyboard shortcuts](#keyboard-shortcuts)
8. [Effects: what happens when](#effects-what-happens-when)
9. [In the game](#in-the-game)
10. [When something is off](#when-something-is-off)
11. [What the program can and cannot recognise](#what-the-program-can-and-cannot-recognise)

## Installation

| System | Python (64-bit) | Start with | Stand-alone app |
|---|---|---|---|
| Windows 10 or 11 | 3.11 or newer | `start_windows.bat` | yes, see below, or `build_windows.bat` |
| macOS, Apple Silicon (M1 and newer) | 3.11 or newer | `bash start_mac_linux.sh` | none, run it from the source |
| macOS, Intel | 3.11, 3.12 or 3.13 | `bash start_mac_linux.sh` | yes, see below |
| Linux (x86_64) | 3.11 or newer | `bash start_mac_linux.sh` | yes, see below |

Python 3.12–3.14 is best. On 3.15 the program runs, but without the AI models (ONNX Runtime has no 3.15 build yet).

### Ready-made programs (no Python needed)
Version 3.7: [Windows and Linux](https://github.com/baltykrecords/cooker-room/actions/runs/52943773428), [macOS Intel](https://github.com/baltykrecords/cooker-room/actions/runs/52978367398). The file is at the bottom of the page, under **Artifacts**
(you have to be signed in to GitHub; GitHub keeps them for 90 days). Newer ones: **Actions → Build apps**, the latest run.

**There is no ready-made program for Apple Silicon Macs (M1 and newer)**, because GitHub gave no machine to build it on.
It runs there from the source: [instructions for macOS](#macos).

| File | For |
|---|---|
| `CookerAnalyzer-Windows` | Windows 10 or 11 |
| `CookerAnalyzer-macOS-Intel` | older Macs with an Intel processor |
| `CookerAnalyzer-Linux` | 64-bit Linux (built on Ubuntu 22.04) |

- **Windows:** unpack the ZIP into its own folder and run `CookerAnalyzer.exe`. The program is not signed, so Windows may
  warn you: press **More info → Run anyway**.
- **macOS:** unpack twice (GitHub wraps the file in one more ZIP) and drag **Cooker Room Analyzer** to Applications.
  The program is not signed with an Apple developer account, so the first start is blocked. Open **System Settings →
  Privacy & Security**, scroll down and press **Open Anyway**.
- **Linux:** unpack the ZIP, then `tar -xzf CookerAnalyzer-Linux.tar.gz` and run `./CookerAnalyzer/CookerAnalyzer`.
- On the first start the program offers to download the AI models (about 290 MB, once).

### Older versions
| Version | Code | Download |
|---|---|---|
| 3.7 | [browse](https://github.com/baltykrecords/cooker-room/tree/e13d87f5aa6c72ea646483d350755da130fcb651) | [ZIP](https://github.com/baltykrecords/cooker-room/archive/e13d87f5aa6c72ea646483d350755da130fcb651.zip) |
| 3.6 | [browse](https://github.com/baltykrecords/cooker-room/tree/cd255987a8557fa188a105e3c9e49467d3995b08) | [ZIP](https://github.com/baltykrecords/cooker-room/archive/cd255987a8557fa188a105e3c9e49467d3995b08.zip) |
| 3.5 | [browse](https://github.com/baltykrecords/cooker-room/tree/80b75b2a2f9e01a314595f67343abb98d5ea3004) | [ZIP](https://github.com/baltykrecords/cooker-room/archive/80b75b2a2f9e01a314595f67343abb98d5ea3004.zip) |
| 3.4 | [browse](https://github.com/baltykrecords/cooker-room/tree/7db788c0a69d9fa609526fd3f606633dab7d585e) | [ZIP](https://github.com/baltykrecords/cooker-room/archive/7db788c0a69d9fa609526fd3f606633dab7d585e.zip) |
| 3.3 | [browse](https://github.com/baltykrecords/cooker-room/tree/e862035ec5d06773ccbace55b5bc4eed1782deca) | [ZIP](https://github.com/baltykrecords/cooker-room/archive/e862035ec5d06773ccbace55b5bc4eed1782deca.zip) |
| 3.2 | [browse](https://github.com/baltykrecords/cooker-room/tree/12dbe8cf429c766acfcd5b3187d0e05ab5bcf151) | [ZIP](https://github.com/baltykrecords/cooker-room/archive/12dbe8cf429c766acfcd5b3187d0e05ab5bcf151.zip) |

### From the source (all systems)
**Download:** on GitHub **Code → Download ZIP** and unpack it, or
`git clone https://github.com/baltykrecords/cooker-room.git`.

The first start needs the internet: the program installs its libraries into a `.venv` folder next to itself and asks
about each AI model (about 290 MB together). After that it works offline.

### Windows
1. Install Python: `winget install Python.Python.3.14` in the Command Prompt, or the installer from python.org.
2. Double-click `start_windows.bat`.

Stand-alone `.exe`: double-click `build_windows.bat`. The result is in `dist\CookerAnalyzer\` (keep the folder whole).

### macOS
1. Install Python: `brew install python@3.13`, or the installer from python.org.
2. Open **Terminal**, type `cd ` (with a space), drag the program folder into the window and press Enter.
3. `bash start_mac_linux.sh`

### Linux
1. Install Python and two system libraries:

   | Distribution | Command |
   |---|---|
   | Ubuntu, Debian, Mint | `sudo apt install python3 python3-venv libportaudio2 libxcb-cursor0` |
   | Fedora | `sudo dnf install python3 portaudio xcb-util-cursor` |
   | Arch | `sudo pacman -S python portaudio xcb-util-cursor` |

2. In the program folder: `bash start_mac_linux.sh`

Without PortAudio the program works but plays no sound. Ubuntu 22.04 has Python 3.10, which is too old.

### Updating and repairing
- **Update:** `git pull`, or unpack the new ZIP over the old folder (`models` and `.venv` stay). If the new version
  needs other libraries, delete `.venv` and start again.
- **Installation failed or the program does not start:** delete the `.venv` folder and run the script again.
- **Check the installation:** `CookerAnalyzer.exe --selftest song.mp3 report.txt`

Tested: earlier versions were used on Windows. On Linux a clean install and the tests passed (Ubuntu; the Fedora and
Arch commands were not tried). On macOS only the library versions were checked; nobody has run the program there.

## Quick start
1. **Open track** (or drop a file on the window). MP3, WAV, FLAC or OGG, up to 15 minutes.
2. Wait for the **Your show is ready** card. The first analysis of a song usually takes from under a minute to a few minutes.
3. Check the parts of the song in the **Sections** tab. Fix a wrong one in the **Type** column.
4. **Space**: play and watch.
5. **Special effects** tab: untick what you do not want.
6. **Export preset** → **Copy for the game** → in the game **Control → Music sync**.

On the first start the program offers a short **tutorial**. You can **Skip** it and open it later with the
**Tutorial** button. The program starts maximised.

### The "Your show is ready" card
| Button | What it does |
|---|---|
| **Play the show** | Closes the card and plays the show. |
| **See the suggestions** | Opens the **Special effects** tab, where you pick the big moments (fire, confetti, strobe…). |
| **Remove strobes** | Takes every strobe out of the show (**Undo** brings them back). |
| **Close** | Only closes the card. Nothing plays and nothing changes. |

## Top bar
| Element | What it does |
|---|---|
| **Open track** | Analyses an audio file and builds the show. |
| **Cancel** | Visible only during analysis. Stops it; nothing changes. |
| **Open project** | Opens saved work (a `.cooker.json` file). If the audio file was moved, the program asks for it. |
| **Save project** | Saves the analysis, the show, the settings and your changes. |
| **Import preset** | Loads a finished preset (versions 1–4) for editing. Open the same song first. Switches to Manual assisted. |
| **Export preset** | Shows a validation report, then **Copy for the game** (clipboard) or **Save to file**. Any ERROR blocks the export. |
| **Help** | Shortcuts and the order of work. |
| **Tutorial** | The tutorial. |
| **Mode** | **Professional** (default) and **Automatic** (almost the same, a slightly calmer ceiling and tubes): the program builds the whole show. **Manual assisted**: the program only suggests; suggestions do not reach the game until you accept them (**Keep suggestion** / **Keep all**). |
| **Palette** | The song's main colours (the choruses wear them). **Auto (per song)** picks them for the track. |
| **+** | Makes your own palette: a name and 6 colours (Main, Second, Accent, Highlight, Deep, Flash). Saved on this computer. |
| **Density** | How much happens at once: **Minimal**, **Balanced**, **Dynamic**, **Intense**. |
| **Energy** | How hard the show hits: **Match the track** (from loudness, drums and tempo), **Relaxed**, **Club**, **Peak** (the whole room on the kick). |

In a narrow window the rest of the bar hides behind the `»` arrow.

## Club preview (left side)
The club seen from above, with the lights where they are in the game.

| Element | What it does |
|---|---|
| **Play / Pause**, **Stop**, **Restart** | Playback. |
| Clock | Current time (h:min:s.ms). |
| **0.5× … 1.5×** | Playback speed. |
| **Loop** | Loops the selected events, or the current part when nothing is selected. |
| **Jump to** | Type a time (e.g. `1:23.45`) and press Enter. |
| **Calm preview** | A quieter preview without flashing (for you only; the show is unchanged). |
| **Floor, Ceiling, Movers, Tubes, Lasers, Effects** | Hides or shows groups in the preview (the show is unchanged). |

## Tabs (right side)

### Inspector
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

### Sections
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
| Character | A description of the sound. |

Buttons: **Split at cursor** / **New at cursor** (splits at the cursor), **Merge with next**, **Duplicate** (copies
this part's lights onto the next one), **Delete**, **Regenerate selected** (rebuilds only the selected parts,
also discarding your changes in them).

**When "chorus" matters:** fire, confetti, sparks and the full-screen strobe only go to chorus/drop parts the
program is sure of (by default from 60%) or that you set yourself.

### Special effects
The "big moments" the program suggests for this song: time, effect and why there.

- The tick next to the time switches a moment on or off (the show rebuilds at once).
- Double-click a row or **▶ Watch selected**: plays from 3 seconds before the moment.
- **Use all** / **Use none**: ticks or unticks every suggestion.
- A greyed-out row: that kind of effect is switched off in the **Effects** tab.

This list covers the big moments. Ordinary accents (a single flame as a chorus opens, or CO2) are part of the show;
to get rid of them completely, switch the effect off in **Effects**.

### Layers
One row per instrument. **Show**: shows its bar on the timeline. **Use**: whether it affects the lights.
**Add segment at cursor**: add an instrument the program did not hear.

### Show quality
- **Evaluate show**: measures, among others, the average number of lit groups, contrast, the longest stretch without
  change, empty seconds and how much brighter a chorus is than what comes before. The chart shows which groups are
  lit over time (click = jump).
- **Repair weak spots**: fixes empty stretches and ones that stay the same too long.
- **New variation**: builds the show again in another variant (other choreographies and colours).

Double-click a "weak spot" in the list to jump to it. A good score does not mean the show looks good. Watch it.

### Design
| Setting | What it does |
|---|---|
| **Chorus look** | Chorus choreography (8 to choose from) or **Auto** (from the song). |
| **Laser colours** | **Rainbow in the final chorus only** (default), **Always rainbow**, **Several palette colours**, **One colour**. |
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
| **Colourful quiet parts** | Blues and purples in the calm parts. |
| **Check the show and repair weak spots after generating** | Automatic check after building. |
| **Which fixtures answer to the music** | Which lamps react to kick, bass, snare, hi-hat, vocals, melody, energy, piano, synth, long notes, lead melody, guitar, strings. |

### Effects
What the program may use. A switched-off effect disappears from the show, including your own events of that kind.

| Field | What it is |
|---|---|
| Smoke | Stage smoke. |
| Floor fog | Thick low fog at chosen moments. |
| CO2 jets | CO2 bursts. |
| Flames and stage fire | Floor nozzles and stage fire (jets, columns, rings, finale). |
| Spark fountains | Spark fountains. |
| Confetti | Confetti cannons (coloured pieces). |
| Strobe lamps | Strobe lamps under the ceiling. |
| Full-screen strobe | The whole room and the player's screen flash together (a few times a song). |
| Blinders | Strong lamps facing the crowd. |
| Lasers | Lasers. |
| Mirror ball | Mirror ball. **Let the show deploy the mirror ball by itself** lets the program lower it on its own. |

The **Strobe** box (for the strobe lamps): **Flashes per second** (1–3), **Seconds**, **Intensity**, **Lights**.

### Colours
- **New palette**, **Edit**, **Delete** (your own palettes only).
- Six squares: click to change a colour. A built-in palette is first copied as "(mine)".
- **Change colours from part to part**: verses, builds and calm parts use other palettes than the chorus.
- The lists **Verses, Build-ups and pre-choruses, Choruses and drops, Breakdowns and bridges, Intro and outro**:
  a palette per kind of part.
- At the bottom, a fixed colour for a chosen lamp group (**×** returns it to the palette).

### Music
Corrections for when the program counted the rhythm wrong. The models do not run again, so it takes seconds.

| Element | When to use it |
|---|---|
| **BPM** | Type the correct tempo. |
| **Half time** / **Double time** | The tempo came out twice too fast or too slow. |
| **First beat here** | Put the cursor on the first beat and click. |
| **Bar starts here** | Put the cursor on beat one of a bar and click. |
| **Beats −10 ms / +10 ms** | Lights slightly late or early. |
| **Time signature** | 4/4 or 3/4. |
| **Undo corrections** | Reverts the corrections. |
| **detection** sliders | Sensitivity for drums, bass, vocals, melody, sections, builds and drops. |

### Analysis
What the program heard: tempo, key, instruments, chords and arrangement. The **Uncertain predictions** list:
double-click to listen to an unsure spot. **Export Musical Map** saves the analysis, **Compare with another map**
compares two.

### Performance
| Setting | Meaning |
|---|---|
| **Run models on** | Automatic, CPU or GPU. |
| **Instrument analysis** | **Fast**, **Balanced** (default), **Detailed** (more exact, slower). |
| **Source separation** | Splitting vocals, piano, drums and bass. Switching it off makes results much worse. |
| **Low memory mode** | For computers with little RAM; slower. |

Settings in this tab apply from the next song you open.

## Timeline (bottom of the window)
From the top: time ruler, song parts with confidence in %, waveform with bar numbers, instrument bars, chords and
light tracks (**Atmosphere, Floor, Booth/ceiling, Movers/spots, Pixel tubes, Lasers, Effects**).

| Action | How |
|---|---|
| Jump in time | Click the ruler or waveform; dragging scrubs the sound. |
| Zoom | Mouse wheel or **−** / **+**. **Whole track** shows everything. |
| Scroll sideways | Shift+wheel, drag an empty spot, or the bar at the bottom. |
| Move a part boundary | Drag its left edge. |
| Select | Click; Shift+click adds more. |
| Move events | Drag the selection. |
| **Snap** | What to snap to: Off, Beat, Downbeat/bar, Eighth, Sixteenth. |
| **Add event** | A new event at the cursor (change its type in Inspector). |
| **Copy, Paste, Duplicate** | Copying (pastes at the cursor; Duplicate one bar later). |
| **Disable** | Switches an event off without deleting it. |
| **Delete** | Deletes it; a rebuild will not bring it back. |
| **Undo** | Undo (up to 40 steps). |
| **Keep suggestion, Keep all** | Accepts suggestions in Manual assisted mode. |
| **Rebuild show** | Builds the show again; your changes stay. |

## Keyboard shortcuts
| Key | Action |
|---|---|
| Space | play / pause |
| Ctrl+O | open a song |
| Ctrl+S | save the project |
| Ctrl+E | export the preset |
| Ctrl+C / Ctrl+V | copy / paste events |
| Delete | delete events |
| Ctrl+Z | undo |
| Esc | cancel analysis / close a card |
| F1 | help |

(On macOS usually Cmd instead of Ctrl.)

## Effects: what happens when
| Effect | When |
|---|---|
| Fire through a whole chorus | The last chorus and every second one before it: every two bars another nozzle layout or stage fire. The other choruses only get a hit as they open; verses get no fire. |
| Confetti | The start of the last chorus, a second shot during it, and the first big chorus. |
| Spark fountains | Choruses without the long fire. |
| Full-screen strobe | At most 3 times a song, at least 30 s apart (the game requires at least 8 s), about 2 s, on the beat, at most 3 flashes a second. |
| Floor fog | Intro, breakdown, bridge and the last chorus. |
| Mirror ball | Breakdown and bridge (without them, the longest verse). |
| Lasers | Flowing shapes in calm parts (liquid, circle, wave); many shapes and several palette colours in choruses. Rainbow only in the final chorus. |
| Floor tiles | Outside the calm parts they hit at full power. |

**Warning:** flashing lights can trigger epileptic seizures. The limit of 3 flashes a second lowers the risk but does
not remove it. Warn your guests. In the game everyone can switch on **Reduce Flash** (then the full-screen strobe and
the strobe hits do not appear).

## In the game
1. In the program: **Export preset** → **Copy for the game**.
2. In the game: **Control** panel → **Music sync** (for roles with access to the lights).
3. Paste into the box, **Validate**, then **Import preset**.
4. Optionally **▶ Preview**: only you see it.
5. Have the same song ready in your own player and press **▶ Play** in the game at the same moment. The game only
   drives the lights; it plays no music. Below are **Pause, Resume, Stop, Restart**; clicking the bar jumps in time.
6. **Save to 1–3** keeps the preset for later, **Load** brings it back.

Without a preset the game also has manual **Rainbow lasers** and **Screen strobe (2 s)** buttons.



## When something is off
| Problem | What to do |
|---|---|
| A bridge or verse recognised as a chorus | **Sections** → change **Type**. The show rebuilds itself. |
| Lights off the rhythm | **Music**: **First beat here**, **Half/Double time**, **Beats ±10 ms**. |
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

More on the measurements: `docs/VALIDATION.md`. Preset format: `docs/PRESET_FORMAT.md`.

## Warning for guests (a copy of the place)
Cooker Room shows the warning itself (`CookerRoomUI`). In a copy of the place without it, add a LocalScript
`CookerRoomWarning` to StarterPlayer > StarterPlayerScripts and paste `roblox/CookerRoomWarning.client.lua` into it.
Do not use both at once.

## Web version
The same program in a browser, for a team server: see [deploy/README.md](deploy/README.md) (in Polish).
Differences from the desktop app: the track is sent to the server and deleted from it within an hour, saving a project
downloads a file, **Studio Test** is only in the desktop app (a browser cannot read the Studio log), one track is analyzed at a time and tracks are limited to 10 minutes by default. It needs a team password.
The window is in Polish, English and Brazilian Portuguese (PL | EN | PT), and people who wait see their place in the queue.
The club's public page is in [site/](site/README.md) (in Polish).

To try it on your own computer:

    pip install -r cooker/web/requirements.txt && python setup_models.py
    COOKER_PASSWORD=a-long-password python -m cooker.web          # then open http://127.0.0.1:8000

## Tests
    python -m unittest discover -s tests -t .
    python -m tests.evaluate
    python -m tests.real_arrangement FOLDER      # describe recordings in a file
    python -m tools.compare_shows map.json old.json new.json out
