"""把 previs/ 里的预演帧铺到纸色底上，拼成一张总览（每个镜头一行：首、中、尾）。

  python3 tools/contact_sheet.py [镜头编号 ...]
输出 previs/总览.jpg。需要 Pillow。
"""
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

PKG = Path(__file__).resolve().parent.parent
spec = json.loads((PKG / "shots.json").read_text(encoding="utf-8"))
want = sys.argv[1:]
PAPER = (239, 235, 225)
TW, TH = 480, 270
rows = []
for s in spec["shots"]:
    if want and s["id"] not in want:
        continue
    for d in sorted((PKG / "previs").glob(s["id"] + "*")):
        if d.is_dir():
            rows.append((d.name, sorted(d.glob("*.png"))))
font = None
for f in ["/System/Library/Fonts/PingFang.ttc", "/System/Library/Fonts/STHeiti Medium.ttc"]:
    try:
        font = ImageFont.truetype(f, 22)
        break
    except OSError:
        pass
LW = 150
sheet = Image.new("RGB", (LW + 3 * (TW + 10), max(1, len(rows)) * (TH + 10) + 10), PAPER)
dr = ImageDraw.Draw(sheet)
for r, (name, files) in enumerate(rows):
    y = 10 + r * (TH + 10)
    dr.text((10, y + 8), name, fill=(21, 21, 21), font=font)
    for c, f in enumerate(files[:3]):
        im = Image.open(f).convert("RGBA").resize((TW, TH))
        bg = Image.new("RGBA", im.size, PAPER + (255,))
        bg.alpha_composite(im)
        sheet.paste(bg.convert("RGB"), (LW + c * (TW + 10), y))
        dr.text((LW + c * (TW + 10) + 6, y + TH - 26), f.stem, fill=(21, 21, 21), font=font)
out = PKG / "previs" / "总览.jpg"
sheet.save(out, quality=85)
print(out, len(rows), "行")
