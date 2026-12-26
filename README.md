© 2026 crypthoda. All rights reserved.

# Game Movies Studio

Direct a two-person scene in *Grand Theft Auto: San Andreas* from a local browser editor. Place the actors, block their movements, set camera angles, then record a take in the game.

[Руководство на русском](README.ru.md) · [Example scene](example.txt) · [Test notes](PROJECT_STATUS.md) · [Roadmap](ROADMAP.md)

**Experimental · macOS · Russian interface.** The editor runs locally. The map and recording workflow use your own installation of the classic Steam game (App ID 12120) in FX Steam Launcher.

## What you can do

- Drag two actors, a camera and its target on a top-down stage. Check camera height and tilt in the side view.
- Sequence walks, glances, turns, pauses and conversation gestures. Reorder actions or undo edits.
- Scout a location on a zoomable map. The editor can render nearby terrain from local game assets and reuse cached previews offline.
- Record the FX window without audio and export MOV and MP4 files.

**Full scenes currently run on Grove Street only.** Other locations support scouting and preview. A mesh preview cannot confirm where actors will stand on a bridge, roof or slope.

## Try the editor

Use a recent Python 3 compatible with the [pinned packages](requirements.txt). The development machine uses Python 3.15. Run these commands on your Mac.

```sh
git clone https://github.com/whiteyod/game-movies-studio.git
cd game-movies-studio
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
./start.command
```

Open [127.0.0.1:62077](http://127.0.0.1:62077/) if your browser does not open automatically. Keep the terminal open. Press Ctrl+C to stop the server.

The first run creates `scene.txt` from the example. You can edit and validate the sequence before connecting FX. The map image and detailed backgrounds need local preparation.

## Record your first take

> **Installing a scene temporarily replaces the game's main.scm.** Keep a separate backup. Never load or save a game while a scene is installed. Closing the editor does not restore the file.

### 1. Prepare FX

Use macOS 15 or later for recording, Xcode Command Line Tools for Swift, and FFmpeg with ffprobe on your PATH. Start [FX Steam Launcher](https://github.com/fxgl/steamac) from Applications. Leave the game closed.

The integration expects an existing non-interactive SSH connection to the local SteamOS guest as `steamos` on port 2222, with Python 3 in the guest. Keep the port local. Verify the guest identity before connecting.

The helper checks the original file against the SHA-256 in [guest.py](guest.py). On a clean installation, run the following **inside the SteamOS guest** to create the required backup without overwriting an existing one.

```sh
original="$HOME/.local/share/Steam/steamapps/common/Grand Theft Auto San Andreas/data/script/main.scm"
expected=c06162725bbc5429f7a871a29633ae5faa5b1f6a23ddbaa42c8d2fed70021b3e
printf '%s  %s\n' "$expected" "$original" | sha256sum -c - &&
  mkdir -p "$HOME/kola-duet" &&
  cp -pn "$original" "$HOME/kola-duet/stock.scm" &&
  cmp "$original" "$HOME/kola-duet/stock.scm"
```

Stop if either check fails. Other builds and modified scripts may be incompatible. Back on the Mac, run `./prepare-local.command` to compile the recorder and extract the radar map, then reopen the editor. Allow screen recording for Terminal when macOS asks.

### 2. Stage and shoot

1. Keep the default Grove Street location. In **Сценарий**, inspect the sample encounter. One actor walks over, they exchange gestures, then leave in opposite directions.
2. In **Съёмка**, validate, save and install with GTA closed. Launch the game and select **Start Game → New Game**.
3. Start recording and bring FX to the foreground during the four-second countdown. Keep it there for the 36-second take. Check the source frame rate and trim the repeating scene in your video editor.
4. Quit GTA without saving. Keep FX open, restore the original in **Съёмка** and check for **Original GTA verified**. If the editor was closed, reopen it to restore before normal play.

If the menu shows blocks instead of text, the tested Steam launch option was `PROTON_USE_WINED3D=1 %command%`. Background recording can produce a very low frame rate.

## Development

From the repository root with Node.js installed, run the following checks.

```sh
.venv/bin/python -B -m unittest -v test_gui test_worldmap test_offline_stage
node --check app.js && node --check worldmap.js
node test_ui.js
```

Some integration tests skip when local game caches are absent. Local assets, user scenes, SSH host data, recordings and compiled tools stay out of version control.

This independent project is unaffiliated with Rockstar Games, Take-Two Interactive or Valve. No game files are included. All rights reserved.
