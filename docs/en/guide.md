# The window: from a song to a finished show

[← Read-me](../../README.md) · **English** · [Po polsku](../pl/guide.md)

Tabs on the right have their own page: [Tabs](tabs.md).

## Quick start
1. **Open track** (or drop a file on the window). MP3, WAV, FLAC or OGG, up to 15 minutes (10 in the browser).
2. Wait for the **Your show is ready** card. The first analysis of a song usually takes from under a minute to a few minutes.
3. Check the parts of the song in the **Sections** tab. Fix a wrong one in the **Type** column.
4. **Space**: play and watch.
5. **[Special effects](tabs.md#special-effects)** tab: untick what you do not want.
6. **Export preset** → **Copy for the game** → in the game **Control → Music sync**.

On the first start the program offers a short **tutorial**. You can **Skip** it and open it later from
**Help and info**. The program starts maximised.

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
| **Help and info** | Four pages: **How to use** (shortcuts and answers to common problems), **All functions** (every function, with a search), **What changed** (every version) and **About the app**. The tutorial starts from here, too. |
| Version number | In the browser, in the top right corner. A dot means there is something new; click it to read what. |
| **Mode** | **Professional** (default) and **Automatic** (almost the same, a slightly calmer ceiling and tubes): the program builds the whole show. **Manual assisted**: the program only suggests; suggestions do not reach the game until you accept them (**Keep suggestion** / **Keep all**). |
| **Palette** | The song's main colours (the choruses wear them). **Auto (per song)** picks them for the track. |
| **+** | Makes your own palette: a name and 6 colours (Main, Second, Accent, Highlight, Deep, Flash). Saved on this computer; in the browser it is kept on our server and everyone sees it. |
| **Density** | How much happens at once: **Minimal**, **Balanced**, **Dynamic**, **Intense**. |
| **Energy** | How hard the show hits: **Match the track** (from loudness, drums and tempo), **Relaxed**, **Club**, **Peak** (the whole room on the kick; if strobes are off, it offers to add them). |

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
| **Volume** | How loud you hear it. Changes only the sound in the program, which remembers it. |
| **Pin A**, **View A** | Pin A remembers the show as it is now. After a change, **View A** plays the remembered one from the same moment; **View edit** returns to the current one. Export always uses the current one. |
| **Expand** (F11) | A large preview; **Restore** or F11 brings the window back. |
| Line over the preview | Tempo at this moment, the beat within the bar and the current laser figure. |
| **Studio Test**, **Copy Lua** | The track plays together with the game in Roblox Studio (in the browser, and in the Windows app). See [Studio Test](game.md#studio-test). |
| **Calm preview** | A quieter preview without flashing (for you only; the show is unchanged). |
| **Floor, Ceiling, Movers, Tubes, Lasers, Effects** | Hides or shows groups in the preview (the show is unchanged). |

The view is from above, so it does not show how high the beams go and only approximates their movement.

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

Effects that happen together lie in rows under each other. When things overlap, click the same place again to take the next
one, or pick it from the buttons at the top of the **Inspector**. Laser events show their own colours.

Amber markers show unusual gaps between beats: listen there and correct the rhythm in **Music** if needed.

## Keyboard shortcuts
| Key | Action |
|---|---|
| Space | play / pause |
| Ctrl+O | open a song |
| Ctrl+S | save the project |
| Ctrl+E | export the preset |
| Ctrl+C / Ctrl+V | copy / paste events |
| Delete, Backspace | delete events (Backspace only in the browser) |
| Ctrl+Z | undo |
| Esc | cancel analysis / close a card |
| F11 | large preview |
| F1 | help and info |

(On macOS usually Cmd instead of Ctrl.)
