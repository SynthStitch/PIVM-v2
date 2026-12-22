# PIVM — dimension & spec sheet

Units: mm. Model axes: **X** = width (+right, seen from front), **Y** = depth (0 = front face, + toward back), **Z** = height (0 = underside of shell).
Source of truth is the Fusion model; this sheet mirrors it. Values marked *(assumed)* are not yet measured on real parts.

## Overall envelope

| | W (X) | D (Y) | H (Z) |
|---|---|---|---|
| Shell only (incl. back rim) | 206 | 133 | 188 |
| + back cover (inset in the rim) | 206 | 133 | 188 |
| + side frames (2.5 each side) | 211 | 133 | 188 |
| + side screw heads (3 each side) | 217 | 133 | 188 |
| + handles (18.5 forward) | 217 | 151.5 | 188 |
| + feet (3 under) | 217 | 151.5 | 191 |

Shell wall 3.0, outer edge fillet R3. Inside cavity ≈ 200 × 127 × 182.

## Screen (HMTECH 7", board HC_PHX070-A92-V3)

| Item | Value |
|---|---|
| Panel module | 164.9 × 100 × **9.0** deep (LCD + driver PCB, measured) |
| Right-side port windows | 2 through wall + side frame, Y 14 → 45° tapered top (support-free): HDMI window Z 126–151, micro-USB + ON/OFF window Z 96–123 (3 mm bar between); straight plugs reach through, switch reachable |
| HDMI cable route | under the speaker tray, up the right side outside the tray to the 90° adapter |
| Port spacing (measured) | HDMI outer edge → micro-USB far edge 31.2 (≈8.5 gap); switch ≈7 past micro-USB. Assumed order top→bottom: HDMI Z 129–144, micro-USB ≈113–120.5, switch ≈100–106 (verify HDMI is the TOP end when mounted) |
| HDMI port depth from panel front | **15.1** (port edge only) |
| Ports (one short edge, faces RIGHT wall from front) | HDMI IN (full size), 5V IN (micro-USB), ON/OFF slide switch — reachable through the right-side lower port window |
| Board extras | I²C header (+5V, GND, SCL, SDA), 4 corner mounting holes |
| Panel front face position | Y 18.2, centred X 0, Z 66–166 (centre Z 116) |
| Visible window in tunnel floor | 156 × 88, R2 |
| Bezel tunnel | outer 186 × 118 R18 at Y 0 → 45° taper, 15 deep |
| Retention | 45° seat skirt behind the tunnel walls (support-free; flat seat at Y 18.2, 24/24 contact) + locating walls (left, top, right tabs; bottom walls REMOVED — driver PCB hangs 1–2 mm below the panel) + 4 snap hooks catching 0.4 behind the 9 mm module (Y 27.6); bottom hooks X ±40, top hooks X ±70 |
| Install | from back, bottom edge under lower hooks, tilt top in (speaker tray out first) |

## Front

| Item | Value |
|---|---|
| Bezel frame | outer 200 × 132 R6, inner 186 × 118 R18, 2.0 thick (Y −2…0) |
| Bezel screws | 4 × M3×12 at X ±95, Z 58 / 174 (clear of side screws); posts Ø7, pilot Ø2.5 |
| Wordmark "PIVM" + orange stripe | inlay 0.6 deep, Z ≈ 45–49 |
| Control strip opening | 190 × 40, Z 4–44 (centre Z 24) |
| Control carrier | 4 bays at 47.5 pitch (X −71.25 / −23.75 / 23.75 / 71.25), windows 42.5 × 36, Y 3–8 |
| Control plates | 47.1 × 39.4 × 2.5, **4 × M2×8 front screws each** at bay ±21.05, Z 6.3 / 41.7 (plate clearance Ø2.4, carrier corner blocks with Ø1.7 pilots); no clips |
| Plate holes | button **Ø17.5** (red buttons, X bay −10.25 / +10.25, 3 mm web) · toggle Ø12.5 · LED Ø5 · encoder shaft Ø8.5 |
| Encoder board | 35.2 × 35.2, standoffs at ±15.1 *(assumed — measure hole spacing)*, 7 tall, M2 pilot Ø1.7 |
| Handles | swept D-loop, section 6 × 7 R2.5, 15 out from face, R8 bends, pads 6 × 10 × 3, at X ±99 |
| Handle screws | 2 × M3×20 each, driven from inside, at Z 5 and 42; shell clearance Ø3.4, handle pilot Ø2.5 |

## Sides

| Item | Value |
|---|---|
| Side frames | outer 122 × 180 R4 (Y 4–126, Z 4–184), band 6 wide, inner R7, 3.0 thick |
| Side screws | 4 × M3×12 per side at 8.6 inset from frame edges; teardrop posts Ø7 (45° underside), pilot Ø2.5 |
| PVM vent blocks | 2 columns (Y 77–95, 99–117) × 17 slots, each 18 × 3, Z 58–169 in 3 groups |
| Label pockets | plate outline +0.15/side, 2.7 deep; 2.5 inner backing pad behind each pocket (wall + pad = 3.2 behind magnets) |
| Label plates | 48 × 16 (orange) · 48 × 26 (spec/serial); RIGHT side moved low: orange Z 18–34, spec Z 38–64; LEFT side unchanged: warning Z 150–166, serial Z 118–144; Y 16–64, **2.6 thick** |
| Label magnets | 2 per plate, **5 × 2 mm** discs at Y 19.5 / 60.5 (Z 158 small plates, Z 124 tall plates); pockets Ø5.2 × 2.2 in plate back (0.4 skin to face) and in the shell pad — 16 magnets total |

## Top, floor, back

| Item | Value |
|---|---|
| Top vents | 12 slots 3.5 × 80, running front-to-back, X −46…46, Y 40–120 |
| Floor vents (under Pi) | 4 groups of 4 slots 2.5 × 16 under the Pi-bin cell centres |
| Feet | 4 × Ø12 × 3 at X ±88, Y 14 / 116 |
| Back cover | **199.4 × 181.4 × 3, sits INSIDE a 3 mm rim** (shell walls extended to Y 133) on a continuous inner ledge (Y 128–130, 45° underside); 0.3 clearance all round; no tabs |
| Back magnets | 8 × (6×2 disc) at X ±94.5, Z 9 / 179.5: cover pockets **Ø6.0 × 2.2 press-fit** (0.8 skin outside); printed shell still has Ø8.2 × 2.2 pockets in Ø14 posts → press-fit sleeves (OD 8.2 / ID 6.0 × 2.2, batch7) until the next shell revision |
| Back cut-outs | Pi port window 58 × 22 at Z 26 (raised for the Gridfinity bin) · power slots 14 × 9 (left, used; right spare) · speaker vents X ±71–95 |
| Back art | none in this release: the cover is plain gray. Add your own as a raised 0.6 body (see Print settings) |
| Finger notch | 24 wide, top centre of shell back edge |
| Fan (Noctua NF-A9x14 PWM, 12 V via MT3608 boost) | mounted OUTSIDE the back cover, centred X 0, Z 44–136 (centre Z 90); cover has 15 slots × 3 on a 5 mm pitch filling the fan circle (Z 52–131, R42) + 12 × 8 cable hole (Z 47–55) + 4 × Ø2.5 pilots at X ±41.25, Z 48.75 / 131.25 |
| Fan guard | 97 × 96 × 16 pod (2 mm slotted face, 3 ribs), clamps the fan to the cover with 4 × M3×20 through the fan holes (1 mm tip inside, 1.9 gap to the tray); prints face-down |
| Inline fuse cover | for a 6 × 32 mm 10 A fuse with wires soldered to the caps: 2-part box 56 × 20 × 15, Ø9 fuse bore, Ø2.6 wire exits, 2 × M2×8 (counterbored lid); parked at X 250 in the model |

## Internals

| Item | Value |
|---|---|
| Raspberry Pi 4 | on the 2×2 Gridfinity bin: board X −28…28, Y 42–127, Z 15–16.5 (ports to Z 32.5); 4 × M2×6 into bin standoffs |
| PAM8403 amp | **30 × 30 board** on the 1×1 Gridfinity bin: X −78…−48, Y 49.6–79.6, Z 12.75–14.35; slides in from the back between rails (30.4 gap, 0.8 lips at Z 15.55, front stop) |
| Speakers | 2 × Samsung BN96-60625A (Sung Ju), 6 Ω 10 W, 119.3 × 94.4 × 34.9; driver on a 119.3 × 34.9 face, port duct on the end |
| Speaker layout | both on edge, drivers UP under the top vents, **magnet faces pointing OUTWARD** (front box magnet toward screen, rear box toward back cover): A at Y 35.4–70.3, B at Y 92–126.9 (21.7 gap), X ±59.65, Z 87.6–182 |
| Speaker tray (removable) | floor Z 84.5–87.6, Y 34.2–128.1; walls X ±60.05–62.55 up to Z 181; 45° lips ride ceiling V-rails X ±63.2–69.5; end lips + 21 mm spacer block (10 tall) keep the boxes apart; floor + side-wall cable windows per bay; remove the blue rubber pegs |
| Amp output | PAM8403 ≈ 1.5–2 W/ch into 6 Ω at 5 V (upgrade option: 2 × MAX98357A I²S) |
| Gridfinity floor | removable **4×2 Gridfinity baseplate insert** (168 × 84 × 7.65, X ±84, Y 42.5–126.5, floor Z 3 → top Z 10.65), standard 42 mm profile (2.15 @45° / 1.8 / 0.7 @45°), **6.0 × 2.4 press-fit** magnet pockets (bins too) at ±13, 18 mm centre vents; drops onto 2 floor pegs Ø5 at (±42, 84.5) |
| Gridfinity bins | Pi 4 bin 2×2 (cells X ±21, Y 63.5/105.5; M2 standoffs to Z 15.0) · PAM8403 bin 1×1 (cell −63, 63.5; rails for 30 × 30 board) · 3 free cells: (−63, 105.5), (63, 63.5), (63, 105.5) |
| Wire trunk | along front wall Y ≈ 14, Z ≈ 47, 4 zip-tie anchors |

## GPIO

| Part | GPIO | Pin |
|---|---|---|
| Button A / B | 17 / 27 | 11 / 13 (GND 9) |
| Encoder A / B | 23 / 24 | 16 / 18 (GND 20) |
| ACT LED (330 Ω) | 12 | 32 (GND 34) |
| Toggles 1 / 2 / 3 / PWR | 5 / 6 / 13 / 19 | 29 / 31 / 33 / 35 (GND 39) |
| Amp power | 5V / GND | 2 / 6 |
| Screen power | 5V / GND | 4 / 14 |

## Fasteners & hardware

| Qty | Part | Where |
|---|---|---|
| 4 | M3×20 socket head | handles (from inside) |
| 4 | M3×20 socket head | fan guard → fan → back cover |
| 2 | M2×8 socket head | fuse cover |
| 12 | M3×12 socket head | bezel frame (4), side frames (8) |
| 8 | M2×6 socket head | Pi (4), encoder board (4) |
| 16 | M2×8 socket head | IO plates, 4 corners each (front) |
| 8 | 8×2 mm neodymium disc | back cover |
| up to 32 + 4 per bin cell | 6×2 mm neodymium disc (Gridfinity standard) | optional: insert pockets + bin feet |
| 16 | 5×2 mm neodymium disc | side label plates (8 in plates, 8 in shell) |
| 3 | small zip ties | wire trunk |

## Print settings (Bambu A1, PETG)

| Part | Orientation | Colours |
|---|---|---|
| Shell | front face down, textured PEI + glue | gray + black wordmark + orange stripe (first 3 layers) |
| Back cover | **inside face down** (any art goes raised 0.6 on top) | gray |
| Bezel frame | **back face down**, script raised 0.6 on top | black + white "Pivision" |
| Control plates | **back face down**, labels raised 0.4 on top (encoder plate stays front-down + inlay: its standoffs are on the back) — one file: batch4_io_plates/PIVM_io_plates_multicolor.3mf | black + white labels/ring, orange PWR |
| Label plates | **magnet pockets down**, text raised 0.4 on top — one file: batch3_labels/PIVM_side_labels_multicolor.3mf | orange/white/black + inlay |
| Side frames, tray, feet | flat | black / gray / black (TPU feet optional) |
| Handles | on inner 6 mm face | black |

Text style: shell wordmark/stripe and encoder plate stay as flush inlays printed on the bed (both must print front-down). Everything else is RAISED at export time: the inlay pocket is filled and the text body pushed outward by its depth — 0.6 (bezel, back cover) · 0.4 (plates, labels). The Fusion model still shows them as inlays. Minimum printable stroke used: 0.55.
