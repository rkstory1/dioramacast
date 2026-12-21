"""sheet.py OUT.jpg IMG...   a contact sheet with file names, 3 across
sheet.py FOLDER PREFIX   every png in FOLDER, 12 to a sheet: PREFIX-01.jpg, PREFIX-02.jpg"""
import sys, os
from PIL import Image, ImageDraw, ImageFont
w, h = 640, 360


def sheet(out, files):
    S = Image.new('RGB', (w * 3, h * ((len(files) + 2) // 3)), (40, 0, 40))
    d = ImageDraw.Draw(S)
    f = ImageFont.truetype('/System/Library/Fonts/Supplemental/DIN Alternate Bold.ttf', 24)
    for i, p in enumerate(files):
        x, y = i % 3 * w, i // 3 * h
        S.paste(Image.open(p).convert('RGB').resize((w - 4, h - 4)), (x, y))
        d.text((x + 8, y + 6), os.path.basename(p)[:-4], font=f, fill=(0, 255, 0))
    S.save(out, quality=88)


if os.path.isdir(sys.argv[1]):
    files = sorted(os.path.join(sys.argv[1], f) for f in os.listdir(sys.argv[1]) if f.endswith('.png'))
    for i in range(0, len(files), 12):
        sheet(f'{sys.argv[2]}-{i // 12 + 1:02d}.jpg', files[i:i + 12]); print(f'{sys.argv[2]}-{i // 12 + 1:02d}.jpg')
else:
    sheet(sys.argv[1], sys.argv[2:])
