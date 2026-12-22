"""Blender frames -> halftone sprite sheet for study.html.
python sheet.py <frames_dir> <out.png>   rows = moods (MOODS order), columns = frames; SIZE px cells.
Halftone: ordered 4x4 Bayer dither down to 4 inks (black, navy, blue, pale blue, white), hard alpha. numpy + Pillow."""
import sys, glob, os, numpy as np
from PIL import Image

MOODS = ['idle', 'listen', 'write', 'happy', 'sleep', 'dizzy', 'tired', 'stretch', 'bored', 'study', 'lecture', 'shock', 'think', 'research', 'filing', 'upload', 'wave', 'celebrate', 'nightowl', 'snack', 'yawn']
SIZE = 96
INKS = np.array([(0, 0, 0), (0x16, 0x16, 0x5a), (0x24, 0x24, 0xff), (0xaa, 0xb8, 0xff), (255, 255, 255)], float)
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - 0.5


def halftone(im):
    a = np.asarray(im.convert('RGBA').resize((SIZE, SIZE), Image.LANCZOS), float)
    rgb = a[..., :3] + BAYER[np.indices((SIZE, SIZE))[0] % 4, np.indices((SIZE, SIZE))[1] % 4][..., None] * 90
    idx = ((rgb[:, :, None, :] - INKS[None, None]) ** 2).sum(-1).argmin(-1)        # nearest ink per pixel
    out = np.zeros((SIZE, SIZE, 4), np.uint8); out[..., :3] = INKS[idx]; out[..., 3] = (a[..., 3] > 110) * 255
    return Image.fromarray(out)


if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]
    n = max(len(glob.glob(os.path.join(src, m + '_*.png'))) for m in MOODS)
    sheet = Image.new('RGBA', (SIZE * n, SIZE * len(MOODS)))
    for r, m in enumerate(MOODS):
        for f in range(n):
            p = os.path.join(src, '%s_%d.png' % (m, f))
            if os.path.exists(p): sheet.paste(halftone(Image.open(p)), (f * SIZE, r * SIZE))
    sheet.save(dst); print(dst, sheet.size)
