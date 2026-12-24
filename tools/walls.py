"""The wall art in art\\walls: names, colours, reading and writing.

Each file is 64x64 and can be painted over in any program. How a colour is read:
  greys                    stone, tinted with the level's wall colour
  greens                   stone in the level's floor colour (KEY_FLOOR)
  FIXED, below             these stay as they are; other colours become the nearest
  pure black               always black
  transparent              what is behind: wall.png, or floor.png for FLAT; in
                           open_door.png the opening, to see through
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from artfile import ART, read_png, write_png                                      # noqa: E402

DIR = os.path.join(ART, 'walls')
# the textures in the order of KIND in build_cast.py; 12 is $8c in src\\cast.asm
NAMES = ['wall', 'door', 'door_iron', 'door_gold', 'door_dragon', 'gate', 'stairs_down', 'stairs_up',
         'switch_down', 'fountain', 'shrine', 'writing', 'switch_up', 'open_door',
         'fountain2', 'shrine2']         # ...2: the game changes to and fro between the two
FLAT = ['floor', 'ceiling', 'plate', 'teleporter', 'teleporter2']      # seen from above, the far side at the top
# name: (first colour, count, darkest and lightest); wall and floor are tinted
RAMPS = {'wall': (0, 10), 'floor': (10, 8), 'wood': (18, 5), 'steel': (23, 3), 'gold': (26, 2),
         'red': (28, 1), 'blue': (29, 1), 'cyan': (30, 1), 'white': (31, 1)}
FIXED = {18: (34, 20, 10), 19: (66, 40, 18), 20: (98, 62, 30), 21: (130, 84, 40), 22: (168, 116, 60),
         23: (44, 46, 54), 24: (92, 94, 104), 25: (164, 166, 178), 26: (134, 92, 26), 27: (236, 186, 74),
         28: (190, 44, 34), 29: (34, 70, 168), 30: (96, 196, 236), 31: (246, 242, 226)}
BLACK = 255
KEY_FLOOR = np.array((.72, 1, .66))


class Tex:
    """64x64: ramp name and brightness 0-1 of each pixel"""

    def __init__(self, other=None):
        self.r = other.r.copy() if other else np.full((64, 64), 'black', object)
        self.v = other.v.copy() if other else np.zeros((64, 64))

    def box(self, x0, y0, x1, y1, ramp, v, bevel=0.0):
        """filled box, x1 and y1 included; bevel: light top left, dark bottom right"""
        self.r[y0:y1 + 1, x0:x1 + 1] = ramp
        self.v[y0:y1 + 1, x0:x1 + 1] = v
        if bevel:
            self.v[y1, x0:x1 + 1] = self.v[y0:y1 + 1, x1] = v - bevel
            self.v[y0, x0:x1 + 1] = self.v[y0:y1 + 1, x0] = v + bevel
        return self

    def where(self, mask, ramp, v):
        self.r[mask] = ramp
        self.v[mask] = v[mask] if isinstance(v, np.ndarray) else v
        return self

    def colours(self, size):
        r, v = self.r, self.v
        if size == 32:                          # the commonest ramp of 4 pixels, and its mean
            r2, v2 = np.empty((32, 32), object), np.zeros((32, 32))
            for y in range(32):
                for x in range(32):
                    rr, vv = r[y * 2:y * 2 + 2, x * 2:x * 2 + 2].ravel(), v[y * 2:y * 2 + 2, x * 2:x * 2 + 2].ravel()
                    best = max(rr, key=lambda n: (list(rr).count(n), n != 'black'))
                    r2[y, x], v2[y, x] = best, vv[rr == best].mean()
            r, v = r2, v2
        out = np.zeros(r.shape, np.uint8)
        for y, x in np.ndindex(r.shape):
            if r[y, x] == 'black':
                out[y, x] = BLACK
            else:
                base, n = RAMPS[r[y, x]]
                out[y, x] = base + min(n - 1, max(0, int(v[y, x] * n)))
        return out


def lab(rgb):
    """OKLab, for distances between colours as the eye sees them"""
    c = np.asarray(rgb, float) / 255
    c = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
    m = np.cbrt(c @ np.array([[.4122, .2119, .0883], [.5363, .6807, .2817], [.0514, .1074, .6300]]))
    return m @ np.array([[.2105, 1.9780, .0259], [.7936, -2.4286, .7828], [-.0041, .4506, -.8087]])


def path(name):
    return os.path.join(DIR, name + '.png')


def save(name, t, clear=None):
    """clear: where it shows what is behind it"""
    im = np.zeros((64, 64, 4), np.uint8)
    im[..., 3] = 255
    for ramp, (base, n) in RAMPS.items():
        on = t.r == ramp
        g = np.clip(np.round(t.v * 255), 5, 250)            # rounded to the same of the ramp's n shades
        g += np.clip((t.v * n).astype(int), 0, n - 1) - (g / 255 * n).astype(int)
        if ramp == 'wall':
            im[on, :3] = g[on][:, None]
        elif ramp == 'floor':
            im[on, :3] = np.round(g[on][:, None] * KEY_FLOOR)
        else:
            k = np.clip((t.v * n).astype(int), 0, n - 1)
            im[on, :3] = np.array([FIXED[base + q] for q in range(n)])[k[on]]
    if clear is not None:
        im[clear] = 0
    os.makedirs(DIR, exist_ok=True)
    write_png(path(name), im)


def load(name, behind=None):
    """-> Tex, and where it is painted"""
    if name[-1] == '2' and not os.path.exists(path(name)):
        name = name[:-1]                        # no second picture: it stands still
    assert os.path.exists(path(name)), '%s is missing: run tools\\draw_walls.py' % path(name)
    w, h, rows = read_png(path(name))
    assert (w, h) == (64, 64), '%s is %d x %d pixels, not 64 x 64' % (path(name), w, h)
    a = np.array(rows, np.uint8)
    rgb, on = a[..., :3].astype(float), a[..., 3] >= 128
    t = Tex(behind)
    if name in FLAT[:2]:                        # only shades here
        return t.where(on, 'floor', rgb @ (.30, .59, .11) / 255), on
    c, keys = lab(rgb), list(FIXED)
    green = np.arange(5, 251)
    d = np.stack([np.hypot(c[..., 1], c[..., 2]),
                  np.sqrt(((c[:, :, None] - lab(green[:, None] * KEY_FLOOR)) ** 2).sum(3)).min(2)]
                 + [np.sqrt(((c - lab(FIXED[k])) ** 2).sum(2)) for k in keys], 2)
    best = d.argmin(2)
    t.where(on & (best == 0), 'wall', rgb.mean(2) / 255)
    t.where(on & (best == 1), 'floor', rgb[..., 1] / 255)
    for q, k in enumerate(keys):
        ramp, (base, n) = next((r, b) for r, b in RAMPS.items() if b[0] <= k < b[0] + b[1])
        t.where(on & (best == q + 2), ramp, (k - base + .5) / n)
    return t.where(on & (rgb.max(2) < 4), 'black', 0), on


def load_all():
    """-> [(name, Tex)] of NAMES, {name: (Tex, painted)} of FLAT"""
    wall = load('wall')[0]
    floor = load('floor')[0]
    arch, on = load('open_door')
    for y, x in np.argwhere(~on):               # (for half the size: like a painted neighbour)
        y0, x0 = y & ~1, x & ~1
        for q, p in np.argwhere(on[y0:y0 + 2, x0:x0 + 2])[:1]:
            arch.r[y, x], arch.v[y, x] = arch.r[y0 + q, x0 + p], arch.v[y0 + q, x0 + p]
    arch.on = on
    known = {'wall': wall, 'open_door': arch}
    return ([(n, known[n] if n in known else load(n, wall)[0]) for n in NAMES],
            {n: (floor, None) if n == 'floor' else load(n, floor) for n in FLAT})


def palette_file():
    """art\\walls\\paint.net palette: the middle of each stone shade, and FIXED"""
    out = ['; paint.net Palette File', '; DarkDelve X16 wall art (made by tools\\walls.py)']

    def add(title, colours):
        out.append('; ' + title)
        out.extend('FF%02X%02X%02X' % tuple(int(round(v)) for v in c) for c in colours)
    add('wall stone, dark to light', [[(k + .5) / 10 * 255] * 3 for k in range(10)])
    add('floor stone, dark to light', [(k + .5) / 8 * 255 * KEY_FLOOR for k in range(8)])
    for ramp, (base, n) in RAMPS.items():
        if base >= 18:
            add(ramp, [FIXED[base + q] for q in range(n)])
    add('black', [(0, 0, 0)])
    p = os.path.join(DIR, 'DarkDelve X16 walls.txt')
    open(p, 'w', newline='\r\n').write('\n'.join(out) + '\n')
    return p


if __name__ == '__main__':
    print('wrote', os.path.normpath(palette_file()))
