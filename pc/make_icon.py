"""Study cat icon: idle frame 0 of the mascot sheet (mascot/cat_sheet.png, from mascot/cat.py + sheet.py) on a light tile.
Writes owl.ico (exe + Desktop shortcut; old name kept) and assets/icon.png (app window favicon = taskbar icon).
python make_icon.py   (Pillow)"""
from PIL import Image, ImageDraw

SZ = 96
cat = Image.open('mascot/cat_sheet.png').convert('RGBA').crop((0, 0, SZ, SZ))
cat = cat.crop(cat.getbbox())                                    # trim to the cat itself
big = Image.new('RGBA', (256, 256))
ImageDraw.Draw(big).rounded_rectangle([6, 6, 249, 249], 44, fill=(236, 236, 236), outline=(20, 20, 20), width=12)
k = 200 // max(cat.size)                                         # whole-number zoom keeps the halftone dots crisp
cat = cat.resize((cat.width * k, cat.height * k), Image.NEAREST)
big.alpha_composite(cat, ((256 - cat.width) // 2, (256 - cat.height) // 2 + 4))
big.save('owl.ico', sizes=[(16, 16), (32, 32), (48, 48), (256, 256)])
big.resize((64, 64), Image.LANCZOS).save('assets/icon.png')
