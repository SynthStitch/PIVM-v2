"""PIVM cybersigil: symmetric chrome biomech emblem as an RGBA PNG (transparent background),
shown floating over the rice tiles by `sigil`. Also writes a plain dark wallpaper.
python make_sigil.py [seed]"""
import sys, numpy as np
from PIL import Image, ImageDraw

def chrome_emblem(size=420, seed=5):
    r = np.random.default_rng(seed); h = w = size
    def bn(sig):
        n = r.standard_normal((h, w)); fy, fx = np.fft.fftfreq(h)[:, None], np.fft.fftfreq(w)[None, :]
        q = np.real(np.fft.ifft2(np.fft.fft2(n) * np.exp(-2 * (np.pi * sig) ** 2 * (fx ** 2 + fy ** 2)))); return q / q.std()
    f = np.minimum(np.abs(bn(30)), np.abs(bn(16)) * 1.3)
    f = np.minimum(f, f[:, ::-1])                                   # mirror: symmetric biomech
    yy, xx = np.mgrid[0:h, 0:w] / size - 0.5
    f += 2.2 * np.clip(np.hypot(xx * 1.25, yy) - 0.33, 0, None)     # fades out to an oval
    TH = 0.5; z = np.sqrt(np.clip(1 - (f / TH) ** 2, 0, 1)); mask = np.clip((TH - f) * 30, 0, 1)
    gy, gx = np.gradient(z * 22); nz = 1 / np.sqrt(gx ** 2 + gy ** 2 + 1); nx, ny = -gx * nz, -gy * nz
    t = ny * 0.9 + nx * 0.35
    env = 0.95 - 0.9 * np.exp(-((t - 0.1) / 0.13) ** 2) - 0.55 * np.exp(-((t + 0.45) / 0.09) ** 2) + 0.1 * np.cos(t * 9)
    env -= 0.6 * (1 - nz) ** 2; env += np.exp(-((nx - 0.25) ** 2 + (ny + 0.45) ** 2) / 0.01)
    v = np.clip(env, 0, 1) * mask
    rgb = np.stack([v * 0.86, v * 0.95, v * 0.88], -1)              # faint green cast
    return Image.fromarray((rgb * 255).astype(np.uint8)), Image.fromarray((mask * 255).astype(np.uint8))


def pyramid(size=420):                                              # skynet: banded pyramid with a glowing eye
    from PIL import ImageFilter
    v = Image.new('L', (size, size)); d = ImageDraw.Draw(v)
    top, l, r, b = (size // 2, 30), (30, size - 50), (size - 30, size - 50), size - 50
    d.polygon([top, l, r], outline=255, width=9)
    for y in range(top[1] + 60, b, 26):                                 # horizontal bands, clipped to the triangle
        k = (y - top[1]) / (b - top[1]); half = k * (r[0] - l[0]) / 2
        d.line([(size // 2 - half + 14, y), (size // 2 + half - 14, y)], fill=110, width=3)
    cx, cy = size // 2, int(size * 0.58)
    d.ellipse([cx - 70, cy - 34, cx + 70, cy + 34], fill=0, outline=255, width=7)
    d.ellipse([cx - 24, cy - 24, cx + 24, cy + 24], fill=255)
    glow = v.filter(ImageFilter.GaussianBlur(6))
    v = Image.fromarray(np.maximum(np.asarray(v), (np.asarray(glow) * 0.8).astype(np.uint8)))
    return v.convert('RGB'), v


seed = int(sys.argv[1]) if len(sys.argv) > 1 else 5
em, m = pyramid()                                                 # chrome_emblem(seed=seed) = the old sepia-rice sigil
em = em.convert('L').convert('RGB')                              # neutral silver over any palette
rgba = em.copy(); rgba.putalpha(m)
rgba.resize((300, 300), Image.LANCZOS).save('sigil.png')

wall = Image.new('RGB', (800, 480), (10, 2, 2)); d = ImageDraw.Draw(wall)
for y in range(0, 480, 3): d.line([(0, y), (800, y)], fill=(18, 4, 4))   # faint scanlines, nothing else
wall.save('pivm-wall-plain.png'); print('ok')

# density grid for sigil-ascii: 120x60 cells (cells are ~2:1 tall), digits 0-9 = ink density
a = np.asarray(rgba.resize((120, 60), Image.LANCZOS)).astype(float) / 255
dens = a[..., 3] * (0.35 + 0.65 * a[..., 0])
open('sigil.txt', 'w', newline='\n').write('\n'.join(''.join(str(min(9, int(v * 10))) for v in row) for row in dens) + '\n')
print('sigil.txt')
