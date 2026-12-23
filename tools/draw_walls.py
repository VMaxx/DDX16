"""Draws the wall art (walls.py has the names and colours) as PNG files.

  draw_walls.py                 draws those that are missing
  draw_walls.py DOOR GATE ...   draws these again, over what is there
  draw_walls.py --all           draws everything again

art\\walls\\name.png, 64x64. The build takes these files as they are.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from walls import FLAT, NAMES, Tex, path, save           # noqa: E402

rng = np.random.default_rng(4)


def noise(n, s=64):
    a = rng.random((n, n))
    x = np.arange(s) * n / s
    i = x.astype(int)
    f, j = x - i, (i + 1) % n
    a = a[i] * (1 - f)[:, None] + a[j] * f[:, None]
    return a[:, i] * (1 - f) + a[:, j] * f


def stones(ramp, rows, base, var, joints):
    t = Tex()
    h, g = 64 // rows, noise(16) * .5 + noise(32) * .5
    for k in range(rows):
        xs = joints[k % len(joints)]
        for q, x0 in enumerate(xs):
            w, c = (xs[(q + 1) % len(xs)] - x0) % 64 or 64, base * (1 - var + 2 * var * rng.random())
            for y in range(h):
                for x in range(w):
                    e = (.2 if y == h - 1 or x == w - 1 else 1.3 if y == 0 or x == 0 else
                         .75 if y == h - 2 or x == w - 2 else 1.0)
                    X, Y = (x0 + x) % 64, k * h + y
                    t.r[Y, X], t.v[Y, X] = ramp, c * e * (.76 + .48 * g[Y, X])
    return t


YY, XX = np.mgrid[0:64, 0:64]
WALL = stones('wall', 4, .62, .16, [[10, 32, 54], [0, 22, 43]])
FLOOR = stones('floor', 4, .60, .14, [[10, 32, 54], [0, 22, 43]])
CEIL = stones('floor', 2, .36, .08, [[10, 32, 54], [0, 22, 43]])


def frame(t):
    """stone jambs and lintel round an opening"""
    for x0, x1 in ((0, 5), (58, 63)):
        t.r[:, x0:x1 + 1], t.v[:, x0:x1 + 1] = 'wall', WALL.v[:, x0:x1 + 1] * .8
    t.r[:5], t.v[:5] = 'wall', WALL.v[:5] * .8
    t.box(6, 5, 6, 63, 'black', 0).box(57, 5, 57, 63, 'black', 0).box(6, 5, 57, 5, 'black', 0)
    return t


def door(lock=None):
    t, g = Tex(), noise(32)
    for x in range(64):
        e = .3 if x % 10 == 6 else 1.2 if x % 10 == 7 else .95
        t.r[:, x], t.v[:, x] = 'wood', .62 * e * (.7 + .6 * noise_col(g, x))
    for y in (12, 48):
        t.box(7, y, 56, y + 6, 'steel', .5, .34)
        for x in range(10, 56, 9):
            t.box(x, y + 3, x + 1, y + 3, 'steel', .9)
    if lock:
        t.box(38, 25, 52, 41, *lock, 0).box(38, 25, 52, 25, 'white', 0).box(38, 41, 52, 41, 'black', 0)
        t.where((XX - 45) ** 2 + (YY - 31) ** 2 <= 6, 'black', 0).box(44, 32, 46, 37, 'black', 0)
    else:
        t.where(abs((XX - 47) ** 2 + (YY - 33) ** 2 - 18) <= 7, 'gold', .8)
    return frame(t)


def noise_col(g, x):
    return np.convolve(g[:, x], np.ones(9) / 9, 'same')


def gate():
    t = Tex()
    for y in (12, 32, 52):
        t.box(7, y, 56, y + 2, 'steel', .5, .3)
    for x in range(10, 56, 9):
        t.box(x, 5, x + 3, 63, 'steel', .5)
        t.box(x, 5, x, 63, 'steel', .9).box(x + 3, 5, x + 3, 63, 'steel', .1)
    return frame(t)


ARCH = (abs(XX - 31.5) < 23) & ((YY > 26) | ((XX - 31.5) ** 2 + ((YY - 27) * 1.05) ** 2 < 23 ** 2))
RIM = (abs(XX - 31.5) < 27) & ((YY > 26) | ((XX - 31.5) ** 2 + ((YY - 27) * 1.05) ** 2 < 27 ** 2)) & ~ARCH


def arch(inside=ARCH):
    t = Tex(WALL)
    ang = (np.arctan2(27 - YY, XX - 31.5) * 4).astype(int)
    t.where(RIM, 'wall', np.where((YY > 26) & (YY % 9 == 0) | (YY <= 26) & (ang != np.roll(ang, 1, 1)), .15, .86))
    return t.where(ARCH, 'black', 0)


def stairs(up):
    t = arch()
    for k in range(6):
        if up:                                  # each step higher, narrower and lighter
            y, w = 57 - k * 7, 22 - k * 1.6
            t.where((abs(XX - 31.5) < w) & (YY >= y) & (YY < y + 7), 'wall', .30 + .04 * k)
            t.where((abs(XX - 31.5) < w) & (YY >= y) & (YY < y + 2), 'wall', .70 + .05 * k)
        else:                                   # the steps sink away into the dark
            y, w = 40 + k * k * .55 + k * 1.9, 13 + k * 2.0
            t.where((abs(XX - 31.5) < w) & (YY >= y), 'floor', .16 + .06 * k)
            t.where((abs(XX - 31.5) < w) & (YY >= y) & (YY < y + 1 + k * .5), 'floor', .40 + .11 * k)
    t.where(~ARCH & ~RIM, 'wall', WALL.v)
    return t


def switch(up):
    """a lever on a steel plate, its gold knob at the top or at the bottom"""
    t = Tex(WALL)
    t.box(19, 10, 44, 53, 'black', 0).box(20, 11, 43, 52, 'steel', .5, .34).box(29, 15, 34, 48, 'black', 0)
    for x in (22, 40):
        for y in (13, 49):
            t.box(x, y, x + 1, y + 1, 'steel', .95)
    knob = 17 if up else 46
    a, b = sorted((knob, 31))
    t.box(29, a, 34, b, 'black', 0).box(30, a, 33, b, 'steel', .5).box(30, a, 31, b, 'steel', .95)
    t.box(26, 28, 37, 35, 'black', 0).box(27, 29, 36, 34, 'steel', .5, .34)         # the pivot
    r = np.hypot(XX - 31.5, YY - knob)
    t.where(r < 7.6, 'black', 0).where(r < 6.6, 'gold', .2).where(np.hypot(XX - 30.7, YY - knob + .8) < 5.4, 'gold', .8)
    return t.box(28, knob - 4, 29, knob - 3, 'white', 0)


def fountain():
    t = arch()
    t.box(27, 20, 36, 26, 'wall', .8, .25).box(30, 26, 33, 46, 'cyan', 0).box(32, 26, 32, 46, 'white', 0)
    t.box(14, 45, 49, 60, 'wall', .72, .28).box(17, 46, 46, 50, 'blue', 0)
    t.box(24, 47, 40, 47, 'cyan', 0).box(20, 49, 28, 49, 'cyan', 0).box(18, 61, 45, 63, 'wall', .4)
    return t


def shrine():
    t = arch()
    r2 = (XX - 31.5) ** 2 + (YY - 25) ** 2
    t.where(ARCH & (r2 < 330), 'red', 0).where(ARCH & (r2 > 200) & (r2 < 330) & ((XX + YY) % 2 == 0), 'black', 0)
    t.where(abs(np.hypot((XX - 31.5) * 1.2, YY - 18) - 5) < 1.7, 'gold', .8)
    t.box(30, 23, 33, 42, 'gold', .8).box(23, 27, 40, 30, 'gold', .8).box(33, 23, 33, 42, 'gold', .2)
    t.box(12, 43, 51, 47, 'wall', .85, .15).box(15, 48, 48, 63, 'wall', .55, .2)
    for x in (18, 44):
        t.box(x, 37, x + 1, 42, 'white', 0).box(x, 33, x + 1, 36, 'gold', .9)
    return t


def writing():
    t = Tex(WALL).box(11, 15, 52, 45, 'wall', .80, .2)
    for k, y in enumerate(range(20, 42, 6)):
        x = 15
        while x < 48:
            w = int(rng.integers(2, 7))
            t.box(x, y, min(49, x + w - 1), y + 2, 'wall', .12)
            x += w + 2
    return t


def plate():
    """a raised slab"""
    t, m = Tex(FLOOR), np.maximum(abs(XX - 31.5), abs(YY - 31.5))
    t.where(m < 21, 'floor', .12).where(m < 19, 'floor', .84)
    t.where((m < 19) & (m > 17), 'floor', np.where((YY < 32) | (XX < 32), .98, .55))
    return t, m >= 21


def teleporter():
    """glowing rings"""
    t, r = Tex(FLOOR), np.hypot(XX - 31.5, YY - 31.5) / 64
    t.where(r <= .44, 'white', 0).where((r <= .40) & ((r * 14).astype(int) % 2 == 0), 'cyan', 0)
    t.where((r <= .40) & ((r * 14).astype(int) % 2 == 1), 'blue', 0)
    return t, r > .44


def open_door():
    """an archway; what is not painted is its opening"""
    def arch(w, top):
        return (abs(XX - 31.5) < w) & (YY > top + w - np.sqrt(np.maximum(w * w - (XX - 31.5) ** 2, 0)))
    t = Tex(WALL)
    t.where(arch(22, 7), 'wall', .72).where(arch(18.5, 11), 'wall', .25)
    return t, arch(17.5, 12)


def main():
    again = [a.lower() for a in sys.argv[1:]]
    # (all in this order every time: they share the random numbers)
    walls = [WALL, door(), door(('steel', .5)), door(('gold', .8)), door(('red', 0)), gate(), stairs(0), stairs(1),
             switch(0), fountain(), shrine(), writing(), switch(1), open_door()]
    pics = {n: (t, (t.r == 'wall') & (t.v == WALL.v) if t is not WALL else None) if type(t) is Tex else t for n, t in zip(NAMES, walls)}
    pics.update(zip(FLAT, ((FLOOR, None), (CEIL, None), plate(), teleporter())))
    todo = [n for n in pics if n in again or '--all' in again or not os.path.exists(path(n))]
    for n in todo:
        if n in FLAT[:2]:                       # only shades: plain grey
            g = Tex(pics[n][0])
            g.r[:] = 'wall'
            save(n, g)
        else:
            save(n, *pics[n])
    print('%d wall pictures drawn' % len(todo))


if __name__ == '__main__':
    main()
