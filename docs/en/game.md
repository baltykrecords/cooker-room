# In the game

[← Read-me](../../README.md) · **English** · [Po polsku](../pl/game.md)

## Playing a show
1. In the program: **Export preset** → **Copy for the game**.
2. In the game: **Control** panel → **Music sync** (for roles with access to the lights).
3. Paste into the box, **Validate**, then **Import preset**.
4. Optionally **▶ Preview**: only you see it. **Hold** pauses it, **End preview** returns to the room.
5. Have the same song ready in your own player and press **▶ Play** in the game at the same moment. The game only
   drives the lights; it plays no music. Below are **Pause, Resume, Stop, Restart**; clicking the bar jumps in time.
6. **Save to 1–3** keeps the preset for later, **Load** brings it back.

**Fine-tune events** at the bottom of Music sync moves an event by half a second, changes its colour or brightness, deletes it or
adds a new one. It changes only the text in the box, so press **Import preset** again afterwards.

Without a preset the game also has manual **Rainbow lasers** and **Screen strobe (2 s)** buttons.

The colours of confetti, fire and the mirror ball can also be set by hand in **Control → Fire**.

## What the place needs
The place needs scripts that know the figures and the colours of effects (Music, Shared, CookerRoomMachines, CookerRoomLights, CookerRoomFX, CookerRoomServer). Cooker Room has them; an old copy of the place may reject a preset or ignore them. A preset is data: the game never runs it as code.

The preset carries the song's beats, so movement follows changes of tempo. If they do not fit in the limit of 200,000 characters, the game uses the BPM.

## Studio Test
You press **Play** in Music sync in Roblox Studio, and the track starts on your computer at the same moment. Pause, jumping
and Stop work, too.

### In the browser
Once for the place: in Roblox Studio **Game Settings → Security → Allow HTTP Requests**, then save. Without it Studio cannot send anything.

1. In the analyzer open the track the preset was made from and tick **Studio Test** under the preview.
2. Press **Copy Lua**.
3. In Studio start **Play**, switch to the **Server** view, paste the code into the **Command Bar** and press Enter.
4. Go back to **Client**, import the preset in Music sync. When the analyzer says **Ready**, press **Play** in the game.

Paste the code once per Play session. It stays the same in your browser, so next time the up arrow in the Command Bar is
enough. Keep the analyzer open; it may be behind Studio. Treat the code like a password: whoever has it can move your sound.
If the sound is late, try +30 ms; if it is early, −30 ms. Studio's **Output** says what is wrong when nothing arrives.

| Status | Meaning |
|---|---|
| **Waiting for Studio** | Nothing arrives: check **Allow HTTP Requests**, the **Server** view and run the code again. |
| **Load preset in Studio** | The connection works; import the preset in Music sync. |
| **Wrong preset** | The name or length of the song differs from the track open in the analyzer. |
| **Ready**, **Paused** | Press **Play** in the game. |
| **No sound** | The analyzer has no sound to play: open the track again. |

Only the song's name, its length and the position go to our server, not the preset. The last state stays in memory.

### In the Windows program
1. Open the MP3 in the program, wait for the analysis and press **Close** on the card.
2. Tick **Studio Test**. In Roblox Studio start a local Play session in Cooker Room.
3. Press **Copy Lua**. Switch Studio to the **Server** view, paste the code into the **Command Bar** and press Enter. Once per Play session is enough; do not add it to the place as a script.
4. Go back to **Client**. In Music sync import the preset of this song (an export, or a file from `Pokazy/`). Do not save it to a slot.
5. When the status says **Ready**, control the show in Music sync. Play, pause, jumping and Stop also control the sound on your computer. Untick **Studio Test** to get the normal player back.

If the sound is late, try +30 ms; if it is early, −30 ms. The start of a hit can be lost when you press Play or jump, so to judge a drop start a second earlier.

| Status | Meaning |
|---|---|
| **Waiting for Studio** | No fresh signal: check that you are in the Server view and run the code again. |
| **Wrong preset** | The name or length of the song differs. |
| **No audio device** | Only the clock works. |

With several Studio sessions open, run the code in one. The program reads the local Studio log in its usual Windows folder, mutes the sound after five seconds without a signal, and the MP3 stays on your computer. Ending Play removes the code.

## Warning for guests (a copy of the place)
Cooker Room shows the warning itself (`CookerRoomUI`). In a copy of the place without it, add a LocalScript
`CookerRoomWarning` to StarterPlayer > StarterPlayerScripts and paste [`roblox/CookerRoomWarning.client.lua`](../../roblox/CookerRoomWarning.client.lua) into it.
Do not use both at once.
