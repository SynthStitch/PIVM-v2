"""Skynet banner art for the PIVM screens, rendered from the original Hermes skin (joeynyc/hermes-skins, skins/skynet.yaml,
MIT): banner_logo (box-drawn SKYNET) and banner_hero (braille pyramid eye), with the skin's per-line colours.
Braille, blocks and box lines are drawn procedurally (pixel-exact at any cell size, no font needs those glyphs).
Writes:
  skynet-screen.bin  menu framebuffer layer: '>HHB' w, h, n + n x '>HH' row (y, h) + base RGB565 LE + selected RGB565 LE
  skynet-screen.png  preview of the console home screen art
  skynet-fetch.png   408x238 tile for the desktop rice (shown by `banner` as the rice-fetch window)
python make_banner.py   (PC side; Pillow + numpy)"""
import os, re, struct, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont


def load_font(win, linux, size):                # Windows font if it is there, else the nearest installed one (fontconfig)
    path = 'C:/Windows/Fonts/' + win
    if not os.path.exists(path):
        path = subprocess.run(['fc-match', '-f', '%{file}', linux], capture_output=True, text=True).stdout
    return ImageFont.truetype(path, size)

LOGO = r"""[#880000]███████╗    ██╗  ██╗    ██╗   ██╗    ███╗   ██╗    ███████╗    ████████╗[/]
[#990000]██╔════╝    ██║ ██╔╝    ╚██╗ ██╔╝    ████╗  ██║    ██╔════╝    ╚══██╔══╝[/]
[#BB0000]███████╗    █████╔╝      ╚████╔╝     ██╔██╗ ██║    █████╗         ██║[/]
[#CC0000]╚════██║    ██╔═██╗       ╚██╔╝      ██║╚██╗██║    ██╔══╝         ██║[/]
[#DD0000]███████║    ██║  ██╗       ██║       ██║ ╚████║    ███████╗       ██║[/]
[bold #FF0000]╚══════╝    ╚═╝  ╚═╝       ╚═╝       ╚═╝  ╚═══╝    ╚══════╝       ╚═╝[/]""".splitlines()
HERO = """[#330000]⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢀⡀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀[/]
[#330000]⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢠⡾⢻⣄⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀[/]
[#330000]⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣠⠟⠀⠀⠹⣆⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀[/]
[#330000]⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣴⠋⠀⠀⠀⠀⠘⢧⡀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀[/]
[#550000]⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢀⡾⠁⠀⢀⡼⢳⡀⠀⠈⢷⡄⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀[/]
[#FF0000]⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢠⡟⠁⣀⢤⣞⣉⣉⣻⡄⢄⠀⠻⣄⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀[/]
[#FF0000]⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣰⠏⢀⠎⣴⠟⠉⠉⠉⠉⠛⣦⡑⡄⠙⣦⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀[/]
[#FFDDDD]⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣼⠃⠀⡎⣼⠃⠀⣶⣿⣿⣷⡀⠘⣷⢸⠀⠘⢷⡀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀[/]
[#FFDDDD]⠀⠀⠀⠀⠀⠀⠀⠀⠀⢀⡾⠁⠀⠀⣷⢻⡄⠀⢿⣿⣿⡿⠃⢀⣿⢷⡀⠀⠈⢳⡄⠀⠀⠀⠀⠀⠀⠀⠀⠀[/]
[#FFAAAA]⠀⠀⠀⠀⠀⠀⠀⠀⣠⠟⠀⠀⢀⡾⠑⢌⠻⣤⣀⠈⠁⣀⣠⠾⡡⠋⢳⡀⠀⠀⠹⣆⠀⠀⠀⠀⠀⠀⠀⠀[/]
[#FF0000]⠀⠀⠀⠀⠀⠀⠀⣴⠋⠀⠀⢠⡞⠀⠀⠀⠑⠪⢍⣛⣛⡩⠥⠊⠀⠀⠀⠹⣄⠀⠀⠘⣧⡀⠀⠀⠀⠀⠀⠀[/]
[#550000]⠀⠀⠀⠀⠀⢀⡼⠃⠀⠀⣠⠏⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠙⣆⠀⠀⠈⢷⡀⠀⠀⠀⠀⠀[/]
[#550000]⠀⠀⠀⠀⢠⡞⠁⠀⠀⣰⠋⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠘⢦⠀⠀⠀⠻⣄⠀⠀⠀⠀[/]
[#990000]⠀⠀⠀⣰⠟⠀⠀⠀⠼⠷⠶⠶⠶⠶⠶⠶⠶⠶⠶⠶⠶⠶⠶⠶⠶⠶⠶⠶⠶⠶⠾⠷⠀⠀⠀⠙⣆⠀⠀⠀[/]
[#770000]⠀⠀⣴⣋⣀⣀⣀⣀⣀⣀⣀⣀⣀⣀⣀⣀⣀⣀⣀⣀⣀⣀⣀⣀⣀⣀⣀⣀⣀⣀⣀⣀⣀⣀⣀⣀⣘⣧⡀⠀[/]
[#CC0000]⠀⠘⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠃⠀[/]
[bold #FF4444]⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀◉[/] [#CC0000]DEFENSE NETWORK[/] [bold #FF4444]◉⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀[/]""".splitlines()
BG, BORDER, TITLE = (10, 2, 2), (0x8B, 0, 0), (0xFF, 0, 0)        # BG = pivm.vtrgb color 0; border/title = skin colours
S = 3                                                             # supersample
TEXT = load_font('consolab.ttf', 'Consolas,DejaVu Sans Mono:bold', 10)    # placeholder size; re-made per cell size
SYM = ('seguisym.ttf', 'Segoe UI Symbol,DejaVu Sans,Noto Sans Symbols 2')


# h<y><x0><x1> / v<x><y0><y1>; '-'/'+' = the two rails either side of the centre
BOX = {'═': ['h-LR', 'h+LR'], '║': ['v-TB', 'v+TB'],
       '╔': ['h--R', 'v--B', 'h++R', 'v++B'], '╗': ['h-L+', 'v+-B', 'h+L-', 'v-+B'],
       '╚': ['h+-R', 'v-T+', 'h-+R', 'v+T-'], '╝': ['h+L+', 'v+T+', 'h-L-', 'v-T-']}


def spans(line):                                                  # Rich markup -> [(text, (r,g,b)), ...]
    out = []
    for m in re.finditer(r'\[(?:bold )?#([0-9A-Fa-f]{6})\](.*?)\[/\]|([^\[]+)', line):
        if m.group(3): out.append((m.group(3), (200, 200, 200)))
        else: out.append((m.group(2), tuple(int(m.group(1)[i:i + 2], 16) for i in (0, 2, 4))))
    return out


def draw_cell(d, ch, x, y, cw, chh, col, font, sym):
    o = ord(ch)
    if ch in ' \u2800': return
    if 0x2800 < o <= 0x28FF:                                      # braille: 2x4 dots
        bits = o - 0x2800; r = max(1, cw * 0.17)
        for b, (dx, dy) in enumerate([(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2), (0, 3), (1, 3)]):
            if bits >> b & 1:
                cx, cy = x + cw * (0.3 + 0.4 * dx), y + chh * (0.14 + 0.24 * dy)
                d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col)
        return
    if ch == '█': d.rectangle([x, y, x + cw - 1, y + chh - 1], fill=col); return
    if ch in BOX:                                                 # double box lines: segments around the cell centre
        t = max(1, cw * 0.12); g = cw * 0.18; mx, my = x + cw / 2, y + chh / 2
        X = {'L': x, 'R': x + cw, '-': mx - g, '+': mx + g}; Y = {'T': y, 'B': y + chh, '-': my - g, '+': my + g}
        for seg in BOX[ch]:
            if seg[0] == 'h': yy = Y[seg[1]]; d.rectangle([X[seg[2]], yy - t / 2, X[seg[3]], yy + t / 2], fill=col)
            else: xx = X[seg[1]]; d.rectangle([xx - t / 2, Y[seg[2]], xx + t / 2, Y[seg[3]]], fill=col)
        return
    f = sym if ch in '◉' else font
    d.text((x + cw / 2, y + chh / 2), ch, font=f, fill=col, anchor='mm')


def render(lines, cw, chh):                                       # lines of markup -> RGB image (supersampled cells)
    cols = max(sum(len(t) for t, _ in spans(l)) for l in lines)
    W, H = int(cols * cw * S), int(len(lines) * chh * S)
    im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
    font = load_font('consolab.ttf', 'Consolas,DejaVu Sans Mono:bold', int(chh * S * 0.8))
    sym = load_font(*SYM, int(chh * S * 0.75))
    for r, l in enumerate(lines):
        c = 0
        for text, col in spans(l):
            for ch in text:
                draw_cell(d, ch, c * cw * S, r * chh * S, cw * S, chh * S, col, font, sym); c += 1
    return im.resize((max(1, W // S), max(1, H // S)), Image.LANCZOS)


def paste_center(dst, im, x, y, w):
    dst.paste(im, (x + (w - im.width) // 2, y))


# ---- console home screen: 800x480, text cells 14x28 (57x17). Art in rows 0-4 (logo) and the left of rows 6-15 (hero);
# pivm-menu draws the menu on the right of the box with curses and blits only these RECTS.
scr = Image.new('RGB', (800, 480), BG); d = ImageDraw.Draw(scr)
logo = render(LOGO, 10.4, 20)
paste_center(scr, logo, 0, 12, 800)
bx0, by0, bx1, by1 = 4, 150, 795, 445                             # the red box; bottom edge clears the hint row (y 448+)
d.rectangle([bx0, by0, bx1, by1], outline=BORDER, width=2)
f = load_font('consolab.ttf', 'Consolas,DejaVu Sans Mono:bold', 15)
title = ' PIVM // SKYNET v1.0 · local '
tw = d.textlength(title, font=f); d.rectangle([400 - tw / 2 - 2, by0 - 9, 400 + tw / 2 + 2, by0 + 9], fill=BG)
d.text((400, by0), title, font=f, fill=TITLE, anchor='mm')
hero = render(HERO, 8.4, 16.5)
scr.paste(hero, (24, 162))

# menu panel, drawn like the Hermes fetch's "Available Tools" list: red section headers, dim-red labels, light names.
# Must match the items order in pivm-menu. sel = the same screen with every row highlighted; the menu blits row i from it.
MENU = [('Available Tools', [('focus', 'Today'), ('focus', 'Study'), ('cast', 'PC Screen'), ('media', 'YouTube'), ('media', 'Spotify')]),
        ('System', [('x11', 'Desktop'), ('system', 'Status'), ('gpio', 'IO test'), ('tty', 'Console'), ('power', 'Shut down')])]
HEAD, LABEL, NAME, BAR, MARK = (0xFF, 0x22, 0x22), (0x99, 0, 0), (0xE0, 0xD0, 0xD0), (0x4A, 0, 0), (0xFF, 0x44, 0x44)
fh, fr = load_font('consolab.ttf', 'Consolas,DejaVu Sans Mono:bold', 16), load_font('consola.ttf', 'Consolas,DejaVu Sans Mono', 16)
sel = scr.copy(); ds = ImageDraw.Draw(sel)
y, LH, rows = 160, 21, []
for head, items in MENU:
    for dd in (d, ds): dd.text((404, y), head, font=fh, fill=HEAD)
    y += LH + 2
    for label, name in items:
        ds.rectangle([400, y - 1, 612, y + LH - 3], fill=BAR)           # stops short of the grass square (x 622+)
        for dd, mark in ((d, ''), (ds, '▸')):
            dd.text((410, y), mark, font=fr, fill=MARK)
            dd.text((428, y), label, font=fr, fill=MARK if mark else LABEL)
            dd.text((520, y), name, font=fh if mark else fr, fill=(255, 255, 255) if mark else NAME)
        rows.append((y - 1, LH - 1)); y += LH
    y += 6
assert y < by1, y                                                  # list must fit the box
# grass square header (pivm-menu draws the 7x7 study grid under it, x 622-755, y 186-319, from /var/lib/pivm/grass.json)
for dd in (d, ds): dd.text((622, 160), 'Study', font=fh, fill=HEAD); dd.text((680, 162), '7 wk', font=fr, fill=LABEL)

scr.save('skynet-screen.png'); sel.save('skynet-screen-sel.png')
def rgb565(im):
    a = np.asarray(im).astype(np.uint16)
    return (((a[..., 0] >> 3) << 11) | ((a[..., 1] >> 2) << 5) | (a[..., 2] >> 3)).astype('<u2').tobytes()
hdr = struct.pack('>HHB', 800, 480, len(rows)) + b''.join(struct.pack('>HH', *r) for r in rows)
open('skynet-screen.bin', 'wb').write(hdr + rgb565(scr) + rgb565(sel))

# ---- desktop rice fetch tile (408x238): logo over the hero
tile = Image.new('RGB', (408, 238), BG)
paste_center(tile, render(LOGO, 5.4, 11), 0, 4, 408)
paste_center(tile, render(HERO, 4.9, 9.4), 0, 72, 408)
tile.save('skynet-fetch.png')
print('ok', logo.size, hero.size)
