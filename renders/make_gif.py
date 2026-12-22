"""renders/explode/f*.png -> renders/pivm_explode.gif (infinite loop). python make_gif.py"""
import glob, os
from PIL import Image

here = os.path.dirname(os.path.abspath(__file__))
frames = [Image.open(f).convert('RGB') for f in sorted(glob.glob(os.path.join(here, 'explode', 'f*.png')))]
assert frames, 'no frames'
pal = frames[len(frames) // 2].quantize(128)                 # one shared palette = no flicker
q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
q[0].save(os.path.join(here, 'pivm_explode.gif'), save_all=True, append_images=q[1:], duration=55, loop=0, optimize=True)
print(len(q), 'frames')
