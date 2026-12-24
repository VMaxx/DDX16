"""The monsters and items as sculptures (sculpt.py), for draw_art.py.

Each monster is a function f(attack) -> Figure, about 48 units wide and as tall
as it should be (the ceiling is at 64); each item is a function -> Figure, up to
48 wide and 32 tall, lying on the floor at y = 0.
"""
import numpy as np
from sculpt import Figure, Mat, noise3

LR = (-1, 1)
BLACK = Mat((14, 12, 16), rough=0)
WHITE = Mat((250, 246, 230), rough=0, glow=.55)
TOOTH = Mat((244, 236, 206), rough=0, glow=.35)
BONE = Mat((216, 204, 168), spec=.1, rough=.14)
STEEL = Mat((168, 176, 192), spec=.6, gloss=12, rough=.06)
IRON = Mat((104, 108, 120), spec=.45, gloss=12, rough=.10)
GOLD = Mat((236, 178, 58), spec=.6, gloss=12, rough=.05)
WOOD = Mat((142, 92, 46), rough=.22, grain=2)
DARKWOOD = Mat((96, 60, 32), rough=.22, grain=2)
LEATHER = Mat((134, 84, 44), spec=.12, rough=.12)


def glow(*rgb):
    return Mat(rgb, rough=0, glow=1.0, line=False)


def eyes(f, x, y, z, r, rgb, pupil=None):
    for s in LR:
        f.ball((s * x, y, z), r, glow(*rgb))
        if pupil:
            f.ball((s * x, y, z + r), pupil, glow(10, 8, 12))


def claws(f, x, y, z, s, n=3, size=1.0, mat=TOOTH, down=True):
    for k in range(n):
        o = (k - (n - 1) / 2) * 2.2 * size
        f.limb([(x + o, y, z), (x + o * 1.25, y - (3.2 if down else -3.2) * size, z + 2)], [1.0 * size, .3], mat)


# ==================================================================== monsters
def rat(a):
    f = Figure()
    fur = Mat((138, 96, 62), rough=.34, grain=1.6)
    belly = Mat((186, 150, 112), rough=.28, grain=1.6)
    pink = Mat((222, 142, 132), rough=.08)
    up = 9 if a else 0
    f.limb([(12, 5, -12), (21, 4, -8), (24, 11, -8), (20, 18, -10), (23, 25 + up, -12)], [2.4, 2, 1.7, 1.3, .7], pink)
    f.part()
    f.ball((0, 14 + up * .5, -8), (16, 14 + up * .5, 12), fur)
    for s in LR:
        f.ball((s * 12, 8, -2), (7.5, 8, 8), fur)
        f.ball((s * 12, 2, 6), (4.5, 2.2, 5), pink)
        claws(f, s * 12, 2.4, 10, s, 3, .8)
    f.ball((0, 12 + up, 0), (9, 10 + up * .4, 8), belly)
    f.part()
    y = 21 + up * 1.4
    for s in LR:
        f.ball((s * 10, y + 9, 2), (6, 6.4, 2.4), fur, rot=-s * 20)
        f.ball((s * 10, y + 8.6, 3.2), (4.1, 4.5, 2), pink, rot=-s * 20)
    f.part()
    f.ball((0, y, 6), (10, 9, 10), fur)
    f.part()
    f.ball((0, y - 4, 14), (6, 5, 8), belly)
    f.ball((0, y - 1.5, 21), (2.2, 1.7, 2), Mat((206, 92, 96), spec=.5, rough=0))
    eyes(f, 5, y + 2, 13.5, 2, (255, 60, 36))
    for s in LR:
        f.ball((s * 5 - .6, y + 2.6, 15.6), .6, glow(255, 240, 200))
        for k in (0, 1, 2):
            f.limb([(s * 4, y - 3.5 - k, 19), (s * 13, y - 2 - k * 2.6, 17)], .28, Mat((210, 196, 170), rough=0, glow=.4, line=False))
    if a:
        f.part()
        f.ball((0, y - 7.5, 18), (4.2, 3.6, 3.4), Mat((92, 14, 22), rough=0))
        for s in LR:
            f.limb([(s * 1.5, y - 4.6, 21.5), (s * 1.3, y - 8.6, 22)], [1.1, .6], TOOTH)
    else:
        f.limb([(-.9, y - 6.5, 20), (-.9, y - 9.4, 20)], .9, TOOTH)
        f.limb([(1, y - 6.5, 20), (1, y - 9.4, 20)], .9, TOOTH)
    f.part()
    for s in LR:
        if a:
            f.limb([(s * 9, 18, 6), (s * 17, 22, 12), (s * 16, 30, 16)], [3.4, 3, 2.2], fur)
            f.ball((s * 16, 31, 17), 2.6, pink)
            claws(f, s * 16, 32, 18, s, 3, .9, down=False)
        else:
            f.limb([(s * 8, 13, 5), (s * 8.5, 6, 12), (s * 7, 2.6, 15)], [3.6, 2.8, 2], fur)
            f.ball((s * 7, 1.8, 16), (3, 1.8, 3), pink)
            claws(f, s * 7, 2, 18, s, 3, .7)
    return f


def slime(a):
    f = Figure()

    def goo(x, y, z):
        v = .62 + .62 * np.clip(y / (30 if a else 22), 0, 1)
        return np.stack([66 * v, 196 * v, 58 * v + 10], -1)
    body = Mat((70, 200, 60), spec=.9, gloss=22, rough=.10, grain=5, fn=goo)
    light = Mat((168, 250, 120), spec=.5, rough=0, glow=.35)
    f.ball((0, 3, 0), (24, 5, 14), body)
    f.ball((-17, 3, 6), (7, 4, 7), body)
    f.ball((16, 3, 7), (8, 4.5, 7), body)
    f.ball((4, 2, 12), (8, 3.6, 7), body)
    if a:
        f.limb([(0, 8, 0), (0, 22, 2), (0, 34, 8)], [17, 14, 11], body)
        f.limb([(-12, 14, 4), (-20, 22, 8), (-21, 31, 12)], [6, 4.5, 3.4], body)
        f.limb([(12, 14, 4), (20, 20, 8), (22, 28, 12)], [6, 4.5, 3.4], body)
        ey, ez, my = 36, 17, 25
    else:
        f.ball((0, 9, 0), (19, 15, 12), body)
        f.ball((-7, 12, 2), (11, 10, 10), body)
        ey, ez, my = 16, 11.5, 8.5
    f.part()
    f.ball((0, my, ez - (0 if a else -1)), (7.5 if a else 7, 5 if a else 2, 4), Mat((16, 62, 26), rough=0))
    if a:
        for x in (-4, 0, 4):
            f.limb([(x, my + 5, ez + 3), (x, my + 1.4, ez + 4)], [1.1, .4], light)
    f.part()
    for s in LR:
        f.ball((s * 6, ey, ez), (3.4, 3.6, 3), Mat((240, 250, 190), rough=0, spec=.3, glow=.4))
        f.ball((s * 5.4, ey - .6, ez + 2.4), (1.6, 2.1, 1.5), glow(14, 30, 14))
    for x, y, z, r in ((-13, 7, 8, 1.8), (12, 9, 9, 1.5), (15, 5, 9, 1.1), (-3, 3, 16, 1.3), (-17, 4, 12, 1.1)):
        f.ball((x, y, z), r, light)
    return f


def skull(f, x, y, z, k=1.0, mat=BONE, eye=(255, 96, 32), jaw=0):
    dark = Mat((26, 18, 20), rough=0)
    f.ball((x, y + 2 * k, z - 1), (7 * k, 6.6 * k, 6.5 * k), mat)
    f.ball((x, y - 3.4 * k, z + .6), (4.8 * k, 4.4 * k, 5 * k), mat)
    f.ball((x, y - 6.6 * k - jaw, z + .8), (4.1 * k, 2.4 * k, 4.4 * k), mat)
    for s in LR:
        f.ball((x + s * 2.9 * k, y + .4 * k, z + 4 * k), (2.3 * k, 2.3 * k, 2.2 * k), dark)
        if eye:
            f.ball((x + s * 2.8 * k, y + .3 * k, z + 6 * k), .95 * k, glow(*eye))
    f.ball((x, y - 2.8 * k, z + 5 * k), (1 * k, 1.4 * k, 1.2 * k), dark)
    f.ball((x, y - 5.4 * k - jaw * .5, z + 4.6 * k), (3.3 * k, .8 * k + jaw * .6, 1.4 * k), dark)
    for t in (-2, -.7, .7, 2):
        f.ball((x + t * k, y - 5 * k, z + 6 * k), (.5 * k, .8 * k, .6), TOOTH)


def skeleton(a):
    f = Figure()
    b = BONE
    dark = Mat((60, 44, 40), rough=.1)
    lean = 3 if a else 0
    for s in LR:                                             # legs
        st = 2 if a else 0
        f.limb([(s * 4.5, 22, 0), (s * (6 + st), 12, 3)], [2, 1.5], b)
        f.ball((s * (6 + st), 12, 3.6), 2.2, b)
        f.limb([(s * (6 + st), 11, 3), (s * (6.4 + st), 2, 0)], [1.7, 1.3], b)
        f.ball((s * (7.4 + st), 1.6, 3), (3.4, 1.7, 5), b)
    f.ball((0, 22.5, 0), (7, 3.4, 4), b)
    f.ball((0, 21.6, 3.4), (2.4, 2, 2), dark)
    f.limb([(0, 22, 0), (0, 30, -1), (0, 42, 0)], 1.7, b)
    for y in (24, 26.4):
        f.ball((0, y, 1), (2.5, .9, 2), b)
    f.part()
    f.ball((0, 34, -2), (6.6, 7, 3.4), dark)
    for k, (y, w) in enumerate(((38.6, 8), (35.6, 8.4), (32.6, 7.8), (29.8, 6.4))):
        for s in LR:
            f.limb([(s * .6, y - .4, 5), (s * w * .6, y, 4.6), (s * w, y + 1, 0), (s * w * .8, y + 1.6, -4)], 1.05, b)
    f.limb([(0, 39.5, 5.4), (0, 30, 5.4)], 1.3, b)
    f.limb([(-9.5, 41, 0), (0, 40.4, 2.6), (9.5, 41, 0)], 1.3, b)
    f.part()
    for s in LR:
        f.ball((s * 9.8, 40.4, 0), 2.5, b)
    # shield arm (left in the picture), then the sword arm
    f.limb([(-10, 40, 0), (-14, 31, 3)], [1.6, 1.3], b)
    f.limb([(-14, 31, 3), (-12.5, 25, 9)], [1.4, 1.1], b)
    if a:
        f.limb([(10, 40, 0), (16, 45, 4)], [1.6, 1.3], b)
        f.limb([(16, 45, 4), (12, 52, 8)], [1.4, 1.1], b)
        hx, hy, hz, tx, ty = 12, 53, 9, -10, 60
    else:
        f.limb([(10, 40, 0), (15, 31, 2)], [1.6, 1.3], b)
        f.limb([(15, 31, 2), (16.5, 23.5, 8)], [1.4, 1.1], b)
        hx, hy, hz, tx, ty = 16.5, 23, 9, 20, 49
    f.part()
    d = np.array((tx - hx, ty - hy)) / np.hypot(tx - hx, ty - hy)
    n = np.array((-d[1], d[0]))
    p = lambda u, v, z: (hx + d[0] * u + n[0] * v, hy + d[1] * u + n[1] * v, hz + z)
    f.flat([p(2, 1.9, 0), p(21, 1.6, 0), p(25, 0, 0), p(21, -1.6, 0), p(2, -1.9, 0)], STEEL, 1.6)
    f.limb([p(2, -5, .6), p(2, 5, .6)], 1.1, GOLD)
    f.limb([p(1, 0, .4), p(-4, 0, .4)], 1.1, LEATHER)
    f.ball((hx, hy, hz + 1), 2.2, b)
    f.part()                                                  # a round shield
    sx, sy = -14.5, 25
    f.ball((sx, sy, 10), (8.4, 8.8, 2.2), IRON)
    f.ball((sx, sy, 11), (6.8, 7.2, 2.2), Mat((122, 40, 34), rough=.2, grain=2, spec=.1))
    f.ball((sx, sy, 12.4), (2.4, 2.5, 2.4), IRON)
    f.part()
    skull(f, lean * .3, 48, 3, 1.0, jaw=1.6 if a else 0)
    return f


def spider(a):
    f = Figure()
    hair = Mat((112, 46, 132), rough=.4, grain=1.3)
    dark = Mat((74, 32, 96), rough=.35, grain=1.4, spec=.15)

    def mark(x, y, z):
        m = (np.abs(np.abs(x) - 3.4 + (y - 26) * .25) < 1.4) & (y > 20)
        return np.where(m[:, None], (236, 126, 40), (112, 46, 132))
    up = 4 if a else 0
    f.ball((0, 23 + up, -14), (14.5, 13, 13), Mat((112, 46, 132), rough=.35, grain=1.4, fn=mark, spec=.12))
    f.part()
    legs = [(9, 34, 21, 33, 27.5, 2, -6), (8, 28, 20, 24, 24, 0, 2), (7, 25, 17, 18, 17.5, 0, 9), (5, 19, 10.5, 13, 10, 0, 15)]
    for k, (x0, y1, x1, _, x2, y2, z) in enumerate(legs):
        for s in LR:
            if a and k == 2:
                pts = [(s * 6, 14 + up, 4), (s * 16, 28, 10), (s * 19, 38, 14), (s * 13, 45, 20)]
            else:
                pts = [(s * 6, 13 + up, 2), (s * x1 * .7, y1 - 2 + up, z), (s * x1, y1 * .62 + up, z + 1), (s * x2, y2, z + 2)]
            f.limb(pts, [2.4, 2.2, 1.6, .7], dark)
            f.ball(pts[1], 2.2, hair)
    f.part()
    f.ball((0, 13 + up, 6), (9.5, 8, 9), hair)
    f.part()
    f.ball((0, 12 + up, 12), (6.6, 6, 5), dark)
    for x, y, r in ((2.3, 14.4, 1.7), (5, 15.8, 1.2), (1.6, 17.6, 1), (4.6, 12.4, .9)):
        for s in LR:
            f.ball((s * x, y + up, 16.4 - x * .3), r, glow(255, 48, 40))
            f.ball((s * x - .3, y + .5 + up, 17.6 - x * .3), r * .32, glow(255, 230, 210))
    f.part()
    for s in LR:
        o = 1.6 if a else 0
        f.ball((s * (2.4 + o), 8.4 + up, 16), (2.3, 2.8, 2.6), hair)
        f.limb([(s * (2.6 + o), 7 + up, 17.6), (s * (3.2 + o), 4 + up, 19), (s * (1.4 + o), 1.8 + up, 19)], [1.2, 1, .3], TOOTH)
    return f


def wing(f, x, y, z, s, tips, mat, bone, thick=1.1):
    """a bat's wing: from (x, y) to the finger tips, scalloped between them"""
    w = np.array(tips[0], float)                 # the wrist
    pts = [(s * x, y), (s * w[0], w[1])]
    fing = tips[1:]
    pts.append((s * fing[0][0], fing[0][1]))
    for (xa, ya), (xb, yb) in zip(fing, fing[1:]):
        mx, my = (xa + xb) / 2, (ya + yb) / 2
        pts.append((s * (mx + (w[0] - mx) * .3), my + (w[1] - my) * .3))
        pts.append((s * xb, yb))
    f.flat([(px, py, z) for px, py in pts], mat, 2.4)
    f.limb([(s * x, y, z + .8), (s * w[0], w[1], z + 1.5)], [thick * 1.4, thick], bone)
    for t in fing:
        f.limb([(s * w[0], w[1], z + 1.5), (s * t[0], t[1], z + .6)], [thick * .8, .35], bone)


def imp(a):
    f = Figure()
    red = Mat((204, 50, 40), rough=.14, spec=.18)
    dark = Mat((132, 26, 34), rough=.14)
    horn = Mat((232, 206, 150), rough=.1, spec=.2)
    for s in LR:
        wing(f, 5, 24, -8, s, ([(17, 40), (24, 44), (25, 30), (18, 22)] if a else [(15, 35), (23, 36), (23, 25), (16, 18)]),
             Mat((112, 24, 48), rough=.2), dark)
    f.limb([(3, 10, -6), (13, 5, -6), (20, 9, -4), (19, 17, -4)], [1.5, 1.2, 1, .8], dark)
    f.flat([(16, 16, -3), (19, 23, -3), (22, 16.5, -3)], red, 1)
    f.part()
    for s in LR:
        f.limb([(s * 4, 13, 0), (s * 8, 9, 4), (s * 6.5, 2.5, 1)], [4, 3, 1.8], red)
        f.ball((s * 7.4, 1.8, 4), (3.4, 1.8, 4), red)
        claws(f, s * 7.4, 2, 7, s, 3, .7)
    f.ball((0, 17, 0), (7.6, 8.4, 6.5), red)
    f.ball((0, 15.5, 3), (5.4, 5.8, 5), Mat((236, 128, 84), rough=.08))
    f.part()
    for s in LR:
        if a:
            f.limb([(s * 6.5, 22, 2), (s * 14, 23, 7), (s * 13.5, 32, 13)], [2.8, 2.3, 1.7], red)
            f.ball((s * 13.5, 33, 13.5), 2.4, red)
            claws(f, s * 13.5, 34, 14, s, 3, .9, down=False)
        else:
            f.limb([(s * 6.5, 22, 1), (s * 13, 17, 4), (s * 11, 10, 10)], [2.8, 2.3, 1.7], red)
            f.ball((s * 11, 9.4, 10.5), 2.4, red)
            claws(f, s * 11, 9, 11, s, 3, .8)
    if a:
        for x in (-13.5, 13.5):
            f.ball((x, 39, 13), 4.2, glow(255, 132, 24))
            f.ball((x, 38.4, 15), 2.6, glow(255, 232, 110))
            f.limb([(x, 41, 13), (x + 1, 46, 13)], [2.6, .4], glow(255, 132, 24))
    f.part()
    y = 30 if not a else 29
    for s in LR:
        f.flat([(s * 6, y + 3, 1), (s * 17, y + 7, -1), (s * 13, y - 1, 0), (s * 7, y - 3, 2)], red, 2)
        f.limb([(s * 4.5, y + 6, 1), (s * 7.5, y + 11, 0), (s * 6, y + 16, 2)], [2.1, 1.6, .4], horn)
    f.part()
    f.ball((0, y, 3), (9, 8, 8), red)
    f.ball((0, y - 4, 6), (6.6, 4.6, 6), red)
    f.limb([(0, y, 11), (0, y - 2, 13.4)], [1.4, 1.7], red)
    for s in LR:
        f.ball((s * 4, y + 1, 9.4), (2.9, 2.1, 2), glow(255, 226, 60), rot=s * 22)
        f.ball((s * 3.6, y + .8, 11.2), (.8, 1.6, .8), glow(20, 8, 8))
        f.limb([(s * 1.4, y + 1.8, 11.6), (s * 7, y + 4.6, 9.6)], [1.1, .8], dark)
    f.part()
    f.ball((0, y - 5.6, 10.8), (5, 2.8 if a else 1.5, 1.8), Mat((46, 8, 18), rough=0))
    for x in (-3.4, -1.2, 1.2, 3.4):
        f.limb([(x, y - 4.4, 12), (x, y - 6.2, 12.6)], [.9, .3], TOOTH)
    return f


def golem(a):
    f = Figure()

    def crack(x, y, z):
        n = noise3(x / 5.5, y / 5.5, z / 9, 5)
        m = np.abs(n) < .055
        return np.where(m[:, None], (255, 150, 40), (178, 100, 54))
    rock = Mat((178, 100, 54), rough=.34, grain=2.2, spec=.06, fn=crack)
    r2 = Mat((150, 84, 50), rough=.36, grain=2.2, spec=.06)
    for s in LR:
        o = 1.5 if a else 0
        f.ball((s * (8.5 + o), 4, 2), (7.6, 4.6, 7), r2, p=4)
        f.part()
        f.ball((s * (8 + o), 12, 0), (6.2, 7, 6), rock, p=3.4, rot=s * 4)
        f.part()
    f.ball((0, 20, 0), (11, 5, 7), r2, p=3.6)
    f.part()
    f.ball((0, 33, 0), (16.5, 12, 9), rock, p=3)
    f.part()
    f.ball((-7, 37, 6), (7.6, 6, 5), r2, p=3.2, rot=8)
    f.ball((7, 37, 6), (7.6, 6, 5), r2, p=3.2, rot=-8)
    f.part()
    for s in LR:
        f.ball((s * 19, 40, 0), (7.4, 7, 7), rock, p=3, rot=s * 12)
        f.part()
        if a:
            f.ball((s * 23, 47, 5), (4.8, 6.4, 5), r2, p=3.2, rot=-s * 10)
            f.part()
            f.ball((s * 20, 56, 9), (7, 6.6, 7), rock, p=3.4)
        else:
            f.ball((s * 22, 29, 3), (4.8, 7, 5), r2, p=3.2, rot=s * 6)
            f.part()
            f.ball((s * 22, 17.5, 7), (6.6, 7.2, 6.6), rock, p=3.4)
            for k in (-1, 0, 1):
                f.limb([(s * 22 + k * 3.6, 13, 13), (s * 22 + k * 3.4, 11, 12)], 1.7, r2)
        f.part()
    f.ball((0, 47, 5), (7.6, 7, 6.6), rock, p=3)
    f.part()
    f.ball((0, 49.4, 8), (7.4, 2.4, 5.4), r2, p=3.4)
    f.ball((0, 42.6, 9), (5.4, 2.6, 4), r2, p=3.4)
    eyes(f, 3.3, 46.8, 11, 1.7, (255, 214, 70))
    f.ball((0, 44.4, 11.4), (3.6, 1.5 if a else .6, 1.6), glow(255, 120, 24))
    return f


def bat(a):
    f = Figure()
    fur = Mat((98, 86, 104), rough=.4, grain=1.3)
    skin = Mat((104, 62, 84), rough=.2, grain=3)
    bone = Mat((68, 52, 72), rough=.1)
    y = 33 if a else 30
    for s in LR:
        wing(f, 5, y + 2, -3, s, ([(18, y + 18), (28, y + 23), (29.5, y + 8), (22, y - 3), (11, y - 6)] if a else
                                  [(16, y + 9), (28.5, y + 11), (29, y - 4), (21, y - 9), (10, y - 9)]), skin, bone, 1.2)
        f.limb([(s * 3, y - 7, 1), (s * 4, y - 13, 3)], [1.4, .8], bone)
        claws(f, s * 4, y - 13, 3, s, 2, .7)
    f.part()
    f.ball((0, y - 1, 0), (6.6, 8.6, 6), fur)
    f.ball((0, y - 2, 3), (4.4, 6, 4), Mat((150, 130, 136), rough=.4, grain=1.3))
    f.part()
    for s in LR:
        f.flat([(s * 1.4, y + 10, 4), (s * 6, y + 19, 3), (s * 8, y + 9, 4), (s * 6, y + 5, 5)], fur, 1.5)
        f.flat([(s * 3, y + 10, 5.4), (s * 5.6, y + 16, 4.4), (s * 6.6, y + 9, 5.4)], Mat((196, 120, 124), rough=0), 1.2)
    f.ball((0, y + 6.6, 4), (6.2, 5.8, 5.6), fur)
    f.ball((0, y + 4, 8), (3.6, 2.8, 3), Mat((150, 116, 120), rough=.1))
    f.ball((0, y + 5, 10.8), (1.6, 1.1, .8), Mat((70, 40, 48), rough=0))
    eyes(f, 3.2, y + 8, 8.4, 1.6, (255, 206, 50), .6)
    f.part()
    f.ball((0, y + (1 if a else 1.8), 9.6), (3, 3 if a else 1.1, 1.6), Mat((110, 16, 28), rough=0))
    for s in LR:
        f.limb([(s * 1.7, y + 2.8, 11), (s * 1.7, y - .4, 11.4)], [.95, .3], TOOTH)
    return f


def beetle(a):
    f = Figure()
    up = 5 if a else 0

    def shell(x, y, z):
        d = np.abs(x) < .8
        v = 1 + .25 * np.sin(np.abs(x) * 1.25)
        c = np.stack([40 * v, 76 * v, 206 * v], -1)
        spots = (np.hypot(np.abs(x) - 8, y - 21 - up) < 2.8) | (np.hypot(np.abs(x) - 11.4, y - 13 - up) < 2.1)
        c = np.where(spots[:, None], (80, 208, 226), c)
        return np.where(d[:, None], (18, 26, 84), c)
    sh = Mat((40, 76, 206), spec=1.0, gloss=16, rough=.04, fn=shell)
    leg = Mat((46, 48, 92), spec=.4, rough=.08)
    for k, (x1, y1, x2, z) in enumerate(((19, 18, 26.5, -4), (20, 13, 25, 4), (16, 10, 18.5, 12))):
        for s in LR:
            if a and k == 2:
                pts = [(s * 9, 9, 6), (s * 18, 20, 12), (s * 16, 30, 17)]
            else:
                pts = [(s * 9, 7 + up, 2), (s * x1, y1 + up, z), (s * x2, 0.6, z + 2)]
            f.limb(pts, [2.2, 1.9, .8], leg, smooth=False)
            f.ball(pts[1], 2.1, leg)
    f.part()
    f.ball((0, 14 + up, -4), (18, 14, 14), sh)
    f.part()
    f.ball((0, 11 + up, 7), (11, 7.6, 7), Mat((34, 52, 150), spec=.8, gloss=16, rough=.05))
    f.part()
    f.ball((0, 7.6 + up, 13), (7, 5, 5), Mat((40, 40, 84), spec=.6, gloss=14, rough=.05))
    eyes(f, 5.2, 9.6 + up, 15, 1.9, (255, 150, 40), .7)
    for s in LR:
        o = 3 if a else 0
        f.limb([(s * 3, 5 + up, 16), (s * (8 + o), 4 + up, 20), (s * (6.4 + o), 0.8 + up * 1.2, 23), (s * (1.6 + o), .6 + up, 24)],
               [1.9, 1.9, 1.3, .4], Mat((206, 170, 96), spec=.5, rough=.05))
        f.limb([(s * 3, 12 + up, 15), (s * 8, 20 + up, 15), (s * 13, 23 + up, 16)], [.8, .6, .5], leg)
        f.ball((s * 13, 23 + up, 16), 1.1, leg)
    return f


def zombie(a):
    f = Figure()
    skin = Mat((124, 160, 92), rough=.26, grain=2)
    sick = Mat((92, 122, 74), rough=.3, grain=2)
    shirt = Mat((118, 92, 70), rough=.3, grain=1.8)
    trou = Mat((66, 72, 104), rough=.26, grain=1.8)
    blood = Mat((150, 28, 28), rough=.1, spec=.3)
    for s in LR:
        f.limb([(s * 4.4, 23, 0), (s * 5.4, 12, 2.6 if s < 0 else 0), (s * 6, 3, 0)], [4.6, 3.8, 3.1], trou)
        f.limb([(s * 6, 4, 0), (s * 6, 2.4, 1)], 2.6, skin)
        f.ball((s * 6.8, 1.8, 3.4), (3.4, 2, 5), sick)
    f.part()
    f.ball((0, 24, 0), (8, 4, 5.4), trou)
    f.ball((0, 33, 0), (9.4, 10.5, 6), shirt)
    f.flat([(-8, 27, 5), (-7, 21, 6), (-4, 25, 6), (-1, 20, 6), (2, 25, 6), (5, 21, 6), (8, 27, 5)], shirt)
    f.ball((3.4, 32, 4.6), (3.6, 4.6, 2), sick)
    for y in (30, 32.4, 34.8):
        f.limb([(1.2, y, 6.4), (5.6, y + .8, 5.8)], .55, BONE)
    f.ball((-3, 37, 5), (2.6, 3, 1.4), blood)
    f.part()
    for s in LR:
        f.ball((s * 9.6, 40, 0), (4, 4, 4), shirt)
        if a:
            f.limb([(s * 10, 39, 0), (s * 13, 38, 8), (s * 11, 41, 18)], [3.2, 2.9, 2.3], skin)
            x, y, z, dn = s * 11, 42, 20, False
        elif s < 0:
            f.limb([(-10, 39, 0), (-15, 34, 6), (-15, 33, 16)], [3.2, 2.8, 2.2], skin)
            x, y, z, dn = -15, 32.6, 17, True
        else:
            f.limb([(10, 39, 0), (14.5, 31, 1), (15, 22, 6)], [3.2, 2.8, 2.2], skin)
            x, y, z, dn = 15, 20.6, 6.6, True
        f.part()
        f.ball((x, y, z), (3, 2.8, 2.4), skin)
        for k in (-1, 0, 1, 2):
            f.limb([(x + (k - .5) * 1.7, y, z + 1), (x + (k - .5) * 2.2, y + (-5 if dn else 5), z + 1.8)], [1, .7], skin)
        f.part()
    x = 1.5
    f.limb([(0, 41, 0), (x, 46, 2)], 3.2, sick)
    f.part()
    f.ball((x, 50.5, 3), (6.6, 7.4, 6.6), skin, rot=-6)
    f.ball((x, 46, 5), (4.8, 3.6, 5), skin)
    f.ball((x - 2, 56, 1.6), (5.4, 3, 5.6), Mat((52, 44, 40), rough=.5, grain=1.2))
    f.ball((x + 4.4, 54.6, 5), (2.3, 2, 2), blood)
    for s, r in ((-1, 1.9), (1, 1.5)):
        f.ball((x + s * 2.9, 50.6, 8), (2.3, 2.1, 1.7), Mat((44, 42, 32), rough=0))
        f.ball((x + s * 2.9, 50.6, 9.3), r * .7, glow(244, 240, 170))
    f.ball((x, 48, 9.8), (1, 1.3, 1), sick)
    f.ball((x, 45 if not a else 44.4, 9), (2.9, 1.3 if not a else 3, 1.5), Mat((46, 14, 18), rough=0))
    for t in (-1.8, 0, 1.8):
        f.ball((x + t, 46 if not a else 46.6, 10.2), (.6, .8, .5), TOOTH)
    return f


def fungoid(a):
    f = Figure()

    def cap(x, y, z):
        out = np.tile(np.array((206, 52, 48), float), (len(x), 1))
        for cx, cy, r in ((-13, cy0 + 6, 3), (-5, cy0 + 12, 3.2), (5.5, cy0 + 7.6, 3.6), (14, cy0 + 8, 2.6), (13, cy0 + 1.8, 2.2),
                          (-19, cy0 + 1.4, 2), (-4, cy0 + 3.4, 2.4), (3, cy0 + 14.6, 1.8), (20, cy0 + 2.4, 1.7)):
            out[np.hypot(x - cx, (y - cy) * 1.15) < r] = (248, 236, 206)
        return out
    flesh = Mat((226, 206, 166), rough=.14, grain=2.4)
    cy0 = 27 if a else 23
    for s in LR:
        f.ball((s * 6.4, 3, 1), (6, 4, 6), flesh)
    f.limb([(0, 5, 0), (0, 15, 0), (0, cy0, 0)], [10.5, 8.6, 8], flesh)
    f.part()
    for s in LR:
        if a:
            f.limb([(s * 8, 14, 2), (s * 16, 17, 7), (s * 19, 24, 12)], [2.8, 2.6, 2.8], flesh)
        else:
            f.limb([(s * 8, 14, 2), (s * 14, 10, 5), (s * 14, 5, 9)], [2.8, 2.4, 2.8], flesh)
    f.part()
    f.ball((0, cy0 + 1, 0), (22.5, 4, 14), Mat((182, 136, 110), rough=.2, grain=1.2, fn=lambda x, y, z: 1 + .22 * np.sign(np.sin(x * 1.5))))
    f.part()

    f.ball((0, cy0 + 4, 0), (24, 15, 14), Mat((206, 52, 48), spec=.4, gloss=20, rough=.08, fn=cap))
    # the lower half of the cap is hollow: put gills and face in front of it
    f.part()
    f.ball((0, cy0 - 1.6, 9), (20, 3.4, 6), Mat((168, 118, 96), rough=.2, grain=1.2, fn=lambda x, y, z: 1 + .25 * np.sign(np.sin(x * 1.6))))
    f.part()
    f.ball((0, 13, 8), (7.6, 9 if a else 7.4, 4), flesh)
    for s in LR:
        f.ball((s * 3.6, 16 if not a else 18, 11.4), (2, 2.5, 1.5), glow(30, 18, 22))
        f.ball((s * 3.6, 16.2 if not a else 18.2, 12.8), .9, glow(255, 200, 60))
    f.ball((0, 10.6, 11.6), (3.6, 3.6 if a else 1.2, 1.5), Mat((70, 26, 34), rough=0))
    if a:
        rng = np.random.default_rng(3)
        for _ in range(26):
            x, y = rng.uniform(-28, 28), rng.uniform(4, 58)
            if abs(x) > 13 or y > 46:
                f.ball((x, y, 14), rng.uniform(.7, 1.4), glow(206, 232, 96))
    return f


def serpent(a):
    f = Figure()

    def scale(x, y, z):
        m = np.sin(x * 1.5 + y * 1.5) * np.sin(x * 1.5 - y * 1.5)
        v = 1 + .22 * np.sign(m)
        return np.stack([204 * v, 172 * v, 44 * v], -1)
    skin = Mat((204, 172, 44), spec=.35, rough=.08, fn=scale)
    belly = Mat((240, 224, 150), rough=.05, spec=.2, fn=lambda x, y, z: 1 - .24 * (np.sin(y * 2.3) > .55))
    band = Mat((116, 78, 26), rough=.1, spec=.2)
    f.limb([(-6, 5, -10), (-22, 5, -6), (-22, 4.6, 4), (-6, 4.4, 9), (12, 4.6, 8), (23, 4.8, 0), (16, 8, -8), (2, 10, -8)],
           [4, 5, 5, 5, 5, 5, 5, 5], skin)
    f.limb([(18, 3, 8), (25, 2.4, 11), (27, 5, 12)], [2.4, 1.4, .5], skin)
    f.part()
    z2 = 14 if a else 6
    top = 45 if a else 47
    f.limb([(0, 8, -6), (-4, 18, -4), (1, 30, 0), (0, top - 4, z2 - 4)], [6, 5.8, 5.4, 4.6], skin)
    f.part()
    hood = [(0, top - 26), (6, top - 21), (13.5, top - 11), (13, top - 3), (7, top + 2), (0, top + 3)]
    f.flat([(x, y, z2 - 3) for x, y in hood] + [(-x, y, z2 - 3) for x, y in hood[::-1]], skin, 5)
    for s in LR:
        f.limb([(s * 7.4, top - 6, z2 - 2.2), (s * 9.4, top - 10, z2 - 2.2), (s * 7, top - 13, z2 - 2.2)], 1.1, band)
    f.limb([(0, 10, 0), (-2.4, 19, 2), (1, 30, 4.6), (0, top - 5, z2 + .4)], [3.6, 3.8, 3.8, 3.2], belly)
    f.part()
    f.ball((0, top, z2 + 3), (7.2, 5.6, 8), skin)
    f.ball((0, top - 2, z2 + 8), (5.2, 3.6, 5), skin)
    for s in LR:
        f.ball((s * 4.6, top + 1.6, z2 + 8), (1.9, 1.6, 1.6), glow(255, 84, 30), rot=s * 18)
        f.ball((s * 4.6, top + 1.6, z2 + 9.5), (.5, 1.4, .5), glow(16, 8, 8))
        f.ball((s * 1.4, top - .6, z2 + 12.8), .6, BLACK)
    if a:
        f.part()
        f.ball((0, top - 7, z2 + 8), (5, 4.6, 4), Mat((160, 34, 44), rough=0))
        f.ball((0, top - 11, z2 + 9), (4.4, 1.8, 4), skin)
        for s in LR:
            f.limb([(s * 3, top - 3.6, z2 + 12), (s * 2.8, top - 9, z2 + 13)], [1.2, .3], TOOTH)
        f.limb([(0, top - 9, z2 + 11), (0, top - 13, z2 + 14)], .8, glow(230, 40, 60))
        y0 = top - 13
    else:
        f.limb([(-3.6, top - 3.4, z2 + 11.4), (0, top - 4, z2 + 13), (3.6, top - 3.4, z2 + 11.4)], .55, band)
        f.limb([(0, top - 4, z2 + 12.6), (0, top - 7.4, z2 + 14)], .8, glow(230, 40, 60))
        y0 = top - 7.4
    for s in LR:
        f.limb([(0, y0, z2 + 14), (s * 2, y0 - 2.6, z2 + 14)], .6, glow(230, 40, 60))
    return f


def wraith(a):
    f = Figure()

    def cloth(x, y, z):
        v = 1 + .3 * np.sin(x * .9 + 2 * np.sin(y * .12)) * np.clip((44 - y) / 20, 0, 1)
        t = np.clip(y / 30, .25, 1)
        return np.stack([92 * v * t, 88 * v * t, 178 * v * (.35 + .65 * t)], -1)
    robe = Mat((92, 88, 178), rough=.12, grain=3, fn=cloth)
    glowc = (150, 236, 255)
    b = Mat((186, 206, 226), rough=.1)
    rag = [(-13, 8), (-10, 1), (-7, 9), (-3, 0), (0, 8), (4, -1), (7, 9), (11, 3), (13, 10)]
    f.flat([(-7, 42, -1)] + [(x, y, 0) for x, y in rag] + [(7, 42, -1)], robe, 5)
    f.limb([(0, 44, 0), (0, 30, 1), (0, 16, 0)], [7, 9, 10], robe)
    f.part()
    for s in LR:
        if a:
            pts = [(s * 6, 42, 0), (s * 15, 45, 4), (s * 20, 53, 9)]
            hx, hy, hz, dn = s * 21, 55, 10, False
            hang = [(s * 6, 44, 1), (s * 16, 49, 4), (s * 22, 53, 6), (s * 23, 40, 4), (s * 19, 34, 4), (s * 17, 38, 4), (s * 12, 27, 3), (s * 6, 32, 2)]
        else:
            pts = [(s * 6, 42, 0), (s * 14, 38, 4), (s * 19, 35, 10)]
            hx, hy, hz, dn = s * 21, 34, 11, True
            hang = [(s * 6, 44, 1), (s * 15, 41, 4), (s * 21, 37, 6), (s * 20, 26, 4), (s * 17, 20, 4), (s * 15, 26, 4), (s * 12, 18, 3), (s * 6, 28, 2)]
        f.flat(hang, robe, 4)
        f.limb(pts, [4.6, 4, 3.6], robe)
        f.part()
        f.ball((hx, hy, hz), 2, b)
        for k in range(4):
            o = (k - 1.5)
            f.limb([(hx + o, hy, hz), (hx + o * 1.9 + s, hy + (-3.4 if dn else 3.4), hz + 2), (hx + o * 2.1 + s * .6, hy + (-7 if dn else 7), hz + 1)],
                   [.9, .75, .4], b)
        f.part()
    f.ball((0, 49, 1), (8.4, 9.4, 8), robe)
    f.limb([(-5, 55, 0), (0, 60, -1), (5, 55, 0)], [4, 2.6, 4], robe)
    f.part()
    f.ball((0, 47.6, 6), (5.6, 7, 4), Mat((16, 14, 34), rough=0))
    eyes(f, 2.5, 49, 9.4, 1.5, glowc)
    if a:
        f.ball((0, 43.6, 9), (2.2, 2.8, 1.4), Mat((60, 120, 170), rough=0, glow=.8))
    return f


def gargoyle(a):
    f = Figure()
    st = Mat((136, 138, 146), rough=.3, grain=1.5)
    dk = Mat((98, 100, 112), rough=.3, grain=1.8)
    base = Mat((116, 110, 104), rough=.3, grain=1.8)
    for s in LR:
        wing(f, 5, 32, -8, s, ([(19, 54), (29, 57), (30, 38), (23, 26), (14, 20)] if a else
                               [(15, 50), (22, 56), (25, 38), (21, 25), (13, 19)]), dk, st, 1.6)
    f.ball((0, 3, 0), (19, 4, 12), base, p=6)
    f.part()
    for s in LR:
        f.limb([(s * 5, 14, -2), (s * 13, 20, 4), (s * 10, 9, 6)], [5.4, 5, 3], st)
        f.ball((s * 10.6, 8, 10), (4.4, 2.2, 5), st)
        claws(f, s * 10.6, 8, 13.6, s, 3, .9, BONE)
    f.part()
    f.ball((0, 25, 0), (9.6, 11.5, 7), st)
    f.ball((-4.4, 30, 5), (5, 4, 3), st)
    f.ball((4.4, 30, 5), (5, 4, 3), st)
    for y in (24.5, 20.8):
        f.ball((-2.4, y, 6), (2.3, 1.8, 2), st)
        f.ball((2.4, y, 6), (2.3, 1.8, 2), st)
    f.part()
    for s in LR:
        f.ball((s * 11, 33, 1), 4.6, st)
        if a:
            f.limb([(s * 11, 33, 1), (s * 17, 31, 8), (s * 15, 40, 15)], [3.9, 3.4, 2.6], st)
            f.ball((s * 15, 41.6, 16), 3.2, st)
            claws(f, s * 15, 43, 17, s, 3, 1.2, BONE, down=False)
        else:
            f.limb([(s * 11, 33, 1), (s * 14, 23, 6), (s * 5.6, 14, 11)], [3.9, 3.2, 2.5], st)
            f.ball((s * 5, 12.4, 12), 3, st)
            claws(f, s * 5, 12, 13.4, s, 3, .9, BONE)
    f.part()
    y = 41
    for s in LR:
        f.limb([(s * 4, y + 4, 3), (s * 8.6, y + 9, 1), (s * 8, y + 14, 4)], [2.3, 1.7, .4], dk)
        f.flat([(s * 5.6, y + 2.4, 3), (s * 13, y + 6, 1), (s * 6.6, y - 2, 3)], st, 1.4)
    f.ball((0, y, 4), (7.6, 6.8, 7), st)
    f.part()
    f.ball((0, y - 3.4, 9), (5.4, 4, 5), st)
    f.limb([(-6.4, y + 3.2, 9), (0, y + 1, 12), (6.4, y + 3.2, 9)], 1.5, dk)
    eyes(f, 3.6, y + .6, 10.4, 1.5, (120, 255, 150))
    f.ball((0, y - 1.4, 14), (2.2, 1.5, 1.4), dk)
    f.ball((0, y - 5, 12.6), (4, 2.6 if a else 1, 1.8), Mat((28, 24, 32), rough=0))
    for s in LR:
        f.limb([(s * 2.6, y - 6 if not a else y - 7, 14), (s * 2.8, y - 2.6, 14.6)], [1, .3], BONE)
    return f


def demon(a):
    f = Figure()
    red = Mat((186, 36, 34), rough=.16, spec=.25, gloss=14)
    dk = Mat((112, 20, 34), rough=.2)
    horn = Mat((64, 52, 58), rough=.12, spec=.4)
    hoof = Mat((44, 36, 42), rough=.1, spec=.3)
    fur = Mat((84, 34, 38), rough=.5, grain=1.2)
    for s in LR:
        wing(f, 6, 40, -9, s, ([(20, 57), (31, 61), (31, 42), (25, 28), (15, 20)] if a else
                               [(18, 54), (28, 57), (29, 38), (23, 22), (14, 16)]), Mat((92, 22, 44), rough=.24), dk, 1.6)
    f.part()
    for s in LR:
        f.limb([(s * 5, 24, 0), (s * 9, 16, 4), (s * 8, 9, -2), (s * 8.6, 4, 1)], [5.4, 4.8, 3.2, 2.6], fur)
        f.ball((s * 8.8, 2.4, 2.6), (3.8, 3, 4.6), hoof, p=2.6)
    f.part()
    f.ball((0, 25, 0), (8, 5, 5.4), fur)
    f.ball((0, 34, 0), (10.6, 11, 6.6), red)
    for s in LR:
        f.ball((s * 5, 39, 4.6), (5.8, 4.4, 3.4), red)
        for y in (33, 29.6):
            f.ball((s * 2.5, y, 5.4), (2.4, 1.7, 1.8), red)
    f.part()
    for s in LR:
        f.ball((s * 12.4, 42, 0), (5.4, 5, 5.2), red)
        if a:
            f.limb([(s * 13, 42, 0), (s * 21, 41, 7), (s * 19.5, 50, 14)], [4.4, 3.7, 2.9], red)
            hx, hy, hz = s * 19.5, 51.6, 15
        else:
            f.limb([(s * 13, 42, 0), (s * 18.5, 32, 3), (s * 17, 22, 10)], [4.4, 3.7, 2.9], red)
            hx, hy, hz = s * 17, 20.6, 11
        f.part()
        f.ball((hx, hy, hz), 3.6, red)
        claws(f, hx, hy + (2 if a else -1), hz + 1, s, 3, 1.3, horn if not a else TOOTH, down=not a)
        f.part()
    y = 49
    for s in LR:
        f.limb([(s * 4.4, y + 3, 3), (s * 11, y + 5, 2), (s * 13, y + 10, 4), (s * 10, y + 14, 6)], [2.7, 2.3, 1.6, .4], horn)
    f.ball((0, y, 4), (6.8, 7, 6.6), red)
    f.ball((0, y - 4, 7), (5.2, 4.2, 5), red)
    f.limb([(-6, y + 3.4, 9), (0, y + .8, 11.4), (6, y + 3.4, 9)], 1.3, dk)
    for s in LR:
        f.ball((s * 3.2, y + .4, 10), (2, 1.4, 1.4), glow(255, 220, 60), rot=s * 24)
    f.ball((0, y - 1.8, 12), (1.8, 1.4, 1.2), dk)
    f.ball((0, y - 5, 11), (4, 3 if a else 1.2, 1.8), Mat((40, 6, 12) if not a else (255, 136, 30), rough=0, glow=.9 if a else 0))
    for t in (-3, -1, 1, 3):
        f.limb([(t, y - 3.8 + (.8 if a else 0), 12.4), (t, y - 5.8 + (.6 if a else 0), 13)], [.85, .3], TOOTH)
    return f


def troll(a):
    f = Figure()
    hide = Mat((158, 92, 76), rough=.26, grain=2.2, spec=.05)
    dark = Mat((118, 64, 58), rough=.3, grain=2)
    hair = Mat((62, 46, 44), rough=.5, grain=1.2)
    cloth = Mat((120, 96, 58), rough=.4, grain=1.4)
    for s in LR:
        f.limb([(s * 6, 18, 0), (s * 9, 10, 3), (s * 8.4, 4, 0)], [6.4, 5.2, 4.4], hide)
        f.ball((s * 9.4, 2.6, 4), (5.4, 2.8, 6.6), dark)
        for k in (-1, 0, 1):
            f.ball((s * 9.4 + k * 3, 1.8, 10), (1.3, 1.2, 1.2), BONE)
    f.part()
    f.flat([(-10, 19, 7), (-8, 10, 8), (-4, 13, 8), (0, 8, 8), (4, 13, 8), (8, 9, 8), (10, 19, 7)], cloth, 2)
    f.ball((0, 29, 0), (15, 15, 10), hide)
    f.ball((0, 24, 4), (11.4, 9, 8.4), Mat((186, 124, 98), rough=.2, grain=2.2))
    f.limb([(-11, 19, 6), (0, 16.6, 12), (11, 19, 6)], 1.7, DARKWOOD)
    f.part()
    for s in LR:
        f.ball((s * 14.4, 40, 0), (7, 6.4, 7), hide)
    f.part()
    f.limb([(-15, 39, 0), (-22, 28, 3), (-19.5, 16, 9)], [5.4, 4.6, 4], hide)
    f.ball((-19.4, 13.4, 10), (4.8, 4.4, 4.6), dark)
    for k in (-1, 0, 1):
        f.limb([(-19.4 + k * 2.8, 11.6, 13), (-19 + k * 2.6, 9, 13.4)], 1.5, dark)
    f.part()
    if a:
        f.limb([(15, 40, 0), (23, 43, 5), (18, 51, 11)], [5.4, 4.6, 4], hide)
        hx, hy, hz, cl = 17, 52.6, 12, [(22, 47, 13), (12, 56, 12), (-6, 58.5, 11), (-17, 57.5, 11)]
    else:
        f.limb([(15, 40, 0), (22, 29, 3), (20, 20, 10)], [5.4, 4.6, 4], hide)
        hx, hy, hz, cl = 20, 18, 11, [(18.5, 11, 13), (20.5, 22, 12), (23, 38, 9), (24, 47, 8)]
    f.part()
    f.limb(cl, [1.8, 2.2, 4, 4.4], WOOD)
    (x3, y3, z3), (x2, y2, z2) = cl[3], cl[2]
    for t in (.1, .5, .9):
        for s in LR:
            px, py = x2 + (x3 - x2) * t, y2 + (y3 - y2) * t
            nx, ny = -(y3 - y2), x3 - x2
            m = np.hypot(nx, ny)
            f.limb([(px + s * nx / m * 3.4, py + s * ny / m * 3.4, z2 + 2), (px + s * nx / m * 6.4, py + s * ny / m * 6.4, z2 + 2.6)], [1.2, .3], STEEL)
    f.ball((hx, hy, hz + 2), (4.6, 4.2, 3.6), dark)
    f.part()
    y = 45
    for s in LR:
        f.flat([(s * 6, y + 2, 6), (s * 14.4, y + 5, 4), (s * 12, y - 1, 5), (s * 6.4, y - 3, 6)], hide, 1.6)
    f.ball((0, y + 1, 7), (8, 7.4, 7), hide)
    f.ball((0, y + 6.6, 5), (7, 3.4, 6), hair)
    f.limb([(-3, y + 8, 5), (-5, y + 11, 5)], [1.8, .5], hair)
    f.limb([(1, y + 8.6, 5), (1.6, y + 12.4, 5)], [1.8, .5], hair)
    f.limb([(4, y + 8, 5), (7, y + 10.4, 5)], [1.6, .5], hair)
    f.part()
    f.ball((0, y - 4, 10), (7.4, 4.4, 6), hide)
    f.limb([(-6, y + 3.4, 12), (0, y + 2.6, 14), (6, y + 3.4, 12)], 1.7, dark)
    eyes(f, 3.6, y + 1.2, 13, 1.5, (255, 226, 90), .5)
    f.ball((0, y - 1, 15.4), (2.8, 2.6, 2.8), dark)
    f.ball((0, y - 5.4, 14.6), (5, 2.8 if a else 1.1, 1.8), Mat((56, 16, 20), rough=0))
    for s in LR:
        f.limb([(s * 3.8, y - 6.4, 15.6), (s * 4.4, y - 1.6, 16.6)], [1.5, .4], TOOTH)
    return f


def shade(a):
    f = Figure()

    def smoke(x, y, z):
        v = 1 + .5 * noise3(x / 4, y / 6, z / 6, 9)
        e = np.clip(y / 16, .35, 1)
        return np.stack([36 * v * e, 27 * v * e, 60 * v * e], -1)
    b = Mat((36, 27, 60), rough=.1, spec=.22, gloss=5, fn=smoke)
    for k, (x1, y1, x2, y2) in enumerate(((13, 53, 22, 42), (17, 39, 27, 35), (16, 27, 27, 21), (13, 17, 24, 8))):
        for s in LR:
            if a:
                pts = [(s * 4, 34 - k * 5, 0), (s * x1, y1 + 3, 5), (s * (x2 + 2), y1 + 7 - k, 10), (s * (x2 + 1), y1 + 1 - k, 14)]
            else:
                pts = [(s * 4, 34 - k * 5, 0), (s * x1, y1, 3), (s * x2, y1 - 3, 5), (s * x2, y2, 8)]
            f.limb(pts, [4, 2.8, 2, .5], b)
            hx, hy, hz = pts[-1]
            for q in (-1, 0, 1):
                f.limb([(hx, hy + 1, hz), (hx + q * 2.2, hy - 3.2, hz + 1)], [.9, .3], b)
    f.part()
    rag = [(-14, 7), (-12, 0), (-8, 6), (-5, -1), (-1, 6), (3, -1), (6, 6), (10, 0), (13, 7)]
    f.flat([(-5, 34, 1)] + [(x, y, 2) for x, y in rag] + [(5, 34, 1)], b, 6)
    f.limb([(0, 44, 2), (0, 33, 2), (0, 20, 2), (0, 11, 2)], [5, 7.4, 7.6, 9], b)
    f.part()
    y = 48
    f.ball((0, y, 5), (6.6, 7.6, 6.4), b)
    f.limb([(-3, y + 6, 4), (-6, y + 12, 3)], [2.4, .4], b)
    f.limb([(3, y + 6, 4), (6, y + 12, 3)], [2.4, .4], b)
    for s in LR:
        f.ball((s * 3, y + .8, 10.4), (2.3, 1.7, 1.4), glow(255, 250, 255), rot=s * 20)
    m = 4 if a else .9
    f.ball((0, y - 5 - (1.6 if a else 0), 10), (3.4, m, 1.6), glow(196, 92, 255))
    if a:
        for t in (-2, 0, 2):
            f.limb([(t, y - 2.6, 11.6), (t, y - 5.4, 11.8)], [.9, .3], b)
    return f


def icegoblin(a):
    f = Figure()
    skin = Mat((44, 172, 188), rough=.12, grain=2, spec=.12)
    dk = Mat((28, 118, 142), rough=.12)
    fur = Mat((206, 214, 222), rough=.4, grain=1.2)
    coat = Mat((74, 84, 138), rough=.22, grain=2)
    ice = Mat((190, 244, 255), spec=.9, gloss=10, rough=.05, glow=.3)
    for s in LR:
        f.limb([(s * 4, 18, 0), (s * 6, 10, 3), (s * 6, 4, 0)], [4, 3.2, 2.6], dk)
        f.ball((s * 7, 2.4, 3.4), (4, 2.6, 5.4), LEATHER)
        f.ball((s * 6.4, 5.4, 1), (3.6, 1.6, 3.6), fur)
    f.part()
    f.ball((0, 24, 0), (9, 10, 6.4), coat)
    f.flat([(-8.6, 20, 5), (-10, 11, 5), (-5, 14, 6), (0, 10.5, 6), (5, 14, 6), (10, 11, 5), (8.6, 20, 5)], coat, 2)
    f.limb([(-8.6, 20, 4), (0, 18.6, 7.4), (8.6, 20, 4)], 1.4, LEATHER)
    f.ball((0, 18.8, 8.4), (1.9, 1.9, 1), GOLD)
    f.limb([(-7, 33, 1), (0, 29.6, 7), (7, 33, 1)], 2.7, fur)
    f.part()
    f.limb([(-8.6, 31, 0), (-15, 24, 3), (-13, 16, 9)], [3.4, 2.7, 2.1], skin)
    f.ball((-13, 14.6, 9.6), 2.7, skin)
    claws(f, -13, 13.6, 10.6, -1, 3, .9)
    f.part()
    if a:
        f.limb([(8.6, 31, 0), (16.5, 34, 6), (15, 43, 12)], [3.4, 2.7, 2.1], skin)
        hx, hy, hz, tx, ty = 15, 44.6, 13, 2, 61
    else:
        f.limb([(8.6, 31, 0), (15.6, 24, 4), (16, 21, 11)], [3.4, 2.7, 2.1], skin)
        hx, hy, hz, tx, ty = 16, 20.6, 12, 22.5, 44
    d = np.array((tx - hx, ty - hy)) / np.hypot(tx - hx, ty - hy)
    n = np.array((-d[1], d[0]))
    p = lambda u, v, z: (hx + d[0] * u + n[0] * v, hy + d[1] * u + n[1] * v, hz + z)
    f.part()
    f.flat([p(2, 2.4, 0), p(8, 3.4, 0), p(12, 1.8, 0), p(17, 2.2, 0), p(24, 0, 0), p(14, -2.4, 0), p(8, -2, 0), p(2, -2.6, 0)], ice, 2)
    f.limb([p(1.6, -4, .5), p(1.6, 4, .5)], 1, IRON)
    f.ball((hx, hy, hz + 1), 2.7, skin)
    f.part()
    y = 41
    for s in LR:
        f.flat([(s * 5, y + 3, 2), (s * 19, y + 8, -1), (s * 14, y, 0), (s * 6, y - 4, 2)], skin, 2)
        f.flat([(s * 7, y + 1.6, 2.6), (s * 15.6, y + 6, .4), (s * 12, y + .6, 1)], Mat((206, 142, 168), rough=0), 1.4)
    f.part()
    f.ball((0, y, 3), (8.4, 7.6, 7), skin)
    f.ball((0, y - 4, 6), (6, 4.2, 5.6), skin)
    f.part()
    f.ball((0, y + 5.4, 1.6), (8, 4.4, 7), coat)
    f.limb([(-8, y + 3.6, 4), (0, y + 4.2, 9), (8, y + 3.6, 4)], 1.8, fur)
    f.limb([(0, y + 9, 1), (3, y + 13, 0), (7, y + 13, 1)], [3, 2, 1], coat)
    f.ball((8, y + 12, 1.6), 2, fur)
    f.part()
    f.limb([(0, y + 1, 9.6), (0, y - 2, 14), (0, y - 4, 14.6)], [1.4, 1.8, 1.1], dk)
    for s in LR:
        f.ball((s * 3.7, y + .8, 9), (2.4, 1.8, 1.6), glow(255, 240, 120), rot=s * 18)
        f.ball((s * 3.4, y + .6, 10.6), .8, glow(20, 20, 40))
    f.ball((0, y - 5.4, 11), (4.6, 2.6 if a else 1.1, 1.6), Mat((40, 20, 48), rough=0))
    for t in (-3, -1, 1, 3):
        f.limb([(t, y - 4.4, 12.4), (t, y - 6, 12.6)], [.8, .3], TOOTH)
    return f


def insectwing(f, pts, s, mat, z, bulge=3.0):
    f.flat([(s * x, y, z) for x, y in pts], mat, bulge)


def icelice(a):
    f = Figure()
    ice = Mat((150, 222, 240), spec=.5, gloss=12, rough=.10, grain=2)
    body = Mat((92, 160, 204), spec=.4, rough=.18, grain=1.6)
    dk = Mat((52, 84, 142), rough=.14, spec=.3)

    def veins(x, y, z):
        v = (np.abs(np.sin(np.arctan2(np.abs(x) - 3, y - 28) * 9)) < .16) | (np.abs(np.hypot(np.abs(x) - 3, y - 28) - 17) < .7)
        return np.where(v[:, None], (74, 128, 190), (166, 230, 244))
    wm = Mat((166, 230, 244), spec=.35, gloss=8, rough=.08, fn=veins)
    up = 3 if a else 0
    for s in LR:
        insectwing(f, [(3, 31 + up), (12, 47 + up * 2), (23, 57), (29, 54), (27, 41), (18, 31), (5, 26 + up)], s, wm, -5)
        f.part()
        insectwing(f, [(3, 26 + up), (14, 29), (24, 25), (25, 15), (18, 8), (9, 13), (3, 20 + up)], s, wm, -3)
        f.part()
        for k, (x1, y1, x2, y2) in enumerate(((12, 19, 14, 6), (9, 12, 10, 1), (14, 27, 19, 17))):
            f.limb([(s * 4, 22 - k + up, 3), (s * x1, y1 + (8 if a and k == 2 else 0), 8), (s * (x2 - (3 if a else 0)), y2 + (22 if a and k == 2 else 0), 9 + (6 if a else 0))],
                   [1.5, 1.2, .5], dk)
    f.part()
    f.limb([(0, 23 + up, 1), (0, 14 + up, 3), (0, 6 + up, 4)], [5.6, 5.4, 1.4], Mat(body.rgb, .4, 18, .1, 2, fn=lambda x, y, z: 1 - .4 * (np.sin(y * 1.9) > .45)))
    f.part()
    f.ball((0, 28 + up, 3), (6.4, 6, 5.6), Mat((214, 230, 240), rough=.4, grain=1.2))
    f.part()
    f.ball((0, 36 + up, 5), (5.6, 5.2, 5.2), ice)
    for s in LR:
        f.limb([(s * 2, 40 + up, 5), (s * 5, 47 + up, 5), (s * 10, 51 + up, 6)], [.9, .7, .6], dk)
        f.ball((s * 10, 51 + up, 6), 1.2, dk)
        f.ball((s * 3.6, 37 + up, 8.4), (2.5, 2.9, 2.2), Mat((232, 64, 92), spec=.9, gloss=14, rough=0, glow=.4))
        o = 2 if a else 0
        f.limb([(s * 1.6, 32 + up, 9), (s * (3.4 + o), 29 + up, 11), (s * (1 + o * .6), 26.6 + up, 12)], [1.1, 1, .3], TOOTH)
    return f


def icemosq(a):
    f = Figure()
    dk = Mat((58, 92, 142), rough=.16, spec=.3)
    body = Mat((106, 178, 210), rough=.18, spec=.35)

    def veins(x, y, z):
        v = np.abs(np.sin(np.arctan2(np.abs(x) - 2, y - 28) * 11)) < .18
        return np.where(v[:, None], (96, 150, 200), (196, 236, 246))
    wm = Mat((196, 236, 246), spec=.35, gloss=8, rough=.05, fn=veins)
    y = 33 if not a else 34
    for s in LR:
        if a:
            insectwing(f, [(2, y), (9, y + 14), (19, y + 24), (25, y + 25), (26, y + 19), (18, y + 6), (4, y - 3)], s, wm, -5, 2.4)
        else:
            insectwing(f, [(2, y), (13, y + 8), (24, y + 18), (30, y + 18), (30, y + 12), (20, y + 2), (4, y - 3)], s, wm, -5, 2.4)
        f.part()
        for k, (x1, y1, x2, y2) in enumerate(((13, 36, 24, 14), (15, 28, 20, 3), (9, 24, 10, 0))):
            f.limb([(s * 3, y - 4 - k, 1), (s * x1, y1, 4 + 2 * k), (s * (x2 - 3), (y1 + y2) / 2, 5 + 2 * k), (s * x2, y2, 6 + 2 * k)],
                   [1.3, 1.1, .8, .5], dk)
            f.ball((s * x1, y1, 4 + 2 * k), 1.3, body)
    f.part()
    f.limb([(0, y - 5, -2), (-1, y - 13, 0), (1, y - 22, 5)], [4.6, 4.4, 1.6],
           Mat((106, 178, 210), .3, 18, .1, 2, fn=lambda x, yy, z: np.where((np.sin(yy * 1.7) > .1)[:, None], (106, 178, 210), (52, 78, 132))))
    f.part()
    f.ball((0, y - 1, 2), (6.4, 6.6, 6), body)
    f.ball((0, y + 1, 4), (4.6, 4.4, 4.6), Mat((206, 224, 238), rough=.4, grain=1.1))
    f.part()
    hy = y - 4 if not a else y - 2
    f.ball((0, hy, 9), (5, 4.6, 4.4), dk)
    for s in LR:
        f.ball((s * 3.2, hy + 1, 11.4), (2.9, 3, 2.4), Mat((236, 74, 60), spec=.9, gloss=14, rough=0, glow=.4))
        f.limb([(s * 1.4, hy + 4, 11), (s * 5, hy + 9, 13), (s * 9, hy + 10, 14)], [.7, .5, .4], dk)
        f.limb([(s * 1.4, hy - 3, 12), (s * 3, hy - 8, 15)], [.8, .4], dk)
    f.limb([(0, hy - 2, 12), (0, hy - 9, 17), (0 if not a else 1, hy - (17 if not a else 20), 21)], [1.3, .9, .4],
           Mat((236, 236, 220), rough=0, spec=.4, glow=.3))
    if a:
        f.ball((1, hy - 21, 21), 1.2, glow(220, 30, 40))
    return f


MONSTERS = {'RAT': rat, 'SLIME': slime, 'SKELETON': skeleton, 'SPIDER': spider, 'IMP': imp, 'GOLEM': golem, 'BAT': bat,
            'BEETLE': beetle, 'ZOMBIE': zombie, 'FUNGOID': fungoid, 'SERPENT': serpent, 'WRAITH': wraith,
            'GARGOYLE': gargoyle, 'DEMON': demon, 'TROLL': troll, 'SHADE': shade, 'ICEGOBLIN': icegoblin,
            'ICELICE': icelice, 'ICEMOSQ': icemosq}


# ======================================================================= items
def blade(f, x0, x1, y, w, tip=5, mat=STEEL, z=0):
    f.flat([(x0, y - w, z), (x1 - tip, y - w * .85, z), (x1, y, z), (x1 - tip, y + w * .85, z), (x0, y + w, z)], mat, w)
    f.limb([(x0, y, z - .2), (x1 - tip - 2, y, z - .2)], .45, IRON)


def dagger():
    f = Figure()
    blade(f, -5, 18, 5, 3.2, 8)
    f.part()
    f.limb([(-17, 5, 0), (-7, 5, 0)], 2, Mat((116, 58, 40), rough=0, fn=lambda x, y, z: 1 - .4 * (np.sin(x * 2.4) > .3)))
    f.ball((-18, 5, 0), 2.7, GOLD)
    f.limb([(-6, .6, 1), (-6, 9.4, 1)], [1.6, 1.6], GOLD)
    return f


def sword():
    f = Figure()
    blade(f, -10, 23.5, 6, 3.4, 6)
    f.part()
    f.limb([(-21, 6, 0), (-11, 6, 0)], 2, Mat((70, 62, 120), rough=0, fn=lambda x, y, z: 1 - .4 * (np.sin(x * 2.4) > .3)))
    f.ball((-21.4, 6, 0), 2.8, GOLD)
    f.limb([(-10.6, 0, 1), (-9.4, 6, 1), (-10.6, 12, 1)], [1.5, 1.9, 1.5], GOLD)
    return f


def axe():
    f = Figure()
    f.limb([(-23, 4, 0), (0, 5, 0), (19, 6.4, 0)], 1.9, WOOD)
    f.limb([(-22, 4, .6), (-15, 4.3, .6)], 2.1, LEATHER)
    f.part()
    f.flat([(9, 8, 1), (12, 8, 1), (13, 10, 1), (21, 16.5, 1), (24, 6, 1), (21.6, 0, 1), (13, 3, 1), (9, 4, 1)], IRON, 2)
    f.flat([(19.6, 15.6, 1.6), (21, 16.5, 1.6), (24, 6, 1.6), (21.6, 0, 1.6), (20, .8, 1.6), (21.4, 6.4, 1.6)], STEEL, 1.5)
    f.limb([(11, 2.6, 2), (11, 9.4, 2)], 1.6, IRON)
    return f


def mace():
    f = Figure()
    f.limb([(-23, 5, 0), (12, 7, 0)], 1.9, DARKWOOD)
    f.limb([(-22, 5, .5), (-14, 5.5, .5)], 2.2, LEATHER)
    f.part()
    for k in range(8):
        t = k * np.pi / 4
        f.limb([(16 + 5 * np.cos(t), 8 + 5 * np.sin(t), 1), (16 + 8 * np.cos(t), 8 + 8 * np.sin(t), 1)], [1.7, .4], STEEL)
    f.ball((16, 8, 0), 6, IRON)
    f.ball((14.6, 9.6, 6), 1.5, STEEL)
    f.ball((18, 6, 5.4), 1.4, STEEL)
    return f


def staff():
    f = Figure()
    f.limb([(-23, 3, 0), (-8, 4, 0), (6, 3.6, 0), (14, 5, 0)], [1.5, 1.8, 1.8, 2.1], WOOD)
    f.limb([(12, 4.4, 0), (17, 1.8, 1), (22, 3, 1), (22, 6, 1)], [1.9, 1.5, 1.2, .8], WOOD)
    f.limb([(12, 5.4, 0), (15, 11, 1), (20, 11.4, 1), (22, 9, 1)], [1.9, 1.5, 1.2, .8], WOOD)
    f.part()
    f.ball((18, 6.6, 1), 3.4, Mat((90, 206, 240), spec=.9, gloss=10, rough=0, glow=.5))
    f.ball((17, 8, 4), 1, glow(240, 255, 255))
    return f


def bow():
    f = Figure()
    f.limb([(-22, 2, 0), (22, 2, 0)], .55, Mat((236, 228, 200), rough=0, glow=.3))
    f.part()
    f.limb([(-23, 2, 0), (-17, 7, 0), (-7, 11, 0), (0, 10.4, 0), (7, 11, 0), (17, 7, 0), (23, 2, 0)], [.8, 1.4, 1.9, 2, 1.9, 1.4, .8], WOOD)
    f.limb([(-4, 10.6, .5), (4, 10.6, .5)], 2.3, LEATHER)
    return f


def torch():
    f = Figure()
    f.limb([(-22, 3, 0), (6, 6, 0)], [1.6, 2.3], WOOD)
    f.part()
    f.limb([(6, 6, 0), (13, 7, 0)], [3.2, 3.8], Mat((86, 70, 60), rough=.4, grain=1.2))
    f.limb([(7, 3, 2), (8, 9.4, 2)], .7, IRON)
    f.part()
    f.limb([(12, 8, 1), (18, 11, 1), (20, 18, 1), (17, 24, 1)], [5, 5, 3, .4], glow(236, 84, 20))
    f.limb([(13, 8, 5), (17, 10.6, 5), (18, 16, 5)], [3.4, 3.4, .5], glow(255, 178, 40))
    f.limb([(14, 8, 8), (16.4, 10, 8)], [2, 1.3], glow(255, 246, 170))
    return f


def apple():
    f = Figure()
    red = Mat((204, 36, 34), spec=.9, gloss=16, rough=.10, grain=3)
    f.ball((-4, 9, 0), (8, 8.8, 8), red)
    f.ball((4, 9, 0), (8, 8.8, 8), red)
    f.part()
    f.limb([(0, 15, 1), (.6, 18, 1), (2.6, 21.6, 1)], [1.2, 1, .8], DARKWOOD)
    f.flat([(2, 18, 2), (5, 22, 2), (11, 22.4, 2), (9, 18.4, 2)], Mat((92, 176, 62), rough=.1), 1.5)
    return f


def bread():
    f = Figure()

    def crust(x, y, z):
        m = np.abs(((x + y * .5) % 9) - 4.5) < 1.2
        return np.where((m & (y > 8))[:, None], (240, 208, 142), (196, 124, 56))
    f.ball((0, 6.6, 0), (22, 9, 9), Mat((196, 124, 56), rough=.16, grain=2, spec=.12, fn=crust), p=2.4)
    return f


def water():
    f = Figure()
    hide = Mat((150, 98, 56), rough=.2, grain=3, spec=.2)
    f.ball((2, 7, 0), (19, 8.4, 9), hide, rot=-4)
    f.limb([(-12, 10, 0), (-19, 14, 0)], [5, 2.6], hide)
    f.part()
    f.limb([(-18.6, 13.6, 1), (-21, 15.4, 1)], 2.7, BONE)
    f.limb([(-17, 13, 3), (-4, 17.6, 4), (12, 14.6, 4), (20, 8, 2)], .8, DARKWOOD)
    f.limb([(-16, 9, 6), (0, 6.4, 9.4), (18, 6, 5)], .55, DARKWOOD)
    f.ball((8, 5, 8.6), (2.4, 2.4, .8), Mat((90, 160, 214), rough=0, spec=.4))
    return f


def key(mat, sk=False):
    f = Figure()
    if sk:
        f.limb([(-6, 7, 0), (22, 7, 0)], 1.7, mat)
    else:
        t = np.linspace(0, 2 * np.pi, 17)
        f.limb([(-14 + 6.6 * np.cos(u), 8 + 6.6 * np.sin(u), 0) for u in t], 2.1, mat)
        f.limb([(-7, 8, 0), (22, 8, 0)], 1.9, mat)
        f.ball((-6, 8, .4), 2.8, mat)
    y = 7 if sk else 8
    for x in (13, 19.4):
        f.flat([(x - 1.9, y, .6), (x + 1.9, y, .6), (x + 1.9, .2, .6), (x - 1.9, .2, .6)], mat, 1)
    if sk:
        f.part()
        skull(f, -13, 9.6, 2, 1.15, eye=(255, 60, 40))
    return f


def ironkey():
    return key(Mat((150, 156, 172), spec=.6, gloss=10, rough=.08))


def goldkey():
    return key(GOLD)


def skullkey():
    return key(BONE, True)


def dragonkey():
    red = Mat((196, 40, 44), spec=.5, gloss=10, rough=.1)
    dark = Mat((92, 24, 52), spec=.3, rough=.1)
    f = Figure()
    f.limb([(-6, 7, 0), (22, 7, 0)], 1.9, red)
    for x in (13, 19.4):
        f.flat([(x - 1.9, 7, .6), (x + 1.9, 7, .6), (x + 1.9, .2, .6), (x - 1.9, .2, .6)], red, 1)
    f.part()                                                # a dragon's head, looking left
    f.limb([(-9, 13, -1), (-4, 18, -1), (2, 20.5, -1)], [2, 1.4, .5], GOLD)
    f.limb([(-6, 10, -1), (-1, 13, -1), (4, 13.6, -1)], [1.8, 1.2, .5], GOLD)
    f.ball((-10, 9.6, 0), (6, 5.4, 5), red)
    f.limb([(-13, 9.4, 1), (-21, 8, 1)], [3.6, 2.6], red)
    f.limb([(-12, 5, 1), (-19, 3.4, 1)], [2.2, 1.3], dark)
    f.ball((-22, 9.8, 2.6), .9, dark)
    f.ball((-12.6, 11.4, 5), 1.5, glow(255, 220, 60))
    return f


def sling():
    leather = Mat((150, 98, 56), rough=.2, spec=.2)
    stone = Mat((150, 152, 160), rough=.35, grain=3, spec=.2)
    f = Figure()
    f.limb([(-20, 2, 0), (-15, 9, 0), (-8, 11, 0), (-3, 7, 0)], [.9, 1, 1, 1.4], leather)
    f.limb([(20, 3, 0), (16, 11, 0), (9, 12, 0), (3, 7, 0)], [.9, 1, 1, 1.4], leather)
    f.limb([(-22, 1.6, 0), (-19, 3, 0)], 1.8, leather)
    f.ball((0, 4.6, 0), (7, 4, 5), leather)
    f.part()
    f.ball((0, 7.4, 2), (4.6, 4.2, 4), stone)
    f.part()
    f.ball((11, 2.4, 5), (3, 2.4, 2.6), stone)
    f.ball((-12, 2, 5), (2.6, 2, 2.4), stone)
    return f


def wand():
    f = Figure()
    f.limb([(-20, 3, 0), (10, 10, 0)], [1.5, 1.9], DARKWOOD)
    f.limb([(-21, 2.8, 0), (-16, 4, 0)], 2.3, GOLD)
    f.limb([(7, 9.3, 0), (11, 10.2, 0)], 2.7, GOLD)
    f.part()
    f.ball((15, 11.4, 0), (4.6, 4.6, 4.6), glow(96, 170, 255))
    f.ball((13.8, 13, 3.6), 1.4, glow(235, 248, 255))
    return f


def vial(rgb):
    f = Figure()
    glass = Mat((186, 214, 226), spec=.9, gloss=14, rough=0, glow=.15)
    f.ball((0, 9, 0), (10, 9.4, 9), glass)
    f.limb([(0, 16, 0), (0, 23, 0)], [4, 3.2], glass)
    f.limb([(-3, 23, 0), (3, 23, 0)], 1.4, glass)
    f.part()

    def level(x, y, z):
        return np.where((y > 11.6)[:, None], np.array(rgb) * .4 + (150, 160, 170), np.array(rgb, float))
    f.ball((0, 8.6, 1.5), (8.4, 7.9, 8.4), Mat(rgb, spec=.9, gloss=22, rough=.06, glow=.3, fn=level))
    f.ball((3, 7, 9), 1.1, glow(*[min(255, v + 110) for v in rgb]))
    f.ball((-1, 4.6, 9), .8, glow(*[min(255, v + 110) for v in rgb]))
    f.part()
    f.limb([(0, 24, 0), (0, 27, 0)], 2.6, Mat((176, 126, 76), rough=.2))
    return f


def shirt(mat, trim, extra=None):
    f = Figure()
    for s in LR:
        f.flat([(s * 8, 25, -1), (s * 14, 24, -1), (s * 23, 15, -1), (s * 17, 10, -1), (s * 10, 16, -1)], mat, 4)
        f.limb([(s * 22.4, 15.4, 0), (s * 17, 10.4, 0)], 1.2, trim)
    f.part()
    f.flat([(-13, 24, 0), (-5, 26, 0), (0, 22, 0), (5, 26, 0), (13, 24, 0), (11, 12, 0), (13, .4, 0), (-13, .4, 0), (-11, 12, 0)], mat, 6)
    f.limb([(-5, 26, 1), (0, 21.6, 2), (5, 26, 1)], 1.3, trim)
    f.limb([(-12.4, 1.4, 1), (12.4, 1.4, 1)], 1.3, trim)
    if extra:
        extra(f)
    return f


def leather():
    def lace(f):
        f.limb([(-11.6, 9, 2), (11.6, 9, 2)], 1.6, DARKWOOD)
        f.ball((0, 9, 4), (2.6, 2.4, 1), GOLD)
        for y in (13, 16, 19):
            f.limb([(-2.4, y, 3), (2.4, y + 1.6, 3)], .6, Mat((226, 190, 130), rough=0, glow=.3))
    return shirt(Mat((150, 92, 48), rough=.2, grain=3, spec=.12), DARKWOOD, lace)


def chainmail():
    def rings(x, y, z):
        return .78 + .42 * (np.sin(x * 2.1 + np.floor(y / 2) * 1.57) * np.sin(y * 3.14 / 2 + .4) > -.1)
    return shirt(Mat((166, 172, 186), spec=.4, gloss=9, rough=.04, fn=rings), GOLD)


def heartstone():
    f = Figure()
    c = [np.array(v, float) for v in ((255, 120, 150), (222, 34, 70), (150, 12, 54), (255, 186, 200))]
    m = [Mat(v, spec=.5, rough=0, glow=.5) for v in c]
    T = [(-13, 20), (-7, 26), (0, 22), (7, 26), (13, 20), (0, 2)]
    A, B, C, D, E, Z = [(x, y, 0) for x, y in T]
    M1, M2 = (-6, 18, 6), (6, 18, 6)
    for t, k in (((A, B, M1), 3), ((B, C, M1), 0), ((C, D, M2), 0), ((D, E, M2), 1), ((A, M1, Z), 0), ((M1, C, M2, Z), 1), ((M2, E, Z), 2)):
        f.flat([(x, y, 3 if k else 3.1) for x, y, _ in t], m[k])
    f.ball((-7, 22, 6), 1.5, glow(255, 246, 240))
    for x, y in ((-18, 12), (17, 27), (18, 9), (-15, 28)):
        f.limb([(x - 2, y, 0), (x + 2, y, 0)], .5, glow(255, 170, 180))
        f.limb([(x, y - 2, 0), (x, y + 2, 0)], .5, glow(255, 170, 180))
    return f


PLANK = Mat((146, 88, 42), rough=.2, grain=2.4, fn=lambda x, y, z: 1 - .34 * ((y % 5.2) < .7))


def chest_front(f):
    f.ball((0, 8.6, 0), (22, 9, 9), PLANK, p=14)
    f.part()
    for x in (-19.4, 19.4):
        f.ball((x, 8.6, 1), (2.6, 9.2, 9), IRON, p=10)
        for y in (3, 8.6, 14):
            f.ball((x, y, 10), .9, STEEL)
    f.ball((0, 1.4, 1), (22, 1.5, 9), IRON, p=10)


def chest():
    f = Figure()
    chest_front(f)
    f.part()
    f.ball((0, 18, -2), (22.6, 11, 11), PLANK, p=2.8)
    f.part()
    for x in (-19.6, 19.6):
        f.ball((x, 18, 0), (2.7, 11.4, 11), IRON, p=3)
        f.ball((x, 23, 10), .9, STEEL)
    f.ball((0, 17.6, 2), (22.6, 1.6, 9.6), IRON, p=10)
    f.part()
    f.ball((0, 15.6, 9), (4, 4.6, 3.4), GOLD, p=4)
    f.ball((0, 16.4, 12), (1.3, 1.3, 1), BLACK)
    f.limb([(0, 16, 12.4), (0, 13.6, 12.4)], .7, BLACK)
    return f


def openchest():
    f = Figure()
    f.ball((0, 24, -8), (22.6, 7.6, 4), PLANK, p=4)
    f.ball((0, 23, -5), (19, 5.6, 2), Mat((58, 34, 24), rough=.1), p=5)
    for x in (-19.6, 19.6):
        f.ball((x, 24, -7), (2.7, 7.8, 5), IRON, p=4)
    f.part()
    f.ball((0, 17.6, -3), (19.6, 2.6, 4), Mat((40, 24, 20), rough=0), p=4)
    chest_front(f)
    f.part()
    f.ball((0, 17, 2), (22.4, 1.3, 8), IRON, p=10)
    f.part()
    f.ball((0, 14, 9), (3.4, 3, 2), GOLD, p=4)
    return f


def lifescroll():
    f = Figure()
    paper = Mat((240, 222, 170), rough=.10, grain=3)

    def ink(x, y, z):
        m = (np.sin(y * 1.75 + .6) > .55) & (np.abs(x) < 9.5) & (noise3(x / 1.3, np.floor(y / 3.6), z * 0, 4) > -.45)
        red = np.hypot(x - 5, y - 9.5) < 2.6
        c = np.where(m[:, None], (120, 84, 60), (240, 222, 170))
        return np.where(red[:, None], (214, 40, 40), c)
    f.flat([(-12, 4, 0), (12, 4, 0), (12, 26, 0), (-12, 26, 0)], Mat((240, 222, 170), rough=.06, fn=ink))
    f.part()
    for y in (3.4, 26.6):
        f.limb([(-13, y, 2), (13, y, 2)], 2.9, paper)
        for s in LR:
            f.limb([(s * 14, y, 2), (s * 17, y, 2)], 1.6, GOLD)
            f.ball((s * 17.6, y, 2), 2.2, GOLD)
    return f


ITEMS = {'DAGGER': dagger, 'SWORD': sword, 'AXE': axe, 'MACE': mace, 'STAFF': staff, 'BOW': bow, 'TORCH': torch,
         'APPLE': apple, 'BREAD': bread, 'WATER': water, 'IRONKEY': ironkey, 'GOLDKEY': goldkey, 'SKULLKEY': skullkey,
         'REDPOTION': lambda: vial((214, 34, 40)), 'BLUEPOTION': lambda: vial((52, 104, 232)), 'LEATHER': leather,
         'CHAINMAIL': chainmail, 'HEARTSTONE': heartstone, 'CHEST': chest, 'OPENCHEST': openchest, 'LIFESCROLL': lifescroll,
         'DRAGONKEY': dragonkey, 'SLING': sling, 'WAND': wand}
