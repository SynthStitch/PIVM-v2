"""PIVM wallpaper 800x480: chrome liquid-metal web + HUD log text (Y2K instrument-panel rice).
python make_wall.py [seed]"""
import os, subprocess, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter


def load_font(win, linux, size):                # Windows font if it is there, else the nearest installed one (fontconfig)
    path = 'C:/Windows/Fonts/' + win
    if not os.path.exists(path):
        path = subprocess.run(['fc-match', '-f', '%{file}', linux], capture_output=True, text=True).stdout
    return ImageFont.truetype(path, size)
W, H, S = 800, 480, 2                      # render 2x, downsample
rng = np.random.default_rng(int(sys.argv[1]) if len(sys.argv) > 1 else 7)
w, h = W * S, H * S

def blur_noise(sigma):                       # gaussian-filtered white noise via FFT
    n = rng.standard_normal((h, w))
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.fftfreq(w)[None, :]
    g = np.exp(-2 * (np.pi * sigma) ** 2 * (fx ** 2 + fy ** 2))
    r = np.real(np.fft.ifft2(np.fft.fft2(n) * g)); return r / r.std()

# web of metal: |noise| near zero = thin tubes/membranes; two scales so it branches
f = np.minimum(np.abs(blur_noise(70)), np.abs(blur_noise(38)) * 1.4)
yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
f += 0.35 * ((xx - 0.62) ** 2 * 3 + (yy - 0.5) ** 2 * 2)   # metal thins out toward the edges
mask = np.clip((0.55 - f) * 30, 0, 1)                       # soft-edged metal coverage
TH = 0.55
z = np.sqrt(np.clip(1 - (f / TH) ** 2, 0, 1))                 # round tube profile (|noise| ~ distance to centreline)
gy, gx = np.gradient(z * 30)
nz = 1 / np.sqrt(gx ** 2 + gy ** 2 + 1); nx, ny = -gx * nz, -gy * nz
# chrome: reflect a studio env (bright top, dark horizon band, soft floor)
t = ny * 0.9 + nx * 0.35
env = 0.97 - 0.9 * np.exp(-((t - 0.1) / 0.13) ** 2) - 0.55 * np.exp(-((t + 0.45) / 0.09) ** 2) + 0.1 * np.cos(t * 9)
env -= 0.6 * (1 - nz) ** 2                                # fresnel-ish dark rims
spec = np.exp(-((nx - 0.25) ** 2 + (ny + 0.45) ** 2) / 0.01)
metal = np.clip(env + spec, 0, 1)
bg = 0.93 - 0.05 * yy                                      # pale studio paper
img = bg * (1 - mask) + metal * mask
im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
# depth of field: blur a band so some metal floats out of focus
far = Image.fromarray((np.clip(blur_noise(160) * 0.9 - 0.25, 0, 1) * 255).astype(np.uint8))
im = Image.composite(im.filter(ImageFilter.GaussianBlur(14)), im, far)
im = im.resize((W, H), Image.LANCZOS).convert('RGB')
im = Image.blend(im, Image.new('RGB', (W, H), (226, 223, 214)), 0.12)   # warm beige tint (instrument panel)

for box in ((100, 34, 258, 128), (560, 194, W - 28, 288)):  # soft paper fade behind the HUD text
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).rectangle(box, fill=210)
    im = Image.composite(Image.new('RGB', (W, H), (234, 232, 226)), im, m.filter(ImageFilter.GaussianBlur(10)))
d = ImageDraw.Draw(im); INK = (24, 24, 24)
hud, tag = load_font('ARIALNB.TTF', 'Arial Narrow,Liberation Sans Narrow,DejaVu Sans Condensed:bold', 10), load_font('ARIALNB.TTF', 'Arial Narrow,Liberation Sans Narrow,DejaVu Sans Condensed:bold', 9)
def plus(x, y, r=5): d.line([(x - r, y), (x + r, y)], fill=INK); d.line([(x, y - r), (x, y + r)], fill=INK)
for x in (20, 260, W - 20):                                # crosshair grid
    for y in range(20, H - 40, 52): plus(x, y)
for y in (60, 64, 120, 230, 300, 305, 310, 360):            # tick rail
    d.rectangle([30, y, 40, y + 3], outline=INK)
def log(x, y, lines):                                      # right-aligned HUD block
    for i, l in enumerate(lines): d.text((x - d.textlength(l, font=hud), y + i * 12), l, font=hud, fill=INK)
log(250, 40, ['[PIVM.SYS]', '>> LOG ENTRY: 001', 'NODE: PIVISION / WIRED', 'AUDIO: ANALOG JACK, 2CH',
              'SIGNAL: 5 GHz, STRONG', '...', '>> "PRESENT DAY. PRESENT TIME."'])
log(W - 36, 200, ['[STANDBY.EXE]', '>> LOG ENTRY: 027', 'SURFACE: LIQUID / UNSTABLE', 'MEMORY: 906 MB, SPARSE',
                  'HEARTBEAT: SLOW, BUT PRESENT', '...', '>> WARNING: UNKNOWN VARIABLES DETECTED'])
for (x0, x1, label) in ((44, 250, 'PIVM.EXE'), (272, W - 36, 'REBOOT.EXE')):   # boxed panels with black tags
    d.rounded_rectangle([x0, 352, x1, 436], radius=3, outline=INK)
    tw = d.textlength(label, font=tag); d.rounded_rectangle([x0 + 8, 360, x0 + 16 + tw, 372], radius=2, fill=INK)
    d.text((x0 + 12, 361), label, font=tag, fill=(235, 233, 228))
im.save('pivm-wall.png'); print('ok')

# sepia night variant: invert (paper -> dark, ink -> light), then tone into browns
from PIL import ImageOps
g = ImageOps.invert(im.convert('L'))
ImageOps.colorize(g, black=(14, 11, 8), mid=(92, 74, 54), white=(226, 204, 168)).save('pivm-wall-sepia.png'); print('sepia ok')
