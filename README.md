<p align="center"><img src="docs/img/logo.svg" alt="Cooker Room" width="420"></p>

# Cooker Room Song Analyzer

**English** · [Polski](README.pl.md) · version 0.5.0 · [what changed](CHANGELOG.md)

Open a song and get a light show for Cooker Room, a club in Roblox. The program finds the beats, instruments and parts
of the song and builds the lights, lasers, fire and confetti around them. Watch it from above, change what you like and
paste the result into the game. It runs on your computer, where your music stays, or in a browser, on our server.

> **Warning:** shows contain flashing light, which can trigger epileptic seizures. Warn your guests.

![The window: preview of the club, special effects and the timeline](docs/img/window-en.png)

## Start
1. Windows: double-click `start_windows.bat`. macOS and Linux: `bash start_mac_linux.sh`. It needs Python 3.11 or newer; [installation](docs/en/install.md) has every step and the programs that need no Python.
2. **Open track** and choose an MP3, WAV, FLAC or OGG.
3. Press **Space** and watch. Check the parts of the song in **Sections**.
4. **Export preset → Copy for the game**, then in the game **Control → Music sync → Import preset**.

## What it does
- **Hears** tempo, bars, drums, bass, vocals, piano and other instruments, chords, and parts such as verse, pre-chorus, chorus and drop
- **Builds** the show: eight chorus choreographies, colours picked for the song, and figures for lasers, moving heads and floor
- **Suggests** the big moments (fire, confetti, sparks, strobe, fog), which you tick or untick, in their usual colours or in yours
- **Lets you edit** everything on a timeline, with undo, your own palettes and a comparison with the previous version
- **Checks** the show for empty, static and flat stretches and repairs them
- **Exports** a preset that the game reads as data, and plays the song together with Roblox Studio for testing

## Documentation
| Page | What is there |
|---|---|
| [Installation](docs/en/install.md) | Windows, macOS, Linux, ready-made programs, updating, web version |
| [The window](docs/en/guide.md) | Quick start, top bar, preview, timeline, keyboard shortcuts |
| [Tabs](docs/en/tabs.md) | Every setting in the tabs on the right |
| [Effects and figures](docs/en/effects.md) | When the effects fire, laser figures, example shows |
| [In the game](docs/en/game.md) | Playing a show, testing with Roblox Studio |
| [When something is off](docs/en/help.md) | Problems and what the program cannot recognise |
| [What changed](CHANGELOG.md) | Version history and older versions |

## For developers
[Architecture](docs/ARCHITECTURE.md) · [Preset format](docs/PRESET_FORMAT.md) · [What was measured](docs/VALIDATION.md) · [Server](deploy/README.md) (Polish) · [Club page](site/README.md) (Polish) · [Licences](THIRD_PARTY_LICENSES.md)

    python -m unittest discover -s tests -t .    # all tests
    python -m tests.evaluate                     # accuracy on synthetic tracks
    python -m tests.real_arrangement FOLDER      # describe recordings in a file
    python -m tools.compare_shows map.json old.json new.json out
