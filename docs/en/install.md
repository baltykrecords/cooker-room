# Installation

[← Read-me](../../README.md) · **English** · [Po polsku](../pl/install.md)

| System | Python (64-bit) | Start with | Stand-alone app |
|---|---|---|---|
| Windows 10 or 11 | 3.11 or newer | `start_windows.bat` | yes, see below, or `build_windows.bat` |
| macOS, Apple Silicon (M1 and newer) | 3.11 or newer | `bash start_mac_linux.sh` | none, run it from the source |
| macOS, Intel | 3.11, 3.12 or 3.13 | `bash start_mac_linux.sh` | yes, see below |
| Linux (x86_64) | 3.11 or newer | `bash start_mac_linux.sh` | yes, see below |

Python 3.12–3.14 is best. On 3.15 the program runs, but without the AI models (ONNX Runtime has no 3.15 build yet).

## Ready-made programs (no Python needed)
Version 0.3.7 (named 3.7 at the time): [Windows and Linux](https://github.com/baltykrecords/cooker-room/actions/runs/52943773428), [macOS Intel](https://github.com/baltykrecords/cooker-room/actions/runs/52978367398). The file is at the bottom of the page, under **Artifacts**
(you have to be signed in to GitHub; GitHub keeps them for 90 days). Older code: [CHANGELOG](../../CHANGELOG.md). These programs do not have what came later (figures, Studio Test, colours of effects); for that run the program [from the source](#from-the-source-all-systems) or use the browser. Somebody with access to the repository can build new ones: **Actions → Build apps → Run workflow**.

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

## From the source (all systems)
**Download:** on GitHub **Code → Download ZIP** and unpack it, or
`git clone https://github.com/baltykrecords/cooker-room.git`.

The first start needs the internet: the program installs its libraries into a `.venv` folder next to itself and asks
about each AI model (about 290 MB together). After that it works offline.

## Windows
1. Install Python: `winget install Python.Python.3.14` in the Command Prompt, or the installer from python.org.
2. Double-click `start_windows.bat`.

Stand-alone `.exe`: double-click `build_windows.bat`. The result is in `dist\CookerAnalyzer\` (keep the folder whole).

## macOS
1. Install Python: `brew install python@3.13`, or the installer from python.org.
2. Open **Terminal**, type `cd ` (with a space), drag the program folder into the window and press Enter.
3. `bash start_mac_linux.sh`

## Linux
1. Install Python and two system libraries:

   | Distribution | Command |
   |---|---|
   | Ubuntu, Debian, Mint | `sudo apt install python3 python3-venv libportaudio2 libxcb-cursor0` |
   | Fedora | `sudo dnf install python3 portaudio xcb-util-cursor` |
   | Arch | `sudo pacman -S python portaudio xcb-util-cursor` |

2. In the program folder: `bash start_mac_linux.sh`

Without PortAudio the program works but plays no sound. Ubuntu 22.04 has Python 3.10, which is too old.

## Updating and repairing
- **Update:** `git pull`, or unpack the new ZIP over the old folder (`models` and `.venv` stay). If the new version
  needs other libraries, delete `.venv` and start again.
- **Installation failed or the program does not start:** delete the `.venv` folder and run the script again.
- **Check the installation:** `CookerAnalyzer.exe --selftest song.mp3 report.txt`

Tested: earlier versions were used on Windows. On Linux a clean install and the tests passed (Ubuntu; the Fedora and
Arch commands were not tried). On macOS only the library versions were checked; nobody has run the program there.

## Web version
The same program in a browser, on our server. How to set it up: [deploy/README.md](../../deploy/README.md) (in Polish).
| | In the browser |
|---|---|
| Access | A password; **Sign out** is in the top right corner. |
| Language | PL, EN, PT, in the top right corner. |
| Tracks | Up to 10 minutes and 100 MB, unless the server is set up differently. |
| Queue | One track is analyzed at a time. You see your place in the line; up to 8 people can wait. |
| Your music | Sent to the server and deleted from it within an hour, or when you open another track. |
| Your work | **Save project** downloads a file. The show survives a refresh, but it is lost when you close the tab, after 24 hours without use, and when the server is updated. Before an update a bar at the top counts down, and work you have not saved is saved as a file. If you still did not save, the page shows the code of your preset to copy when you come back in the same browser. |
| Your own palettes | Shared with everyone who uses the server. |
| [Studio Test](game.md#studio-test) | Needs one setting in Roblox Studio. |

The club's public page is in [site/](../../site/README.md) (in Polish).

To try it on your own computer:

    pip install -r cooker/web/requirements.txt && python setup_models.py
    COOKER_PASSWORD=a-long-password python -m cooker.web          # then open http://127.0.0.1:8000
