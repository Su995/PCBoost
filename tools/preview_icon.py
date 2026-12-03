"""图标预览：把 ICO 里的各尺寸并排画出来，检查小尺寸可读性"""
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICO = os.path.join(ROOT, "assets", "icon.ico")
OUT = os.path.join(ROOT, "tools", "shots", "icon_preview.png")

ico = Image.open(ICO)
sizes = sorted({s[0] for s in ico.info.get("sizes", [(256, 256)])})
print("ICO 内含尺寸:", sizes)

PAD = 16
CELL = 288
cols = 2
rows = (len(sizes) + cols - 1) // cols
W = CELL * cols
H = CELL * rows * 2 + 40          # 上半深色、下半浅色各画一遍

sheet = Image.new("RGB", (W, H), (24, 24, 28))
# 下半部分浅色背景
light = Image.new("RGB", (W, CELL * rows + 40), (246, 246, 248))
sheet.paste(light, (0, CELL * rows + 20))

from PIL import ImageDraw, ImageFont
d = ImageDraw.Draw(sheet)
try:
    font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 14)
except Exception:
    font = ImageFont.load_default()

for band, y0 in ((0, 0), (1, CELL * rows + 20)):
    fg = (200, 200, 210) if band == 0 else (60, 60, 70)
    for i, s in enumerate(sizes):
        cx = (i % cols) * CELL
        cy = y0 + (i // cols) * CELL
        im = ico.ico.getimage((s, s)) if hasattr(ico, "ico") else ico
        im = im.convert("RGBA").resize((s, s), Image.LANCZOS)
        # 居中放，最大不超过 CELL-2*PAD
        box = CELL - PAD * 2
        scale = min(1.0, box / s)
        w = max(1, int(s * scale))
        im2 = im.resize((w, w), Image.LANCZOS) if w != s else im
        px = cx + (CELL - w) // 2
        py = cy + (CELL - w) // 2 - 10
        sheet.paste(im2, (px, py), im2)
        d.text((cx + 8, cy + 4), f"{s}px", font=font, fill=fg)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
sheet.save(OUT)
print("saved", OUT)
