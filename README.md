# Ableton Multiplayer

Two people in one Ableton set over the internet. You see each other's cursors, and knobs, notes, clips, tracks and devices stay in sync.

## Using it

- Download from https://github.com/Lolxdlol2323/ableton-pvp/releases/latest:
  **Windows** `Ableton.Multiplayer.exe`; **Mac** `Ableton-Multiplayer-mac.zip`. On the Mac, unzip, drag the app into Applications, then right-click > Open the first time.
- This fork does not update itself. Both of you need the same version (on the Mac, keep one copy in Applications).
- Mac with Python instead: `git clone` this repo and double-click `run_mac.command`.
- One-time step in Ableton: Settings > Link, Tempo & MIDI > Control Surface > **AbletonMultiplayer** (restart Ableton first).
- **Host:** open your set, press **Share my open set**, send the whole code and click **Yes** when your friend asks to join. **Friend:** paste the code and press **Join**.
- **Friends:** your friend code is at the top of the FRIENDS list. Swap codes once and add each other. When a friend shares a set, their name lights up with a **Join** button. (Only if your friends list is not empty, your app posts the session code to ntfy.sh every 30 s while you share, encrypted with your friend code.)

## Testing alone

Ableton can only run once per computer. So: press Share, then in a terminal run `python fake_friend.py <code>`. Click **Yes** when it asks to join.
A fake cursor glides around Ableton, clicks, and drags real knobs. Everything you change prints in that terminal.

## Files

- `remote_script/AbletonMultiplayer/` runs inside Live.
- `app.py` is the app.
- `relay.py` is the message relay the host runs inside the app.
- `test_sync.py` is an end-to-end check that runs without Ableton.
- `build.bat` builds the Windows .exe locally. GitHub Actions builds both versions on every push.

## Security

- The code is the key: everything between you is encrypted with it (also from Cloudflare). Send it privately. Whoever has it can see the session.
- Only Live project files travel (audio, MIDI, sets, presets, devices). Your set is never replaced without LOAD THEIR SAVE.
- The connection helper (cloudflared) is pinned to one version and checked against its checksum.
- Still true: someone you let in can change your set, and a set can contain Max for Live devices. Only join people you trust.

## What syncs

- Live: knobs (also inside racks), devices and rack chains, notes, clips, samples, Simpler settings, audio clip warp mode / gain / pitch, track mute/volume/pan/sends, tempo, time signature.
- Joining: the friend gets the whole project folder (not Backup). Rejoining only downloads what changed. If the host has unsaved edits, the host's app asks them to save first.
- Undo: Ctrl+Z (Cmd+Z) only undoes your own edits. If your friend edited after you, the app undoes your last edit itself; it can't undo added or removed tracks and devices once your friend has edited since.
- Mapping a knob to a macro or LFO, or automating it, shows up in both feeds. It reaches the friend when you save.
- Changes from your friend never move your selected track, device or clip.
- Private to each computer: solo, record arm, monitoring, view. Play / stop / playhead only when the checkbox is on.
- On save: when one of you saves, the other gets **LOAD THEIR SAVE**. That brings arrangement automation, LFO and macro mappings, warp markers and everything else Live can't sync live. Your previous version goes to the project's Backup folder.
- Plugins only one of you has: the app offers **BOUNCE**. It records those tracks to audio in one real-time pass. The friend hears the audio; you keep the plugin.

## Limits

- Arrangement automation and modulation mappings sync on save, not live (Live doesn't let scripts read or write them).
- Removing a chain from a non-drum rack has to be done on both computers.
- Left/right, the friend's cursor lands at the same fraction of the visible timeline. Press "Optimize Arrangement Width" on both computers to line it up.
