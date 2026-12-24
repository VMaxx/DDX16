"""The picture files in art\\: names, layout, reading and writing."""
import os
import re
import struct
import sys
import zlib

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from import_sprites import read_png                 # noqa: E402

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
ART = os.path.join(ROOT, 'art')
MON_BOX, ITEM_BOX = (64, 64, 32, 32), (64, 32, 16, 16)


def monster_files():
    """[(name, picture)] in the order of monsters\\*.txt"""
    out = []
    d = os.path.join(ROOT, 'monsters')
    for f in sorted(os.listdir(d)):
        if f.endswith('.txt'):
            name = re.search(r'^name:\s*(.+?)\s*$', open(os.path.join(d, f)).read(), re.M).group(1)
            out.append((name, os.path.join(ART, 'monsters', f[:-4] + '.png')))
    return out


def item_files():
    src = open(os.path.join(ROOT, 'tools', 'build_data.py')).read()
    names = re.findall(r"'(\w+)'", re.search(r"^ITEMS = \[(.*?)\]", src, re.M | re.S).group(1))[1:]
    return [(n, os.path.join(ART, 'items', '%02d_%s.png' % (k, n.lower()))) for k, n in enumerate(names, 1)]


def is_boss(path):
    """a boss: 4 pictures of 96 x 96, standing and 3 of its attack"""
    if not os.path.exists(path):
        return False
    return struct.unpack('>II', open(path, 'rb').read(24)[16:]) == (384, 96)


def load(path, boxes, height):
    """-> the pictures in a file, each h x w x 4"""
    w, h, rows = read_png(path)
    assert (w, h) == (sum(boxes), height), '%s must be %d x %d pixels' % (path, sum(boxes), height)
    a, out, x = np.array(rows, np.uint8), [], 0
    for b in boxes:
        out.append(a[:, x:x + b])
        x += b
    return out


def write_png(path, im):
    raw = b''.join(b'\0' + r.tobytes() for r in im)

    def chunk(t, c):
        return struct.pack('>I', len(c)) + t + c + struct.pack('>I', zlib.crc32(t + c))
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n'
                           + chunk(b'IHDR', struct.pack('>IIBBBBB', im.shape[1], im.shape[0], 8, {3: 2, 4: 6}[im.shape[2]], 0, 0, 0))
                           + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))
