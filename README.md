# Cooker Room Song Analyzer 3.5

A desktop tool that analyses a track on your own computer, drafts a light show for Cooker Room, lets you
edit it on a timeline, and exports the preset text the game imports.

## Install and run

| System | Python (64-bit) | Start with | Standalone app |
|---|---|---|---|
| Windows 10 or 11 | 3.11 or newer | `start_windows.bat` | yes, `build_windows.bat` |
| macOS 14 or newer, Apple Silicon (M1 and later) | 3.11 or newer | `bash start_mac_linux.sh` | no |
| macOS 14 or newer, Intel | 3.11, 3.12 or 3.13 | `bash start_mac_linux.sh` | no |
| Linux (x86_64) | 3.11 or newer | `bash start_mac_linux.sh` | no |

3.12 to 3.14 are the best choice. Python 3.15 runs the app without the AI models (ONNX Runtime has no build for it yet).

**Get the files:** on GitHub press **Code → Download ZIP** and unpack it, or run
`git clone https://github.com/baltykrecords/cooker-room.git`.

The first start needs the internet: it installs the libraries into a `.venv` folder next to the program and asks about
each AI model (about 290 MB of models in total). After that everything works offline.

### Windows
1. Install Python: in Command Prompt run `winget install Python.Python.3.14`, or use the installer from python.org.
2. Double-click `start_windows.bat`.

To build a standalone `.exe`, double-click `build_windows.bat`. The result is `dist\CookerAnalyzer\`; keep the whole
folder together.

### macOS
1. Install Python: `brew install python@3.13`, or use the installer from python.org.
2. Open **Terminal**, type `cd ` (with the space), drag the program folder into the window and press Enter.
3. Run `bash start_mac_linux.sh`.

### Linux
1. Install Python and the two system libraries:

   | Distribution | Command |
   |---|---|
   | Ubuntu, Debian, Mint | `sudo apt install python3 python3-venv libportaudio2 libxcb-cursor0` |
   | Fedora | `sudo dnf install python3 portaudio xcb-util-cursor` |
   | Arch | `sudo pacman -S python portaudio xcb-util-cursor` |

2. In the program folder run `bash start_mac_linux.sh`.

Without PortAudio the app runs but plays no sound. Ubuntu 22.04 ships Python 3.10, which is too old.

### Update or repair
- **Update:** `git pull`, or unpack the new ZIP over the old folder so `models` and `.venv` are kept. If the new version
  needs different libraries, delete `.venv` and start again.
- **Setup failed or the app does not start:** delete the `.venv` folder and run the start script again.

### What has been tested
Earlier versions have been used on Windows. On Linux a clean install, the tests and a start without a screen passed (Ubuntu
packages; the Fedora and Arch commands are untested). On macOS only the library versions were checked; nobody has run
the app there yet.

## Show energy
**Energy → Match the track** judges loudness, drum density and tempo. Hard-hitting tracks get **Peak**: the room
swings on the kick from a dark base, the two halves answer each other, and movers, lasers, flames and CO2 work harder.
Strobes stay off until you switch them on; the app asks first. Flashes are limited to 3 a second.

## Following the music note by note

Since 3.3 the quiet parts (intro, breakdown, bridge, verses without a driving kick) are played note by note instead of
on a metronome: instrument notes run across the pixel tubes (low in the middle, high out by the walls), sung syllables light the floor and
spotlights, the voice colours the walls, bass notes bloom in the coils, and when the band stops, the room goes dark.
Verses with a beat keep the beat on the floor and follow the melody and voice on top. Drops stay as they were, plus the voice.

Two switches in the Design tab: **Follow the notes, voice and stops** and **Colourful quiet parts (blues and violets)**.

A project analysed with an older version has no note data: analyse the track again to get it (the separated stems are
cached, so this is quick). Pitch is an estimate from the separated stems; without the AI models there is much less to follow.
No change to the game is needed: these are ordinary preset events.

## Both sides match
Since 3.4 every effect is mirrored: lights move in whole columns counted from the middle of the room. The preview uses
the same rule and the real light positions as the game (`cooker/rig.py`). This needs the matching change in the game's
`CookerRoomLights` and `CookerRoomMachines` scripts.

## Choruses
Since 3.5 a song's choruses and drops get their own choreography, one of eight (`cooker/chorus.py`): rings bursting from
the middle, waves rolling up and down the room, a runway, the whole room on the kick, ceiling against floor, a
checkerboard, beams in the dark, or a room that fills up every bar. The choice follows the song's drums and voice plus its
own fingerprint, so the same track always looks the same and two tracks seldom match. A second look answers the first.
Pick one yourself under **Design → Chorus look**, or press **New variation** for another look and other colours.

The floor tiles are now numbered exactly as in the game, so a ring or a row lights the same tiles in the preview and in
the club. Whole-room jumps are held to three a second in every generated show.

## Speeding up
Before a chorus or drop, on risers and in quick drum fills, the room blinks every beat, then twice a beat, then the pixel
tubes sparkle on top. Half a room never flashes more than about twice a second. Cymbals, bass notes, melody and voice get
their own reactions in loud parts too. Switch: **Design → Blink faster when the music speeds up**.

## Colours
The palette in the toolbar is the song's main one, worn by the choruses. **Auto (per song)**, the default, picks one for
each track. With **Colours → Change colours from part to
part** (on by default) verses, build-ups and quiet parts take contrasting palettes. You can set a palette for each kind of
part, or for one section in the **Sections** tab. **+** makes a palette of your own; it is saved on this computer.

## Warning for visitors
If a show flashes, warn players before they see it. Cooker Room itself does this from its `CookerRoomUI` script.
For a copy of the place without it, add a LocalScript named CookerRoomWarning under StarterPlayer > StarterPlayerScripts
and paste `roblox/CookerRoomWarning.client.lua` into it. Do not use both, or players see two warnings.

## Use
1. **Open track** (MP3, WAV, FLAC, OGG). A 3-minute song took about a minute on one CPU core in testing; results are cached.
2. Check the **instrument lanes** and **Sections**. Click a segment to see which models support it; edit or delete what is wrong.
3. Press Space to play. Watch the preview and the timeline.
4. **Show quality** lists empty, static or flat stretches. "Repair weak spots" fixes them; "New variation" recomposes.
5. Adjust **Design**, **Effects**, **Colours**, **Layers**. Click lighting events to edit them.
6. **Export preset** shows a validation report, then copies the text. In game: Control → Music sync → Import preset.

Analysis modes (Performance tab): Fast (one tag model, window moved every 1.5 s), Balanced, Detailed (every 0.25 s).
Correct the beat grid under **Music**: play, then press "First beat here" or "Bar starts here".

On by default: smoke, CO2, flames, blinders, lasers and flash accents (about 5 a minute). Off: strobes, sparks, confetti,
mirror ball.

**Upgrading from 3.0:** unzip into a new folder. To avoid downloading Beat This! again, copy the old `models` folder across.
The first run asks about the two new models (about 205 MB).

## What it can and cannot recognise
| Element | How | Trust |
|---|---|---|
| Beats, bars | Beat This! | good; check by ear |
| Vocals, piano, bass, drums present | Spleeter stems, musicnn support for vocals and piano | fairly good |
| Kick, snare, hats | signal processing on the drum stem | estimates with confidence |
| Synth, guitar, strings, ambient | musicnn, only where the remaining stem has sound | weak to moderate |
| Pad-like and lead-like layers | signal processing: held notes or changing notes | a description of behaviour, not of an instrument |
| Chords, key | chroma templates | rough; unverified |
| Sections | rules over energy, rhythm, arrangement, vocals | moderate; no structure model |
| Electric piano, backing vocals | **not recognised** | |

See `docs/VALIDATION.md` for what was measured.

## Tests
    python -m unittest discover -s tests -t .
    python -m tests.evaluate
    python -m tests.real_arrangement FOLDER      # see the file for the recordings it needs
    python -m tools.compare_shows map.json old.json new.json out

## Check an installation
    CookerAnalyzer.exe --selftest yourtrack.mp3 report.txt
