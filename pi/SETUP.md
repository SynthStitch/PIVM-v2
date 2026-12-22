# Pi setup (DietPi bookworm, Pi 4) - what was changed by hand

Copy files: `ssh rpi2 'cat > /usr/local/bin/NAME' < pi/NAME` (no sftp-server), then `chmod +x`.

- Scripts -> `/usr/local/bin/`: `iotest` (from iotest.py), `pivm-menu`, `pwr-switch`, `volume-knob`, `led-blue`
- Units -> `/etc/systemd/system/`: `pivm-menu`, `pwr-switch`, `volume-knob`, `led-blue` (enabled); `systemctl mask getty@tty1`
- `asound.conf` -> `/etc/asound.conf` (default = jack + ALSA loopback tee, 48 kHz; needs `echo snd-aloop > /etc/modules-load.d/aloop.conf`)
- `systemctl disable epd-status` (it grabbed GPIO17/24)
- `/etc/modprobe.d/blacklist-rgb-matrix.conf`: comment out the `snd_bcm2835` blacklist
- `/boot/firmware/config.txt`: `dtparam=audio=on`, comment out `dtoverlay=disable-wifi` (backup: config.txt.bak-audio)
- `dietpi-set_hardware wifimodules enable`; Wi-Fi network block goes in `/etc/wpa_supplicant/wpa_supplicant.conf`
- `/boot/dietpi.txt`: `CONFIG_NTP_MODE=4` (timesyncd always on; boot-only sync failed before Wi-Fi was up)
- EEPROM (`rpi-eeprom-config -e`): `WAKE_ON_GPIO=1`, `POWER_OFF_ON_HALT=0` (PWR toggle on GPIO3/pin 5 wakes from halt)
- `/etc/X11/Xwrapper.config`: `allowed_users=anybody`, `needs_root_rights=yes`
- `usermod -aG tty,audio,video,input,render dietpi`
- `apt install chromium libwidevinecdm0 scrot` (Pi-repo Chromium 154 + Widevine for Spotify; scrot for screenshots)
- raspotify (Spotify Connect "PIVM"): repo `deb [signed-by=/usr/share/keyrings/raspotify_key.asc] https://dtcooper.github.io/raspotify raspotify main` (key: dtcooper.github.io/raspotify/key.asc); `/etc/raspotify/conf`: `LIBRESPOT_NAME="PIVM"`, `LIBRESPOT_BITRATE=320`, `LIBRESPOT_BACKEND=subprocess`, `LIBRESPOT_DEVICE="aplay -q -t raw -D default -f S16_LE -r 44100 -c 2"` (goes through the tee so cava sees it; librespot 0.8's own ALSA output asks for exact 44.1 kHz buffer sizes that the 48 kHz tee refuses, so it stayed silent)
- `apt install --no-install-recommends picom neofetch btop cava`, then `sh pi/rice/rice.sh` (sepia theme, top bar, `rice` tiled layout)

Pin map: see `wiring.html`.

## Study deck (menu → Study)
- `/usr/local/bin/study-deck` (backend) + `/usr/local/share/pivm/study.html` (Chrome Void glass page over the lake video, in Chromium kiosk, 127.0.0.1:8765): transcript, notes tabs, Today, pomodoro (A start/pause, B notes tab, hold B reset, hold A+B exit), dot-matrix owl. Port 5151 is open only while toggle 1 (GPIO19) is ON and the Study screen is open. The LED turns red while listening.
- OpenAI key: `/etc/pivm/openai.key` (root, 600). Set it on the Pi with `read -s K && umask 077 && printf %s "$K" > /etc/pivm/openai.key`.
- Token: `/etc/pivm/study.token` is created on first run. The PC reads it over ssh.
- PC side: `python pc/study_sender.py`. It needs `soundcard` + `numpy` and the `claude` CLI (summaries + sources go through the Claude subscription). Final notes go to `~/Documents/Study/`.
- Transcripts are stored in `/var/lib/pivm/study/*.txt`; the notes the screen shows are in `notes.txt`.
- PC exe: `cd pc && python -m PyInstaller --noconfirm --onefile --noconsole --name StudySender --icon <abs>\owl.ico --add-data "<abs>\sender.html;." --add-data "<abs>\assets;assets" --distpath dist --workpath build --specpath build study_sender.py` produces `pc/dist/StudySender.exe` (not committed). Icon: the study cat (idle frame of `pc/mascot/cat_sheet.png`), from `pc/make_icon.py` (writes `owl.ico` + `assets/icon.png`, the app window favicon = taskbar icon). Mascot: `blender -b -P pc/mascot/cat.py -- <frames>` then `python pc/mascot/sheet.py <frames> pc/mascot/cat_sheet.png`; copy the sheet to `pi/assets/` and the Pi's `/usr/local/share/pivm/assets/`. It opens its own Edge app window in the same sketch style; closing the window quits it, after any final notes finish. The Desktop shortcut "Study Sender" points at it.

## PC Screen (menu → PC Screen)
- `/usr/local/bin/screen-relay`: takes JPEG frames from `pc/cast_screen.py` on port 5152 (study token first) and shows only the newest frame in Chromium kiosk (127.0.0.1:8767, MJPEG). It runs only while the item is open; hold A+B to exit.
- PC: `python pc/cast_screen.py [fps]` (default 10). Windows: ffmpeg ddagrab; Linux: see "PC side on Linux". It captures the main monitor, scales to 800 px wide, at about 25 KB per frame.

## PC side on Linux
The PC tools also run on Linux (tested on Arch/CachyOS, Wayland + niri, PipeWire). On Windows nothing changed.
- Packages: `sudo pacman -S ffmpeg grim` (Wayland capture; `wf-recorder` is used if grim is missing). On X11, ffmpeg alone (x11grab) is enough.
- Python: `python -m venv .venv && .venv/bin/pip install numpy soundcard pillow`, then `.venv/bin/python pc/study_sender.py`. Also needs the `claude` CLI.
- Pi access: the scripts use the ssh alias `rpi2` (override it with `PIVM_PI=...`). Put it in `~/.ssh/config`: `Host rpi2` / `HostName <pi ip>` / `User root` and copy a key (`ssh-copy-id rpi2`).
- Study audio: records the default output's PipeWire/Pulse monitor (`<sink>.monitor`), the same as loopback on Windows.
- Window: a Chromium, Chrome, Brave, Edge or Vivaldi app window (`PIVM_BROWSER=<cmd>` chooses one), else the default browser. Its profile is in `~/.local/share/PIVMStudy`. The vault is the XDG Documents folder + `/Study`.
- Screen cast: on Wayland it records the focused output (`PIVM_CAST_OUTPUT=HDMI-A-1` picks one; `niri msg outputs` lists them).
- Image scripts (`pi/rice/make_banner.py`, `make_wall.py`) fall back to DejaVu fonts when Consolas / Arial Narrow / Segoe UI Symbol are missing.
- Optional binary: `pip install pyinstaller`, then `cd pc && pyinstaller --noconfirm --onefile --name StudySender --add-data "$PWD/sender.html:." --add-data "$PWD/assets:assets" --distpath dist --workpath build --specpath build study_sender.py`.
- `fusion_explode_anim.py` needs Fusion 360 (Windows/macOS only). It now writes to `renders/explode` next to itself.
- Notion: with the Notion MCP server added to Claude Code (`claude mcp add --transport http -s user notion https://mcp.notion.com/mcp`, then `/mcp` to log in), each session also goes to Notion. The course is the child page of `WGU` (`PIVM_NOTION_PAGE` picks another page; empty turns it off) with the course's name. The transcript fills `<Course>/Transcripts/<date time> session` every 2 min. At the end Claude adds the notes as a dated section to the matching topic sub-page of the course, creating the topic page if it's missing. Page URLs are cached in the vault's `.pivm.json`. The app only gets search, fetch, create and update access (no deletes).
- Claude toggle: the CLAUDE NOTES button in Study Sender turns notes + Notion off (transcript-only sessions) and on; saved in `.pivm.json`. Send saved sessions to Notion later with `.venv/bin/python pc/study_sender.py --to-notion <vault page.md>...`.
- Pomodoro: lengths live in `/var/lib/pivm/pomo.json` on the Pi (`focus`, `break`, `long` minutes, `every` = focus rounds per long break; defaults 25/5/15/4). The study deck reloads it within a second; set it from the Pomodoro card in Study Sender.
- Stats (STATS tab in Study Sender): study time comes from the session pages' front matter (`date`, `started`, `minutes`) plus finished pomodoro focus rounds, which the study deck appends to `/var/lib/pivm/pomo-log.jsonl` on the Pi (`{"t": end epoch, "min": length}`). The PC copies that log into the vault's `.stats/pomodoro.jsonl` (at most every 30 s, so stats work while the Pi is off). Overlapping time counts once. Habits are in `.stats/habits.json`; the daily goal is `goal` in `.pivm.json` (default 60 min). The `.stats` folder is committed with the vault on the next sync.

## Look: Chrome Void glass over the lake (both study pages)
- Design system: `~/Documents/cybersigil-desktop/DESIGN.md` (2px corners, 1px hairlines, Monaspace Krypton for all type like DMS, frost blue `#9FBBD0` as the only accent, used as a fill behind black text). Brief: `~/Documents/cybersigil-desktop/study-app-prompt.md`.
- Background: `sigil_lake_anim` (15 s seamless loop) as a muted looping video behind everything, poster frame `lake_poster.jpg` (frame 100) underneath. Assets live with each app: `pc/assets/` (1080p video) and `pi/assets/` -> `/usr/local/share/pivm/assets/` on the Pi. Both servers serve `/assets/...` with byte ranges. Fonts are bundled (Monaspace Krypton, the DMS font, subset to Latin WOFF2). The Pi video is 854x480 at 12 fps (`<video data-fps="12">`): on the Pi 4, 1080p, 720p and even 400x240 at 24 fps all dropped to the still image (the GPU process tops out drawing 24 fps), while 480p at 12 fps keeps the blur on.
- Panels are frosted glass. The opacities are measured against the video, not guessed: 65% white with a 14 px blur keeps `#0A0C10` at 8.5:1 and `#3A3F47` at 4.6:1 over the darkest blurred frame. The dark theme (button on the PC, 19:00-07:00 or hold A on the Pi) uses 75% black glass with `#eceef2` / `#b1b4ba` text.
- Fallback (the `fx` script at the end of each page): after load it measures the frames the video actually shows and the page frame rate. It steps glass (blur) -> flat (no blur, 75% / 85% panels) -> still (poster only) when the video shows < 20 of 24 fps, drops > 10% of frames, or the page draws < 24 fps. `?fx=glass|flat|still` forces a mode. The result is reported to `/fx/` and shows as `fx` in `/state`.
- The Pi page reloads itself when `study.html` changes on disk (`page` mtime in `/state`), so a deploy shows without reopening Study.
- Previous look: `git show ee20b0c:pi/study.html` and `ee20b0c:pc/sender.html` (the paper/sketch style). Pi backups from the switch: `study-deck.bak-glass`, `study.html.bak-glass`.
