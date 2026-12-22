# PIVM

**A Raspberry Pi 4 desk monitor in a 3D-printed case styled after Sony's PVM broadcast monitors.**

![Exploded view of the PIVM case](assembly_guide/img/exploded.png)

## Why

Sony's PVM ("Professional Video Monitor") CRTs were the monitors in TV studios and edit bays from the 80s to the 2000s. They had a gray steel case, side handles, rows of vent slots, a strip of buttons under the screen, and warning and serial labels on the sides. They looked like tools.

PIVM borrows that look for a small modern build: a 7" screen and a Pi 4 in a case that looks like a scaled-down studio monitor. It sits on the desk as a second screen that does a few jobs well. The physical controls on the front (two buttons, three toggles, a volume knob, an activity LED) run it, so you don't need a keyboard.

It's a personal project, not a product. Not affiliated with or endorsed by Sony.

## What it does

The Pi boots into a full-screen terminal menu on the 7" screen. You move with button B and select with button A.

| Menu item | What it does |
|---|---|
| Today | three daily tasks. Flipping toggle 1, 2 or 3 checks one off |
| Study | a study screen: live lecture transcript, notes, a pomodoro timer and an animated cat mascot (see below) |
| PC Screen | shows your PC's screen on the PIVM, cast over the LAN |
| YouTube / Spotify | Chromium kiosk, plus a Spotify Connect speaker named "PIVM" |
| Desktop | a themed, tiled X desktop with btop, cava and neofetch |
| Status / IO test / Console / Shut down | system info, a check for every button and switch, a shell, a clean shutdown |

The knob sets the volume. The PWR toggle shuts the Pi down cleanly and wakes it from halt.

### Study mode

When toggle 1 is on and Study is open, the PC app (`pc/study_sender.py`) records whatever your PC is playing, such as an online lecture, and streams it to the Pi. The Pi transcribes it with OpenAI speech-to-text and shows the lines as they come in. When the session ends, the PC writes study notes with the `claude` CLI, saves them as Markdown in a notes folder, and can file them in Notion. A stats tab tracks study time and habits, and the Pi's home screen shows a 7-week "grass" grid of study days.

## Hardware

- Raspberry Pi 4
- HMTECH 7" 800×480 HDMI screen
- PAM8403 amplifier with two salvaged TV speakers (Samsung, 6 Ω 10 W)
- Front controls: 2 arcade-style buttons, 3 toggles + a PWR toggle, a rotary encoder, an LED
- Noctua NF-A9x14 fan outside the back cover, on 12 V from an MT3608 boost converter
- Magnets (6×2, 5×2 mm discs) for the back cover, side labels and Gridfinity floor
- M2 and M3 socket-head screws (full list in the spec sheet)

## The case

Printed in PETG on a Bambu A1 with the AMS: a gray body, black trim, orange accents, and multicolor text and labels printed in place.

- The front control strip is four swappable plates (buttons, toggles, encoder), each held by four screws
- The side labels and back cover are held by magnets, so they come off without tools
- The floor is a removable Gridfinity 4×2 baseplate, so the Pi and amp sit in bins and lift out
- The speakers sit in a removable tray under the top vents
- Every part prints without supports
- The back cover is plain, ready for your own art as a raised second-colour layer

## Repo layout

| Path | What |
|---|---|
| `PIVM_ALL_PARTS.3mf` | every printable part, one Bambu plate per print job. Filament slots: 1 white, 2 gray, 3 orange, 4 black |
| `batch*/` | per-part STLs (one per colour) and a multicolor 3MF for each batch |
| `PIVM_spec_sheet.md` | every dimension, fastener, GPIO pin and print setting |
| `assembly_guide/index.html` | step-by-step assembly guide (open it in a browser) |
| `pi/` | the Pi side: menu, services, study screen, desktop theme (`rice/`), wiring diagram (`wiring.html`), and `SETUP.md` |
| `pc/` | the PC side: Study Sender app and screen cast, for Windows and Linux |
| `renders/` | renders and the exploded-view GIF |
| `make3mf.py`, `plates3mf.py`, `build_all.py` | rebuild the 3MFs from the STLs: `python build_all.py` |

The source CAD is a Fusion 360 document; the STLs are exported from it.

## Building one

1. **Print:** open `PIVM_ALL_PARTS.3mf` in Bambu Studio. Orientation and colours for each part are in the spec sheet.
2. **Assemble:** follow `assembly_guide/index.html`. GPIO pins are in the spec sheet and in `pi/wiring.html`.
3. **Pi software:** DietPi (bookworm). `pi/SETUP.md` lists every change made by hand, the scripts to copy and the services to enable.
4. **PC software (optional, for Study and PC Screen):** Python with `numpy`, `soundcard` and `pillow`, plus `ffmpeg` and the `claude` CLI. See "PC side on Linux" in `pi/SETUP.md`.

Study mode needs your own OpenAI API key, stored on the Pi in `/etc/pivm/openai.key`. No keys are kept in this repo.

## Credits

- Fonts: Monaspace Krypton (SIL Open Font License, license included)
