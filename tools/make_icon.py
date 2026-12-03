"""生成应用图标：assets/icon.ico（多尺寸）+ assets/logo.png（界面用）

源图是 1920x1920 的白底圆角方形设计稿，右下角有生成器水印。
处理流程：
  1. 按非白像素包围盒裁出方形主体（水印在方框外，裁完自然消失）
  2. 从四角做泛洪填充，把方框外的白底抠成透明，得到真正的圆角图标
  3. 边缘做 0.8px 羽化，缩到小尺寸时不会出现白色锯齿
  4. 输出 256/128/64/48/32/24/16 七档 ICO + 256 的 PNG 供界面复用
"""
import io
import os
import sys

from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
SRC = os.path.join(ASSETS, "icon_src.jpg")

SIZES = [256, 128, 64, 48, 32, 24, 16]
WHITE_MIN = 236          # 三个通道都高于这个值就算"白底"
FEATHER = 0.8            # 边缘羽化半径（在 1024 工作尺寸上）


def load_square():
    """裁掉白边，返回正方形 RGB 图（1024）

    不能用简单的非白包围盒：右下角的水印也是深色像素，会被一起框进来。
    改用行列直方图——图标本体每行有一千多个非白像素，水印那几行只有几百，
    取最大值的 50% 作阈值就能把水印甩掉。
    """
    import numpy as np

    im = Image.open(SRC).convert("RGB")
    a = np.asarray(im).astype(np.int16)
    mask = a.min(axis=2) < WHITE_MIN

    rows = mask.sum(axis=1)
    cols = mask.sum(axis=0)
    r_thr = max(rows.max() * 0.5, 1)
    c_thr = max(cols.max() * 0.5, 1)
    ry = np.where(rows > r_thr)[0]
    cx = np.where(cols > c_thr)[0]
    if not len(ry) or not len(cx):
        raise SystemExit("源图全是白的，检查 icon_src.jpg")

    x0, x1 = int(cx.min()), int(cx.max())
    y0, y1 = int(ry.min()), int(ry.max())

    # 直接按精确包围盒裁，再整体拉伸成正方形。
    # 设计稿宽高只差 10px（0.6%），拉伸后看不出来，
    # 但能保证圆角方形的四条边都正好贴到画布边缘，不会左右留白、上下被切。
    im = im.crop((x0, y0, x1 + 1, y1 + 1))
    print(f"  主体 x {x0}-{x1}  y {y0}-{y1}  →  {im.size}")
    return im.resize((1024, 1024), Image.LANCZOS)


def knock_out_white(im):
    """把方框外的白底变透明，保留圆角"""
    rgb = im.convert("RGB")
    # 白底掩膜：白 = 255
    mask = Image.new("L", rgb.size, 0)
    src = rgb.load()
    mpx = mask.load()
    for y in range(rgb.size[1]):
        for x in range(rgb.size[0]):
            r, g, b = src[x, y]
            if r >= WHITE_MIN and g >= WHITE_MIN and b >= WHITE_MIN:
                mpx[x, y] = 255

    # 从四角泛洪，只把"和边界连通的白"标记出来，
    # 图标内部的亮青色不会被误伤
    for corner in ((0, 0), (rgb.size[0] - 1, 0),
                   (0, rgb.size[1] - 1), (rgb.size[0] - 1, rgb.size[1] - 1)):
        if mask.getpixel(corner) == 255:
            ImageDraw.floodfill(mask, corner, 128, thresh=0)

    alpha = mask.point(lambda v: 0 if v == 128 else 255)
    alpha = alpha.filter(ImageFilter.GaussianBlur(FEATHER))

    out = rgb.convert("RGBA")
    out.putalpha(alpha)
    return out


def _write_ico(base, path, sizes):
    """手写多尺寸 ICO（每档 PNG 压缩）

    不用 PIL 的 ico 保存是因为它只能一次性从母版缩，
    而 16/24 这种极小尺寸需要单独锐化一下，否则细节糊成一团。
    """
    import struct

    frames = []
    for s in sizes:
        im = base.resize((s, s), Image.LANCZOS)
        if s <= 32:
            # 小尺寸先锐化再压，箭头轮廓才立得住
            im = im.filter(ImageFilter.UnsharpMask(radius=1.0, percent=110,
                                                   threshold=0))
        buf = io.BytesIO()
        im.save(buf, format="PNG", optimize=True)
        frames.append((s, buf.getvalue()))

    header = struct.pack("<HHH", 0, 1, len(frames))
    offset = 6 + 16 * len(frames)
    entries, blobs = b"", b""
    for s, data in frames:
        dim = 0 if s >= 256 else s
        entries += struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32,
                               len(data), offset)
        offset += len(data)
        blobs += data

    with open(path, "wb") as f:
        f.write(header + entries + blobs)


def make():
    if not os.path.isfile(SRC):
        raise SystemExit(f"缺少源图：{SRC}")

    os.makedirs(ASSETS, exist_ok=True)
    print("处理源图…")
    base = knock_out_white(load_square())

    png = os.path.join(ASSETS, "logo.png")
    base.resize((256, 256), Image.LANCZOS).save(png, optimize=True)
    print(f"  界面用 PNG: {png}")

    # 1024 母版也留一份，以后要做高清宣传图不用重新处理
    base.save(os.path.join(ASSETS, "icon_1024.png"), optimize=True)

    ico = os.path.join(ASSETS, "icon.ico")
    _write_ico(base, ico, SIZES)
    print(f"  图标 ICO: {ico}  ({os.path.getsize(ico) / 1024:.1f} KB, "
          f"{'/'.join(str(s) for s in SIZES)})")
    return ico

if __name__ == "__main__":
    make()
    sys.exit(0)
