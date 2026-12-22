# PIVM: notes for Claude

The user switches between **Windows** and **CachyOS Linux** (dual boot) and works on this repo from both. Setup details are in `pi/SETUP.md`. Read it before changing the Pi or the study app. Give the user shell commands without a `! ` prefix.

## What's what
- `pc/study_sender.py` + `pc/sender.html`: the PC "Study Sender" app. It records the PC's speaker audio (loopback) and streams it to the Pi. The Pi transcribes it with OpenAI and sends the lines back. At the end the PC writes notes with `claude -p`, saves them to the vault, sends them to Notion, and git-pushes the vault. It has an app window (Edge `--app` on Windows) served on `127.0.0.1:8766`, with tabs for session, library and stats.
- `pi/study-deck` + `pi/study.html`: the Study screen on the Pi (menu → Study). The listening port 5151 is open only while **toggle 1 is ON** and Study is open.
- `pc/cast_screen.py`: casts the PC screen to the Pi (menu → PC Screen).
- Pi: DietPi on the LAN. Reach it with the ssh alias **`rpi2`** (root, key login, dropbear: there's no sftp, so copy files with `ssh rpi2 'cat > /path' < file`). The scripts use `$PIVM_PI` (default `rpi2`).

## Notes for working on it
- Study cat (Pi Study screen): Blender model `pc/mascot/cat.py` -> `sheet.py` -> `pi/assets/cat_sheet.png` (21 moods x 4 frames, 96 px). `pi/study-deck` `App.mood()` picks the pose; the PC sends Claude's step (`think/research/filing/upload/dizzy`) to `/run/pivm/claude` via `pi_act`. Preview in Blender: `blender -b -P cat.py -- cat_view.blend`, open it. Bump `?rows=` in `study.html` when the sheet changes (assets are cached a day).
- Pi home screen: fetch-style Skynet menu + 7-week study grass square drawn by `pivm-menu` from `/var/lib/pivm/grass.json` (the PC writes it via `push_grass`). Partial pomodoros >= 5 min are logged on reset / leaving Study.
- After deploying `study-deck`, reopen Study on the Pi (A+B, then Study). Never restart `pivm-menu` while `pgrep -c Xorg` > 0.
- Study Sender pulls the vault at startup and before each push (`git_pull`); `.stats/pomodoro.jsonl` is union-merged (vault `.gitattributes`).

## Known issues / open ideas
- A saved session whose notes were written while Claude was off ("_Notes not written yet_") can be sent later with `python pc/study_sender.py --to-notion <vault page.md>`. Write its notes first. `to_notion` skips the placeholder.
