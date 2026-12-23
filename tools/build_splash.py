"""splash.jpg -> the X16's 320x240 picture in 256 of 4096 colours.

Writes gen\\splash.bin (one byte a pixel), gen\\splash.pal (VERA format) and
gen\\splash_preview.png. The "LOADING... PLEASE WAIT" line becomes "PRESS
SPACE". Does nothing if they are newer than the picture and this file.
"""
import os
import struct
import subprocess
import sys
import tempfile
import zlib

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
GEN = os.path.join(ROOT, 'gen')
SRC = os.path.join(ROOT, 'splash.jpg')
OUTS = [os.path.join(GEN, n) for n in ('splash.bin', 'splash.pal', 'splash_preview.png')]
W, H = 320, 240


def fresh():
    newest = max(os.path.getmtime(p) for p in (SRC, os.path.abspath(__file__)))
    return all(os.path.exists(p) and os.path.getmtime(p) > newest for p in OUTS)


if fresh():
    print('splash: up to date')
    sys.exit()

import numpy as np  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from build_font import read_png  # noqa: E402,F401  (checks the font tool is there)


def load(path, box):
    """decode, crop and scale with .NET (no extra Python packages)"""
    tmp = os.path.join(tempfile.gettempdir(), 'ddx16_splash_%d.bmp' % os.getpid())
    x0, y0, x1, y1 = box
    ps = ("Add-Type -AssemblyName System.Drawing; $b=[Drawing.Bitmap]::new('%s'); "
          "$c=[Drawing.Bitmap]::new(%d,%d,[Drawing.Imaging.PixelFormat]::Format24bppRgb); "
          "$g=[Drawing.Graphics]::FromImage($c); $g.InterpolationMode='HighQualityBicubic'; "
          "$g.PixelOffsetMode='HighQuality'; $sx=$b.Width/1152; $sy=$b.Height/864; "
          "$g.DrawImage($b,[Drawing.Rectangle]::new(0,0,%d,%d),[single](%d*$sx),[single](%d*$sy),"
          "[single](%d*$sx),[single](%d*$sy),[Drawing.GraphicsUnit]::Pixel); "
          "$c.Save('%s',[Drawing.Imaging.ImageFormat]::Bmp)"
          % (path, W, H, W, H, x0, y0, x1 - x0, y1 - y0, tmp))
    subprocess.run(['powershell', '-NoProfile', '-Command', ps], check=True)
    d = open(tmp, 'rb').read()
    os.remove(tmp)
    off = struct.unpack_from('<I', d, 10)[0]
    a = np.frombuffer(d, np.uint8, W * 3 * H, off).reshape(H, W, 3)
    return a[::-1, :, ::-1].astype(np.float64)


BOX = (40, 40, 1112, 826)               # inside the picture's frame
img = load(SRC, BOX)
ty0, ty1 = [round((y - BOX[1]) * H / (BOX[3] - BOX[1])) for y in (269, 305)]
img[ty0:ty1, 60:260] = 0

# 256 colours: k-means on the picture's colours, on VERA's 4-bit steps
px = img.reshape(-1, 3)
rng = np.random.default_rng(1)
wt = np.array([0.8, 1.2, 0.6])
cent = np.unique(np.round(px / 17), axis=0)
cent = cent[rng.permutation(len(cent))][:243] * 17
sample = px[rng.permutation(len(px))[:20000]]
for _ in range(12):
    near = ((sample[:, None] * wt - cent[None] * wt) ** 2).sum(-1).argmin(1)
    n = np.bincount(near, minlength=len(cent))
    s = np.stack([np.bincount(near, sample[:, k], len(cent)) for k in range(3)], 1)
    cent = np.where(n[:, None] > 0, s / np.maximum(n, 1)[:, None], cent)
text = np.array([(min(255, 200 - 17 * k), 255 - 12 * k, 255 - 4 * k) for k in range(8)], float)
pal = np.round(np.concatenate([[[0, 0, 0]], cent, text]) / 17).astype(int)
pal = np.array(list(dict.fromkeys(map(tuple, pal))))
assert len(pal) <= 256
rgb = pal * 17.0

# Floyd-Steinberg, a little weaker than full so that flat stone stays clean
work, idx = img.copy(), np.zeros((H, W), np.uint8)
prgb = rgb * wt
for y in range(H):
    row = work[y]
    for x in range(W):
        k = ((prgb - row[x] * wt) ** 2).sum(1).argmin()
        idx[y, x] = k
        e = (row[x] - rgb[k]) * 0.7 / 16
        if x + 1 < W:
            row[x + 1] += e * 7
        if y + 1 < H:
            if x:
                work[y + 1, x - 1] += e * 3
            work[y + 1, x] += e * 5
            if x + 1 < W:
                work[y + 1, x + 1] += e

# PRESS SPACE in the game's font, shaded like the line it replaces
import re  # noqa: E402
font = [int(v, 16) for v in re.findall(r'\$([0-9a-f]{2})', open(os.path.join(GEN, 'font.asm')).read())]
msg = 'PRESS SPACE'
x0 = (W - 9 * len(msg)) // 2
for n, ch in enumerate(msg):
    code = ord(ch) - 64 if ch >= '@' else ord(ch)
    for ln in range(8):
        k = int(((rgb - text[ln]) ** 2).sum(1).argmin())
        for b in range(8):
            if font[code * 8 + ln] & 0x80 >> b:
                idx[(ty0 + ty1 - 8) // 2 + ln, x0 + n * 9 + b] = k

open(OUTS[0], 'wb').write(idx.tobytes())
full = np.zeros((256, 3), int)
full[:len(pal)] = pal
open(OUTS[1], 'wb').write(b''.join(bytes([g << 4 | b, r]) for r, g, b in full.tolist()))
big = (full * 17)[idx].astype(np.uint8).repeat(2, 0).repeat(2, 1)
raw = b''.join(b'\0' + r.tobytes() for r in big)


def chunk(t, c):
    return struct.pack('>I', len(c)) + t + c + struct.pack('>I', zlib.crc32(t + c))


open(OUTS[2], 'wb').write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', W * 2, H * 2, 8, 2, 0, 0, 0))
                          + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b''))
print('splash: %d colours' % len(pal))
