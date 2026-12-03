"""确认 exe 里嵌的就是新图标：在 PE 字节流里搜 ICO 的 PNG 帧

比 LoadImageW 可靠——SAC 环境下 GDI 加载会被拦，但字节比对不会。
"""
import os
import struct

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICO = os.path.join(ROOT, "assets", "icon.ico")
EXE = os.path.join(ROOT, "dist", "PCBoost.exe")


def ico_frames(path):
    """返回 [(尺寸, PNG 字节)]"""
    raw = open(path, "rb").read()
    _, typ, n = struct.unpack("<HHH", raw[:6])
    out = []
    for i in range(n):
        e = raw[6 + 16 * i: 22 + 16 * i]
        w, h, _, _, _, _, size, off = struct.unpack("<BBBBHHII", e)
        w = w or 256
        out.append((w, raw[off:off + size]))
    return out


frames = ico_frames(ICO)
exe = open(EXE, "rb").read()
print(f"exe {len(exe) / 1048576:.1f} MB，ICO 含 {len(frames)} 帧\n")

hit = 0
for size, data in frames:
    # 用前 512 字节做特征，足够唯一且避免整段比对慢
    sig = data[:512]
    found = exe.find(sig)
    ok = found >= 0
    hit += ok
    print(f"  {'[OK]' if ok else '[!!]'} {size:>3}px  PNG {len(data):>6} B"
          f"{'  @ 0x%X' % found if ok else '  未找到'}")

print(f"\n{hit}/{len(frames)} 帧命中 → "
      + ("新图标已嵌入 exe" if hit == len(frames) else "有帧缺失，检查 --icon 参数"))
