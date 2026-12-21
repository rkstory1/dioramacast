"""sheet.py OUT.jpg IMG...   a contact sheet with file names, 3 across"""
import sys, os
from PIL import Image, ImageDraw, ImageFont
out, files = sys.argv[1], sys.argv[2:]
w, h = 640, 360
S = Image.new('RGB', (w * 3, h * ((len(files) + 2) // 3)), (40, 0, 40))
d = ImageDraw.Draw(S)
f = ImageFont.truetype('/System/Library/Fonts/Supplemental/DIN Alternate Bold.ttf', 24)
for i, p in enumerate(files):
    x, y = i % 3 * w, i // 3 * h
    S.paste(Image.open(p).convert('RGB').resize((w - 4, h - 4)), (x, y))
    d.text((x + 8, y + 6), os.path.basename(p)[:-4], font=f, fill=(0, 255, 0))
S.save(out, quality=88)
