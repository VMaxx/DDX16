#!/usr/bin/env python3
"""DarkDelve 64 data generator.

Generates 64tass include files for the C64 engine:
  gen/geom.asm     - perspective view features, masks, textures, backgrounds,
                     wall decorations, minimap tiles, address tables
  gen/monsters.asm - monster tables; gen/ddmonX.prg - one picture file per monster
  gen/levels.asm   - level constants, triggers, inscriptions
  gen/ddlevN.prg   - one file per level: map, objects, monsters
  gen/glyphs.asm   - custom characters (runes, bar graphs)
  gen/fastcode.asm - unrolled clear / copy routines

All art, levels and text here are original to DarkDelve 64.
"""
import os
import re
import sys
from collections import deque

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..', 'gen')
os.makedirs(OUT, exist_ok=True)


def asm_bytes(data, per=16, indent='        '):
    out = []
    for k in range(0, len(data), per):
        out.append(indent + '.byte ' + ','.join('$%02x' % b for b in data[k:k + per]))
    return '\n'.join(out)


# ---------------------------------------------------------------------------
# Cell types (must match engine constants)
T_FLOOR, T_WALL, T_DOORC, T_DOORO, T_LOCKED, T_STDN, T_STUP, T_PIT, T_PLATE, \
    T_SWITCH, T_TELE, T_FOUNT, T_SHRINE, T_FAKE, T_GATEC, T_WRIT = range(16)
F_GATE = 0x10
SOLID = {T_WALL, T_DOORC, T_LOCKED, T_STDN, T_STUP, T_SWITCH, T_FOUNT, T_SHRINE,
         T_FAKE, T_GATEC, T_WRIT}

# ---------------------------------------------------------------------------
# View geometry. Viewport = 24x16 cells = 192x128 hires = 96x128 MC pixels.
VW, VH = 24, 16
F = 64.0
CX, CY = 96.0, 64.0

P_FLOOR, P_PIT, P_PLATE, P_SIDE, P_FRONT, P_DOOR, P_DECO, P_SARCH, P_STEPD, P_STEPU = range(10)


def cov_front(i, d, hx, hy, xa=-0.5, xb=0.5, ya=-0.5, yb=0.5):
    z = d - 0.5
    if z <= 0:
        return False
    x = (hx - CX) * z / F
    y = (CY - hy) * z / F
    return (i + xa) <= x < (i + xb) and ya <= y < yb


def cov_side(i, d, hx, hy):
    if i == 0:
        return False
    xp = i + 0.5 if i < 0 else i - 0.5
    dx = hx - CX
    if dx == 0 or (dx < 0) != (xp < 0):
        return False
    z = F * xp / dx
    if not (max(d - 0.5, 0.001) <= z < d + 0.5):
        return False
    y = (CY - hy) * z / F
    return -0.5 <= y < 0.5


def cov_side_r(i, d, hx, hy, ua, ub, ya, yb):
    """Part of a side face: depth fraction ua..ub of the square, height ya..yb."""
    if i == 0:
        return False
    xp = i + 0.5 if i < 0 else i - 0.5
    dx = hx - CX
    if dx == 0 or (dx < 0) != (xp < 0):
        return False
    z = F * xp / dx
    if not (max(d - 0.5 + ua, 0.001) <= z < d - 0.5 + ub):
        return False
    y = (CY - hy) * z / F
    return ya <= y < yb


# stairway opening and step regions (front faces: x range; side faces: depth range)
ARCH_X = (-0.36, 0.36)
ARCH_U = (0.16, 0.84)
ARCH_Y = (-0.5, 0.40)
STEPD_Y = (-0.5, -0.20)
STEPU_Y = (-0.5, 0.26)


def cov_floor(i, d, hx, hy, ins=0.5):
    dy = hy - CY
    if dy <= 0:
        return False
    z = F * 0.5 / dy
    if not (d - ins <= z < d + ins):
        return False
    x = (hx - CX) * z / F
    return (i - ins) <= x < (i + ins)


def coverage(fn):
    grid = []
    for py in range(128):
        hy = py + 0.5
        row = []
        for px in range(96):
            hx = 2 * px + 1.0
            row.append(fn(hx, hy))
        grid.append(row)
    return grid


masks = {}          # 8-byte tuple -> index (1..)
mask_list = [None]  # index 0 unused


def mask_index(m):
    if m not in masks:
        masks[m] = len(mask_list)
        mask_list.append(m)
    return masks[m]


def cell_mask(grid, cx, cy):
    out = []
    for line in range(8):
        b = 0
        for p in range(4):
            if grid[cy * 8 + line][cx * 4 + p]:
                b |= 3 << (6 - 2 * p)
        out.append(b)
    return tuple(out)


def encode_feature(grid):
    rows = []
    for cy in range(VH):
        cells = [cell_mask(grid, cx, cy) for cx in range(VW)]
        used = [cx for cx in range(VW) if any(cells[cx])]
        if not used:
            rows.append(None)
            continue
        x0, x1 = used[0], used[-1]
        codes = []
        for cx in range(x0, x1 + 1):
            m = cells[cx]
            if all(b == 0xff for b in m):
                codes.append(0)
            else:
                n = mask_index(m)
                if n <= 254:
                    codes.append(n)
                else:
                    assert n - 255 <= 255, 'too many masks'
                    codes.extend([255, n - 255])
        rows.append((x0, x1 - x0 + 1, codes))
    ys = [k for k, r in enumerate(rows) if r is not None]
    if not ys:
        return None
    y0, y1 = ys[0], ys[-1]
    data = [y0, y1 - y0 + 1]
    for y in range(y0, y1 + 1):
        r = rows[y]
        if r is None:          # gap row: encode an empty-mask cell
            data += [0, 1]
            n = mask_index((0,) * 8)
            data += [n] if n <= 254 else [255, n - 255]
        else:
            data += [r[0], r[1]] + r[2]
    return data


features = []   # (part, vidx, d, data)


feat_pix = []   # set of covered MC pixels per feature
feat_sq = []    # (i, d) per feature


def pixset(g):
    return frozenset((x, y) for y in range(128) for x in range(96) if g[y][x])


def add_feature(part, i, d, fn):
    g = coverage(fn)
    data = encode_feature(g)
    if data is None:
        return
    features.append((part, d * 11 + (i + 5), d, data))
    feat_pix.append(pixset(g))
    feat_sq.append((i, d))


order_i = []
for k in range(5, 0, -1):
    order_i += [-k, k]
order_i.append(0)

for d in (3, 2, 1, 0):
    for i in order_i:
        add_feature(P_FLOOR, i, d, lambda hx, hy, i=i, d=d: cov_floor(i, d, hx, hy, 0.5))
        add_feature(P_PIT, i, d, lambda hx, hy, i=i, d=d: cov_floor(i, d, hx, hy, 0.36))
        add_feature(P_PLATE, i, d, lambda hx, hy, i=i, d=d: cov_floor(i, d, hx, hy, 0.26))
    for i in order_i:
        if i != 0:
            add_feature(P_SIDE, i, d, lambda hx, hy, i=i, d=d: cov_side(i, d, hx, hy))
            if abs(i) <= 2:
                for part, (ya, yb) in ((P_SARCH, ARCH_Y), (P_STEPD, STEPD_Y), (P_STEPU, STEPU_Y)):
                    add_feature(part, i, d, lambda hx, hy, i=i, d=d, ya=ya, yb=yb:
                                cov_side_r(i, d, hx, hy, ARCH_U[0], ARCH_U[1], ya, yb))
        if d >= 1:
            add_feature(P_FRONT, i, d, lambda hx, hy, i=i, d=d: cov_front(i, d, hx, hy))
            add_feature(P_DOOR, i, d, lambda hx, hy, i=i, d=d:
                        cov_front(i, d, hx, hy, -0.36, 0.36, -0.5, 0.40))
            if abs(i) <= 2:
                for part, (ya, yb) in ((P_STEPD, STEPD_Y), (P_STEPU, STEPU_Y)):
                    add_feature(part, i, d, lambda hx, hy, i=i, d=d, ya=ya, yb=yb:
                                cov_front(i, d, hx, hy, ARCH_X[0], ARCH_X[1], ya, yb))
            if i == 0:
                features.append((P_DECO, d * 11 + 5, d, None))
                feat_pix.append(pixset(coverage(lambda hx, hy, d=d: cov_front(0, d, hx, hy))))
                feat_sq.append((0, d))

# Occlusion: a solid square b hides feature f if f's pixels lie inside b's
# footprint (front + side face) and b is in front of f.
footprint = {}
for d in range(4):
    for i in range(-5, 6):
        fp = set(pixset(coverage(lambda hx, hy, i=i, d=d: cov_side(i, d, hx, hy))))
        if d >= 1:
            fp |= pixset(coverage(lambda hx, hy, i=i, d=d: cov_front(i, d, hx, hy)))
        footprint[(i, d)] = fp
blockers = []
for (fi, fd), pix in zip(feat_sq, feat_pix):
    cands = []
    for (bi, bd), fp in footprint.items():
        if (bi, bd) == (fi, fd) or not fp:
            continue
        if not (bd < fd or (bd == fd and abs(bi) < abs(fi))):
            continue
        if pix <= fp:
            cands.append((bd, abs(bi), bd * 11 + bi + 5))
    cands.sort()
    blockers.append([c[2] for c in cands[:4]])
print('features with blockers:', sum(1 for b in blockers if b), 'of', len(blockers))

# ---------------------------------------------------------------------------
# Textures: kinds x 4 shades, each 2 cells (8 MC px) x 8 lines = 16 bytes.
K_WALLF, K_WALLS, K_DOOR, K_GATE, K_STAIR, K_TELE, K_PIT, K_PLATE, K_STAIRD = range(9)
KIND_COLOR = [15, 15, 9, 15, 15, 3, 11, 15, 12]


def pack_tex(px):  # px[8 lines][8 pixels] values 0..3 -> 16 bytes
    out = []
    for cell in range(2):
        for line in range(8):
            b = 0
            for p in range(4):
                b |= px[line][cell * 4 + p] << (6 - 2 * p)
            out.append(b)
    return out


def brick(base, mortar, hl, dith=None):
    px = []
    for line in range(8):
        row = []
        for x in range(8):
            if line in (0, 4):
                v = mortar
            elif (line < 4 and x == 0) or (line >= 4 and x == 4):
                v = mortar
            else:
                v = base
                if hl is not None and line in (1, 5) and x not in (0, 4):
                    v = hl
                if dith is not None and (x + line) % 2 == 0:
                    v = dith
            row.append(v)
        px.append(row)
    return px


def dither(a, b, pattern):  # pattern: 0=all a, 1=checker, 2=sparse b
    px = []
    for line in range(8):
        row = []
        for x in range(8):
            if pattern == 1:
                v = b if (x + line) % 2 else a
            elif pattern == 2:
                v = b if (x % 4 == line % 4) else a
            else:
                v = a
            row.append(v)
        px.append(row)
    return px


wall_shades = [
    brick(2, 1, 3),
    brick(2, 1, None),
    brick(1, 0, None),
    dither(0, 1, 2),
    dither(0, 0, 0),
]


def door_tex(s):
    px = []
    for line in range(8):
        row = []
        for x in range(8):
            if line == 2 or line == 6:
                v = 1 if s < 2 else 0           # iron band
            elif x % 4 == 3:
                v = 0                           # plank gap
            else:
                v = 3                           # wood (brown)
                if s == 2 and (x + line) % 4 == 0:
                    v = 0
                if s == 3 and (x + line) % 2 == 0:
                    v = 0
            row.append(v)
        px.append(row)
    return px


def gate_tex(s):
    bar = 2 if s < 2 else 1
    px = []
    for line in range(8):
        row = []
        for x in range(8):
            if line == 0 or x % 4 == 1:
                v = bar
            elif x % 4 == 2 and s == 0:
                v = 1
            else:
                v = 0
            row.append(v)
        px.append(row)
    if s >= 3:
        px = [[(v if (x + y) % 2 == 0 else 0) for x, v in enumerate(r)] for y, r in enumerate(px)]
    return px


def stair_tex(s):
    bands = [[3, 3, 2, 2, 2, 1, 0, 0],      # tread, riser, shadow, gap
             [3, 2, 2, 2, 1, 1, 0, 0],
             [2, 2, 1, 1, 1, 0, 0, 0],
             [1, 1, 1, 0, 0, 0, 0, 0]][s]
    return [[bands[line]] * 8 for line in range(8)]


def tele_tex(s):
    import random
    rnd = random.Random(7 + s)
    px = []
    for line in range(8):
        row = []
        for x in range(8):
            r = rnd.random()
            if r < 0.30 - s * 0.06:
                v = 3
            elif r < 0.45 - s * 0.08:
                v = 1
            else:
                v = 0
            row.append(v)
        px.append(row)
    return px


def pit_tex(s):
    return dither(0, 0, 0)


def plate_tex(s):
    a = [2, 2, 1, 1][s]
    b = [1, 1, 0, 0][s]
    return dither(a, b, 1 if s >= 2 else 2)


textures = []
for kind in range(9):
    for s in range(4):
        if kind == K_WALLF:
            px = wall_shades[s]
        elif kind == K_WALLS:
            px = wall_shades[s + 1]
        elif kind == K_DOOR:
            px = door_tex(s)
        elif kind == K_GATE:
            px = gate_tex(s)
        elif kind == K_STAIR:
            px = stair_tex(s)
        elif kind == K_STAIRD:              # steps down: dimmer, fading away
            px = stair_tex(min(3, s + 1))
        elif kind == K_TELE:
            px = tele_tex(s)
        elif kind == K_PIT:
            px = pit_tex(s)
        else:
            px = plate_tex(s)
        textures += pack_tex(px)

# part x celltype -> texture kind ($ff = nothing)
partkind = []
for part in range(10):
    for t in range(16):
        k = 0xff
        if part == P_FLOOR and t == T_TELE:
            k = K_TELE
        elif part == P_FLOOR and t == T_PIT:
            k = K_PLATE
        elif part == P_PIT and t == T_PIT:
            k = K_PIT
        elif part == P_PLATE and t == T_PLATE:
            k = K_PLATE
        elif part in (P_SIDE, P_FRONT) and t in SOLID:
            k = K_WALLS if part == P_SIDE else K_WALLF
        elif part == P_SARCH and t in (T_STDN, T_STUP):
            k = K_PIT                           # dark opening
        elif part == P_STEPD and t == T_STDN:
            k = K_STAIRD
        elif part == P_STEPU and t == T_STUP:
            k = K_STAIR
        elif part == P_DOOR:
            if t in (T_STDN, T_STUP):
                k = K_PIT
            elif t in (T_DOORC, T_LOCKED):
                k = K_DOOR
            elif t == T_GATEC:
                k = K_GATE
        partkind.append(k)

# Backgrounds: 4 darkness levels x 16 rows x 8 lines (same for every column)


def bgline(v_a, v_b, pat, line):
    b = 0
    for p in range(4):
        if pat == 0:
            v = v_a
        elif pat == 1:
            v = v_b if (p + line) % 2 else v_a
        else:
            v = v_b if (p % 4 == (line * 3) % 4) else v_a
        b |= v << (6 - 2 * p)
    return b


backgrounds = []
for dark in range(4):
    for row in range(16):
        for line in range(8):
            y = row * 8 + line
            if y < 64:            # ceiling
                if y < 10 and dark == 0:
                    b = bgline(0, 1, 2, line)
                else:
                    b = 0
            else:                 # floor: brighter near the bottom
                dist = (y - 64)   # 0..63
                lvl = dist // 16 - dark  # 0..3
                if lvl <= 0:
                    b = 0
                elif lvl == 1:
                    b = bgline(0, 1, 2, line)
                elif lvl == 2:
                    b = bgline(0, 1, 1, line)
                else:
                    b = bgline(1, 2, 2, line)
            backgrounds.append(b)

# ---------------------------------------------------------------------------
# Wall decorations, drawn on the centre column front face at depth 1..3.
DECO = [
    # (name, region xa,xb,ya,yb, colour, art)
    ('switch', (-0.13, 0.13, -0.12, 0.22), 7, [
        "..33..",
        "..33..",
        "..33..",
        "111111",
        "122221",
        "120021",
        "122221",
        "111111",
    ]),
    ('fountain', (-0.30, 0.30, -0.50, 0.22), 6, [
        "....1111....",
        "...122221...",
        "...120021...",
        "....1331....",
        ".....33.....",
        ".....33.....",
        ".....33.....",
        "11.......311",
        "2133333333121",
        "1233333333321",
        ".1222222222.",
        "..11111111..",
    ]),
    ('shrine', (-0.32, 0.32, -0.50, 0.36), 7, [
        "....1111....",
        "...100001...",
        "..10033001..",
        "..10333301..",
        "..10033001..",
        "..10033001..",
        "..10000001..",
        "..10000001..",
        "111111111111",
        "122222222221",
        "122222222221",
        "111111111111",
    ]),
    ('writing', (-0.32, 0.32, -0.18, 0.22), 15, [
        "0.00.0.00.0",
        "...........",
        "00.0.000.00",
        "...........",
        "0.000.0.00.",
        "...........",
        ".00.0.00.0.",
    ]),
    ('keyhole', (-0.07, 0.07, -0.10, 0.06), 7, [
        ".33.",
        "3003",
        "3003",
        ".00.",
        ".00.",
        "3333",
    ]),
]
DECO_COLOR = [d[2] for d in DECO]
deco_data = {}
for k, (name, (xa, xb, ya, yb), col, art) in enumerate(DECO):
    w = max(len(r) for r in art)
    art = [r.ljust(w, '.') for r in art]
    h = len(art)
    for d in (1, 2, 3):
        z = d - 0.5
        pix = {}
        for py in range(128):
            hy = py + 0.5
            for px in range(96):
                hx = 2 * px + 1.0
                x = (hx - CX) * z / F
                y = (CY - hy) * z / F
                if xa <= x < xb and ya <= y < yb:
                    u = (x - xa) / (xb - xa)
                    v = (yb - y) / (yb - ya)
                    ch = art[min(h - 1, int(v * h))][min(w - 1, int(u * w))]
                    if ch != '.':
                        pix[(px, py)] = int(ch)
        if not pix:
            deco_data[(k, d)] = [0, 0]
            continue
        cys = sorted({py // 8 for (_, py) in pix})
        data = [cys[0], cys[-1] - cys[0] + 1]
        for cy in range(cys[0], cys[-1] + 1):
            cxs = sorted({px // 4 for (px, py) in pix if py // 8 == cy})
            if not cxs:
                data += [0, 1] + [0] * 16
                continue
            data += [cxs[0], cxs[-1] - cxs[0] + 1]
            for cx in range(cxs[0], cxs[-1] + 1):
                dat, msk = [], []
                for line in range(8):
                    db = mb = 0
                    for p in range(4):
                        key = (cx * 4 + p, cy * 8 + line)
                        if key in pix:
                            db |= pix[key] << (6 - 2 * p)
                            mb |= 3 << (6 - 2 * p)
                    dat.append(db)
                    msk.append(mb)
                data += dat + msk
        deco_data[(k, d)] = data

deco_kind = [0xff] * 16
deco_kind[T_SWITCH] = 0
deco_kind[T_FOUNT] = 1
deco_kind[T_SHRINE] = 2
deco_kind[T_WRIT] = 3
deco_kind[T_LOCKED] = 4

# ---------------------------------------------------------------------------
# Minimap tiles (one MC bitmap cell each) and colours per cell type.


def tile(rows):
    out = []
    for r in rows:
        b = 0
        for p in range(4):
            b |= int(r[p]) << (6 - 2 * p)
        out.append(b)
    return out


MM = {
    'unk':   ["0000"] * 8,
    'floor': ["0000", "0000", "0000", "0010", "0000", "0000", "0000", "0000"],
    'wall':  ["2222", "2222", "2121", "2222", "2222", "2121", "2222", "1111"],
    'door':  ["0000", "3333", "3333", "3333", "3333", "3333", "3333", "0000"],
    'dooro': ["0000", "3003", "3003", "3003", "3003", "3003", "3003", "0000"],
    'lock':  ["0000", "3333", "3333", "3003", "3003", "3333", "3333", "0000"],
    'stair': ["3333", "0000", "2222", "0000", "2222", "0000", "1111", "0000"],
    'pit':   ["0000", "0110", "1001", "1001", "1001", "1001", "0110", "0000"],
    'plate': ["0000", "0000", "0220", "0220", "0220", "0220", "0000", "0000"],
    'deco':  ["2222", "2222", "2332", "2332", "2332", "2332", "2222", "1111"],
    'tele':  ["0303", "3030", "0303", "3030", "0303", "3030", "0303", "3030"],
    'gate':  ["2222", "0202", "0202", "0202", "0202", "0202", "0202", "2222"],
    'arrN':  ["0330", "0330", "3333", "3333", "0330", "0330", "0330", "0000"],
    'arrE':  ["0000", "0030", "0033", "3333", "3333", "0033", "0030", "0000"],
    'arrS':  ["0000", "0330", "0330", "0330", "3333", "3333", "0330", "0330"],
    'arrW':  ["0000", "0300", "3300", "3333", "3333", "3300", "0300", "0000"],
}
mm_by_type = ['floor', 'wall', 'door', 'dooro', 'lock', 'stair', 'stair', 'pit', 'plate',
              'deco', 'tele', 'deco', 'deco', 'wall', 'gate', 'deco']
mm_color = [15, 15, 9, 9, 7, 7, 7, 15, 15, 7, 3, 6, 4, 15, 15, 15]
mm_names = ['unk', 'floor', 'wall', 'door', 'dooro', 'lock', 'stair', 'pit', 'plate', 'deco',
            'tele', 'gate', 'arrN', 'arrE', 'arrS', 'arrW']
mm_tiles = []
for n in mm_names:
    mm_tiles += tile(MM[n])
mm_type_tile = [mm_names.index(n) for n in mm_by_type]

# ---------------------------------------------------------------------------
# write geom.asm
L = []
L.append('; generated by tools/build_data.py - do not edit')
L.append('NFEAT = %d' % len(features))
L.append('feat_part')
L.append(asm_bytes([f[0] for f in features]))
L.append('feat_vidx')
L.append(asm_bytes([f[1] for f in features]))
L.append('feat_d')
L.append(asm_bytes([f[2] for f in features]))
for k in range(4):
    L.append('feat_b%d' % k)
    L.append(asm_bytes([(b[k] if len(b) > k else 0xff) for b in blockers]))
L.append('feat_lo')
L.append('        .byte ' + ','.join(('<feat%d' % k) if f[3] is not None else '0' for k, f in enumerate(features)))
L.append('feat_hi')
L.append('        .byte ' + ','.join(('>feat%d' % k) if f[3] is not None else '0' for k, f in enumerate(features)))
total = 0
for k, f in enumerate(features):
    if f[3] is None:
        continue
    L.append('feat%d' % k)
    L.append(asm_bytes(f[3]))
    total += len(f[3])
L.append('; feature bytes: %d, masks: %d' % (total, len(mask_list) - 1))
L.append('masks')
flat = [0] * 8
for m in mask_list[1:]:
    flat += list(m)
L.append(asm_bytes(flat))
n_masks = len(mask_list)
L.append('mlo')
L.append('        .byte ' + ','.join('<(masks+%d)' % (k * 8) for k in range(min(255, n_masks))))
L.append('mhi')
L.append('        .byte ' + ','.join('>(masks+%d)' % (k * 8) for k in range(min(255, n_masks))))
if n_masks > 255:
    L.append('mlo2')
    L.append('        .byte ' + ','.join('<(masks+%d)' % (k * 8) for k in range(255, n_masks)))
    L.append('mhi2')
    L.append('        .byte ' + ','.join('>(masks+%d)' % (k * 8) for k in range(255, n_masks)))
else:
    L.append('mlo2 = mlo')
    L.append('mhi2 = mhi')
L.append('textures')
L.append(asm_bytes(textures))
L.append('tex_lo')
L.append('        .byte ' + ','.join('<(textures+%d)' % (k * 16) for k in range(36)))
L.append('tex_hi')
L.append('        .byte ' + ','.join('>(textures+%d)' % (k * 16) for k in range(36)))
L.append('kind_color')
L.append(asm_bytes(KIND_COLOR))
L.append('partkind')
L.append(asm_bytes(partkind))
L.append('backgrounds')
L.append(asm_bytes(backgrounds))
L.append('deco_kind')
L.append(asm_bytes(deco_kind))
L.append('deco_color')
L.append(asm_bytes(DECO_COLOR))
L.append('deco_lo')
L.append('        .byte ' + ','.join(('<deco%d_%d' % (k, d)) if d else '0' for k in range(len(DECO)) for d in range(4)))
L.append('deco_hi')
L.append('        .byte ' + ','.join(('>deco%d_%d' % (k, d)) if d else '0' for k in range(len(DECO)) for d in range(4)))
for (k, d), data in sorted(deco_data.items()):
    L.append('deco%d_%d' % (k, d))
    L.append(asm_bytes(data))
L.append('mm_tiles')
L.append(asm_bytes(mm_tiles))
L.append('mm_type_tile')
L.append(asm_bytes(mm_type_tile))
L.append('mm_color')
L.append(asm_bytes(mm_color))
# address tables
L.append('vrow_lo')
L.append('        .byte ' + ','.join('<(VIEWBUF+%d)' % (r * 192) for r in range(16)))
L.append('vrow_hi')
L.append('        .byte ' + ','.join('>(VIEWBUF+%d)' % (r * 192) for r in range(16)))
L.append('crow_lo')
L.append('        .byte ' + ','.join('<(COLBUF+%d)' % (r * 24) for r in range(16)))
L.append('crow_hi')
L.append('        .byte ' + ','.join('>(COLBUF+%d)' % (r * 24) for r in range(16)))
L.append('mmrow_lo')
L.append('        .byte ' + ','.join('<(BITMAP+%d)' % (r * 320 + 192) for r in range(16)))
L.append('mmrow_hi')
L.append('        .byte ' + ','.join('>(BITMAP+%d)' % (r * 320 + 192) for r in range(16)))
L.append('mmcol_lo')
L.append('        .byte ' + ','.join('<($d800+%d)' % (r * 40 + 24) for r in range(16)))
L.append('mmcol_hi')
L.append('        .byte ' + ','.join('>($d800+%d)' % (r * 40 + 24) for r in range(16)))
L.append('row40_lo')
L.append('        .byte ' + ','.join('<%d' % (r * 40) for r in range(25)))
L.append('row40_hi')
L.append('        .byte ' + ','.join('>%d' % (r * 40) for r in range(25)))
with open(os.path.join(OUT, 'geom.asm'), 'w') as fh:
    fh.write('\n'.join(L) + '\n')
print('features:', len(features), 'feature bytes:', total, 'masks:', len(mask_list) - 1)

# ---------------------------------------------------------------------------
# Fast unrolled routines
C = ['; generated - unrolled helpers']
C.append('clear_view')
C.append('        ldx #0')
C.append('_cv')
for r in range(16):
    for line in range(8):
        C.append('        lda curbg+%d' % (r * 8 + line))
        C.append('        sta VIEWBUF+%d,x' % (r * 192 + line))
C.append('        txa')
C.append('        clc')
C.append('        adc #8')
C.append('        tax')
C.append('        cpx #192')
C.append('        beq +')
C.append('        jmp _cv')
C.append('+       lda #15')
C.append('        ldx #0')
C.append('-       sta COLBUF,x')
C.append('        sta COLBUF+128,x')
C.append('        sta COLBUF+256,x')
C.append('        inx')
C.append('        bpl -')
C.append('        rts')
C.append('')
C.append('copy_view')
C.append('        ldx #0')
C.append('_cp')
for r in range(16):
    C.append('        lda VIEWBUF+%d,x' % (r * 192))
    C.append('        sta BITMAP+%d,x' % (r * 320))
C.append('        inx')
C.append('        cpx #192')
C.append('        beq +')
C.append('        jmp _cp')
C.append('+       ldx #0')
C.append('-')
for r in range(16):
    C.append('        lda COLBUF+%d,x' % (r * 24))
    C.append('        sta $d800+%d,x' % (r * 40))
C.append('        inx')
C.append('        cpx #24')
C.append('        bne -')
C.append('        rts')
for name, base in (('df_full_e', 'te'), ('df_full_o', 'to')):
    C.append(name)
    for l in range(8):
        C.append('        lda %s+%d' % (base, l))
        C.append('        sta (bptr),y')
        C.append('        iny')
    C.append('        jmp df_next')
for name, base in (('df_mask_e', 'te'), ('df_mask_o', 'to')):
    C.append(name)
    for l in range(8):
        C.append('        lda (bptr),y')
        C.append('        eor %s+%d' % (base, l))
        C.append('        and (mptr),y')
        C.append('        eor (bptr),y')
        C.append('        sta (bptr),y')
        C.append('        iny')
    C.append('        jmp df_next')
with open(os.path.join(OUT, 'fastcode.asm'), 'w') as fh:
    fh.write('\n'.join(C) + '\n')

# ---------------------------------------------------------------------------
# Custom glyphs: screen codes 64.. (runes 64-69, bars 70-78)
RUNES = [
    ["...#....", "...##...", "..###.#.", ".####.#.", ".#######", ".#######", "..#####.", "...###.."],  # EMBER
    ["........", ".##...##", "#..#.#..", "....#...", ".##...##", "#..#.#..", "....#...", "........"],  # TIDE
    ["########", "#......#", "#.####.#", "#.#..#.#", "#.#..#.#", "#.####.#", "#......#", "########"],  # STONE
    ["..####..", ".#....#.", "#..##..#", "#.#..#.#", "#.#.##.#", "#..#...#", ".#....#.", "..####.."],  # GALE
    ["#..#..#.", ".#.#.#..", "..###...", "#######.", "..###...", ".#.#.#..", "#..#..#.", "........"],  # DAWN
    ["...##...", "...##...", ".######.", ".######.", "...##...", "...##...", "...##...", "...##..."],  # MEND
]
glyphs = []
for g in RUNES:
    for r in g:
        glyphs.append(int(r.replace('.', '0').replace('#', '1'), 2))
for k in range(9):   # bars 0..8 pixels
    for line in range(8):
        if 1 <= line <= 6:
            glyphs.append((0xff00 >> k) & 0xff)
        else:
            glyphs.append(0)
with open(os.path.join(OUT, 'glyphs.asm'), 'w') as fh:
    fh.write('; generated\nGLYPHBYTES = %d\nglyphdata\n' % len(glyphs))
    fh.write(asm_bytes(glyphs) + '\n')

# ---------------------------------------------------------------------------
# Monsters: one text file each in monsters/ (see any of them for the format).
# Type numbers follow the file order (01_rat.txt = type 1). Each picture goes
# to its own disk file DDMONA, DDMONB, ... (near 4 x 64, mid 64, far 64 bytes);
# the game loads the ones the current level needs (MSLOTS at a time).
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_sound import wav_files      # noqa: E402
from spritelib import (sprite_bytes, monster_record, read_monster,  # noqa: E402
                       item_views)
MONDIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'monsters')
MSLOTS = 26                      # cartridge: pictures come from the flash, any mix of types


MONSTERS = [read_monster(os.path.join(MONDIR, f))
            for f in sorted(os.listdir(MONDIR)) if f.endswith('.txt')]
assert 1 <= len(MONSTERS) <= 26, 'up to 26 monster types (DDMONA-DDMONZ)'
MON = {}
for k, m in enumerate(MONSTERS, 1):
    assert m['letter'] not in MON, '%s: letter %s is taken' % (m['file'], m['letter'])
    MON[m['letter']] = k
for f in os.listdir(OUT):
    if (f.startswith('ddmon') or f.startswith('ddlev')) and f.endswith('.prg'):
        os.remove(os.path.join(OUT, f))
with open(os.path.join(OUT, 'monsters.bin'), 'wb') as fh:     # the cartridge's pictures
    for m in MONSTERS:
        fh.write(bytes(monster_record(m)))
with open(os.path.join(OUT, 'monsters.asm'), 'w') as fh:
    fh.write('; generated from monsters/*.txt (index 0 unused)\n')
    fh.write('NMTYPES = %d\nMSLOTS = %d\n' % (len(MONSTERS), MSLOTS))
    for lab, key in (('mt_hp', 'hp'), ('mt_atk', 'attack'), ('mt_def', 'defence'),
                     ('mt_speed', 'speed'), ('mt_xp', 'xp'), ('mt_color', 'colour')):
        fh.write('%-8s .byte 0, %s\n' % (lab, ', '.join(str(m[key]) for m in MONSTERS)))
    fh.write('mt_nlo   .byte <s_none, %s\n' % ', '.join('<mn%d' % k for k in range(1, len(MONSTERS) + 1)))
    fh.write('mt_nhi   .byte >s_none, %s\n' % ', '.join('>mn%d' % k for k in range(1, len(MONSTERS) + 1)))
    for k, m in enumerate(MONSTERS, 1):
        fh.write('mn%-5d .null "%s"\n' % (k, m['name']))
    # attack sounds: the "sound:" lines, as effects after the built-in ones
    # (src\data.asm appends these lists to its sfx_ tables); mt_sfx gives each
    # type its effect, 0 = none (the swing and hurt sounds play instead)
    for m in MONSTERS:      # a recording needs an effect to belong to: the swing, if there is no line
        if not m['sound'] and m['name'].lower() in wav_files():
            m['sound'] = (0x80, 0x30, 0xfa, 8, 0x06)
    snd = [m['sound'] for m in MONSTERS if m['sound']]
    ids, n = [], 0
    for m in MONSTERS:
        ids.append('SFX_MON+%d' % n if m['sound'] else '0')
        n += 1 if m['sound'] else 0
    fh.write('mt_sfx   .byte 0, %s\n' % ', '.join(ids))
    for lab, k in (('msfx_wv', 0), ('msfx_f', 1), ('msfx_sw', 2), ('msfx_dur', 3), ('msfx_ad', 4)):
        fh.write('%-8s = [%s]\n' % (lab, ', '.join('$%02x' % s[k] for s in snd)))

print('monsters: %d types (%s), pictures in gen\\monsters.bin'
      % (len(MONSTERS), ' '.join(m['name'] for m in MONSTERS)))

# ---------------------------------------------------------------------------
# Levels
ITEMS = ['NONE', 'DAGGER', 'SWORD', 'AXE', 'MACE', 'STAFF', 'BOW', 'TORCH', 'APPLE', 'BREAD',
         'WATER', 'IRONKEY', 'GOLDKEY', 'SKULLKEY', 'REDPOTION', 'BLUEPOTION', 'LEATHER',
         'CHAINMAIL', 'HEARTSTONE', 'CHEST', 'OPENCHEST', 'LIFESCROLL', 'DRAGONKEY', 'SLING', 'WAND']
IT = {n: k for k, n in enumerate(ITEMS)}
assert len(ITEMS) <= 64   # level files use the top two bits of the item type
_asm = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'data.asm')).read()
for _t in ('it_kind', 'it_val', 'it_nlo'):
    _m = re.search(r'^%s\s+\.byte\s+([^;\n]*)' % _t, _asm, re.M)
    _n = len([v for v in _m.group(1).split(',') if v.strip()])
    assert _n == len(ITEMS), ('src\\data.asm: %s has %d items but ITEMS has %d: add one entry per item '
                              '(kind, value and name) in the same order' % (_t, _n - 1, len(ITEMS) - 1))

LEVELS = [
    
# level 1
    {
    
        'map': [
            "########################",
            "#@.....#.........#....b#",
            "#......D....r....D..$..#",
            "#......#.........#.....#",
            "###D####.........#..r..#",
            "#.....##.........#.....#",
            "#.$...#####S########D###",
            "#.....############.....#",
            "#..r..#.........b#..$..#",
            "#.....D....$.....#######",
            "#.....#..........H.b...#",
            "###.###...r......#..$..#",
            "#....b#..........#.....#",
            "#.W...####L#######..>..#",
            "#.....#..$..#....#.....#",
            "#.b...#b....D..k.#######",
            "###F##########X#########",
            "#############...########",
            "#############b$.########",
            "########################",
        ],        
        'items': [['APPLE'], ['TORCH'], ['CHEST', 'BREAD', 'WATER'], ['LEATHER'], ['IRONKEY'],
                  ['CHEST:GOLDKEY','GOLDKEY', 'REDPOTION', 'MACE'], ['REDPOTION', 'BLUEPOTION']],
        'triggers': [('toggle', 0),
                     ('msg', 'A LEVER IN THE GREAT HALL',
                             'RAISES THE EASTERN GATE.')],
    }
# level 2
    ,
    {
        'map': [
            "########################",
            "#........#.....#.......#",
            "#..s.....D..s..D......T#",
            "#........#....s#.......#",
            "#.._....s#.....#.s....p#",
            "####H#######D######.####",
            "#..i....####.######.####",
            "A.....i.####.######.####",
            "#..$....####.######.####",
            "############.######D####",
            "########W###.#####.p...#",
            "#................#.....#",
            "#..k.............D.....#",
            "#................#..<..#",
            "#..P.$...........#.....#",
            "#.........k......#..*..#",
            "#####Y############.....#",
            "#.........##############",
            "#...i.....#......#######",
            "#....>....#..*..T#######",
            "#.........#.p$...#######",
            "########################",
        ],
        'items': [['BLUEPOTION'], ['BREAD', 'TORCH'], ['GOLDKEY']],
        'triggers': [('tele', 1), ('toggle', 0),
                     ('msg', 'THE GOLDEN KEY RESTS BEYOND',
                             'THE SHIMMERING DOORWAY.'),
                     ('tele', 0)],
    },
# level 3
    {
        'map': [
            "########################",
            "#..$..#.k.....#....#.>.#",
            "#.....#...#...#....#...#",
            "#.........#.k......L...#",
            "#D######################",
            "#.....#....#.....D.....#",
            "#.f...#..*.#.....#kP...#",
            "#.f...X....#..T..#.....#",
            "##################D#####",
            "#...p.#..#.......#..s..#",
            "#.....D..#..#....###...#",
            "#.....#.....#....D.#...#",
            "#D##W#############.#...#",
            "#................#.#.$.#",
            "#...$............#_#...#",
            "#.......k.k......#.#...#",
            "#########D########.#...#",
            "#.........#.....$#...s.#",
            "#D#######.#.#....#######",
            "#....<..#.#.#....#######",
            "#.......#...#..e.#######",
            "###F####################",
        ],
        'items': [['CHEST','IRONKEY', 'SWORD'], ['BREAD'],['TORCH'], ['REDPOTION']],
        'triggers': [('tele', 0),
                     ('msg', 'IT SMELLS OF MUSHROOMS',
                             'THE WALLS ARE STICKY.'),
                     ('arrow', 10)
                    ],
    },    
#   level 4
    {
        'map': [
            "########################",
            "#..........#......D.#<.#",
            "#.......p..#.#..k.#.#..F",
            "#.$..p.....#e######s##D#",
            "#.......p..#...e..#..s.#",
            "#..........######.######",
            "#.....p....D....#......#",
            "#L###########...######.#",
            "#...#...#..#W...D......#",
            "###.#.#.#.k#############",
            "#S#...#....D...X...#...#",
            "#.P###.#####...#...X...#",
            "#......D...###########X#",
            "#...$..#..s#.....#.....#",
            "#H######...#.....#..####",
            "#......#s..#.#.###.....#",
            "#..$...#.....#...####..#",
            "######.#######...#.....#",
            "#......#.....#...#.....#",
            "#..p...#..>..#...#.....#",
            "#.........p..#...D.....#",
            "########################",
        ],
        'colours': ('PURPLE', 'LIGHT GREY'),
        'items': [['IRONKEY'], ['TORCH'],['APPLE', 'BOW']],
        'triggers': [('msg', 'CLICKS AND CLACKS',
                             'BITES AND GNASHES.'),
                     ('toggle', 0)
                    ],
    },        
#   level 5
    {
        'map': [
            "########################",
            "#..>..#......#...f.....#",
            "#.....#......D.......*.#",
            "#..a..#......#...f.....#",
            "#.....#......###########",
            "#..a..#......#.........#",
            "#.....#......#.........#",
            "#..$..#......#D#####...#",
            "#.....#......#.f...#...#",
            "#..a..#####D##.....#.T.#",
            "#.....#.f#._.##W##D#####",
            "#............#####.....#",
            "#......##........#..f..#",
            "#......##...###..#.....#",
            "#................#.....#",
            "#####################..#",
            "#....f..............#..#",
            "#.......##.##...f...#..#",
            "#....f..#...#.......#..#",
            "#.......#.<.#...f...#..#",
            "#.......#...#..........#",
            "########################",
        ],
        'colours': ('PURPLE', 'LIGHT GREY'),
        'items': [['BLUEPOTION', 'LEATHER']],        
        'triggers': [('tele', 0),
                     ('poison', 15),
                     ('msg', 'REEKS OF MILDEW',
                             'COVER YOUR MOUTH.')
                    ],
    },            
#   level 6
    {
        'map': [
            "########################",
            "#..<..#z...D....n#.....#",
            "#.....#....#.....#..P..#",
            "###F..D...z#n....D..z..#",
            "######################D#",
            "#......................#",
            "#..$..##################",
            "#....nD.....#.....##.T.#",
            "#######.....#.*..n##...#",
            "#...........#.....##...#",
            "#.#############X######D#",
            "#......................#",
            "###H##################S#",
            "###D####################",
            "#.P.Pa..#..............#",
            "#..n....D.....z........#",
            "######################D#",
            "#......z...............#",
            "#.######################",
            "#......$.....#......>..#",
            "#...............$......#",
            "########################",
        ],
        'colours': ('DARK GREY', 'GREEN'),
        'items': [['TORCH'],['BLUEPOTION', 'AXE'],['REDPOTION']],        
        'triggers': [('tele', 0),
                     ('toggle', 0),
                    ],
    },
#   level 7
    {
        'map': [
            "########################",
            "#..............#.......#",
            "#............*.#...>...#",
            "#............z.#T....$.#",
            "#...n.####.########.####",
            "#.....#........#.......#",
            "#.....#........#...*...#",
            "#..T..#......a.#.......#",
            "##########!##############",
            "#......................#",
            "#..n.$....############.#",
            "#........n#............#",
            "###########.#....a.....#",
            "#...........#..........#",
            "#...........############",
            "#...........#..........#",
            "#.###########.####H#####",
            "#a..a..#......#..___...#",
            "#....$.#.....n#..___...#",
            "#......#.n....#.....<..#",
            "#.............#........#",
            "########################",
        ],
        'colours': ('DARK GREY', 'GREEN'),
        'items': [['IRONKEY'],['CHEST:IRONKEY','LIFESCROLL'],['BLUEPOTION']],        
        'triggers': [('tele',0),('tele',1),
                     ('arrow', 14),
                     ('toggle', 0),
                     ('toggle', 0),
                     ('toggle', 0),
                     ('toggle', 0),
                     ('toggle', 0),
                     ('toggle', 0),                     
                    ],
    },    
#   level 8
    {
        'map': [
            "########################",
            "#.....###...###..#....W#",
            "#..#######..###..#.<...#",
            "#..........l....l#.....#",
            "#..######...###..#####D#",
            "#...m.###..####..#.....#",
            "#.....................m#",
            "#..###..m...$###...###.#",
            "#..###..#########..###.#",
            "#.................m....#",
            "######....###...###....#",
            "#..###..######..########",
            "#......................#",
            "#..######...######..####",
            "#.....###.$.###........#",
            "##################D#####",
            "#.............##.......#",
            "#....c....c...##.......#",
            "#.............##..c....#",
            "#....>....c............#",
            "#................c.....#",
            "########################",
        ],
        'colours': ('BLUE', 'LIGHT BLUE'),
        'items': [['REDPOTION', 'CHAINMAIL'],['REDPOTION']],        
        'triggers': [('msg', 'THERE IS THE CHILL',
                             'OF DEATH IN HERE.'),
                    ],
    },        
#   level 9
    {
        'map': [
            "########################",
            "#........#..$...#....>.#",
            "#....a...#...a.........#",
            "#........!......####...#",
            "#..#####################",
            "#...............##..l..#",
            "#...a....#..a...XD..m..#",
            "#........#......##.....#",
            "####################D###",
            "#...c....$.......#.....#",
            "#................#..c..#",
            "#D#############..#.....#",
            "#..m......$...#..#.....#",
            "#.............#..#.....#",
            "###########...#..#.....#",
            "#....l....#...#..#...c.#",
            "#.........#...#..#.....#",
            "#D######..#...#.c#.....#",
            "#......#..#...#..#.....#",
            "F....<.#..#...#..#.c...#",
            "#......#.lD.m.#..D.....#",
            "########################",
        ],
        'colours': ('BLUE', 'LIGHT BLUE'),
        'items': [['CHEST', 'BREAD', 'WATER'],['TORCH'],['REDPOTION']],        
        'triggers': [('poison', 20),
                    ],
    },            
#   level 10
    {
        'map': [
            "########################",
            "#.....#......D....#..<.#",
            "#.d...#..w...#.w..D....#",
            "#.....D......##X###W####",
            "###L###########$########",
            "#...........######.....#",
            "#.g..#...t..D......d...#",
            "######......#..........#",
            "###S##D###########D#####",
            "#........#........_....#",
            "#........###.d.#.......#",
            "##H#######>##D##########",
            "#......w.#.#...#...y...#",
            "#........#.#...#...#...#",
            "#...######.#...#...#...#",
            "#.....w..#.#...#...#...#",
            "#........#.#..y....#...#",
            "#######..#.#########...#",
            "#........#.#...........#",
            "#...d....#Y#..$.....t..#",
            "#..........#...........#",
            "########################",
        ],
        'colours': ('RED', 'LIGHT RED'),
        'items': [['IRONKEY'],['GOLDKEY', 'AXE']],
        'triggers': [('msg', 'FROM FREEZING',
                             'TO THE FIRE'),
                    ('toggle', 0),
                    ('arrow', 18),
                    ],
    },
#   level 11
    {
        'map': [
            "######W#################",
            "#..........H...#.......#",
            "#.........d###.#.#.##..#",
            "#....$.....#..t..#..#..#",
            "#..........#.#####.#...#",
            "S..d.......#..#g...#####",
            "##########D###..##.....#",
            "#........#.##..#.####..#",
            "##.#####.#_#####t......#",
            "#..#P....#.F#....#!#####",
            "#.########.#######.....#",
            "#...g....#<##...#.###..#",
            "#.####.#.####.##.......#",
            "#.....#........t.#######",
            "###############........#",
            "#T.#....#...#.##.#######",
            "#..#.##.#.#.#.#.g.#....#",
            "#....##.d.#t..#.#...#.##",
            "########...#....####...#",
            "#....>.#.#...####.#..#.#",
            "#.*....#.#.#....#...#..#",
            "########################",
        ],
        'colours': ('RED', 'LIGHT RED'),
        'items': [['REDPOTION']],
        'triggers': [
                    ('msg', 'WELCOME TO THE',
                             'MAZE OF DEATH.'),
                    ('toggle', 0),
                    ('arrow', 20), ('poison', 25),
                    ('tele',0),
                    ],
    },    
# Last - leave alone
    {
        'map': [
            "########################",
            "#....$...d########y...y#",
            "#.........########..$..#",
            "#....o....########.y...#",
            "#.........########.....#",
            "#d........########..y..#",
            "#####Q############.....#",
            "A......t.#w......#.....#",
            "#........#...w...#.....#",
            "#........#.......#.....#",
            "#........D.......D.....#",
            "#..t.....#.......#..y..#",
            "#........#...w...#.....#",
            "#........#.......#######",
            "#t......t#.w.....F######",
            "####D####W.......#######",
            "#i......i#.......#######",
            "#......$.###############",
            "#i......i###############",
            "#....<...###############",
            "#i......i###############",
            "########################",
        ],
        'items': [['CHEST:SKULLKEY', 'HEARTSTONE'], ['DRAGONKEY'], ['APPLE', 'WATER', 'REDPOTION']],
        'boss_drops': 'SKULLKEY',
        'triggers': [('msg', 'THE GUARDIAN NEVER SLEEPS.',
                             'ONLY THE DRAGON KEY OPENS ITS DOOR.')],
    },
]

# ---------------------------------------------------------------------------
# Generated filler levels make the game up to TOTAL_LEVELS. The hand-made
# levels above come first, in the order listed, except the one holding the
# HEARTSTONE, which is always the last level. The gap between them is filled
# with generated levels: add a hand-made level and one generated level goes.
# Generated monsters and colours follow the level's depth (GEN_SPAN below).
import random as _random
TOTAL_LEVELS = 12
GEN_SPAN = (3, TOTAL_LEVELS - 1)          # depth range the monster bands and colours spread over

_final = [L_ for L_ in LEVELS if any('HEARTSTONE' in lst for lst in L_['items'])]
assert len(_final) == 1, 'exactly one level must hold the HEARTSTONE (found %d)' % len(_final)
LEVELS = [L_ for L_ in LEVELS if L_ is not _final[0]] + _final
assert len(LEVELS) <= TOTAL_LEVELS, '%d hand-made levels: TOTAL_LEVELS is %d' % (len(LEVELS), TOTAL_LEVELS)
DUMMIES = TOTAL_LEVELS - len(LEVELS)
GEN_FIRST = len(LEVELS)     # level number of the first generated level (1-based) is GEN_FIRST


def _band(level_no, n):
    """0..n-1 by depth: level GEN_SPAN[0] gives 0, GEN_SPAN[1] gives n-1"""
    d = level_no - GEN_SPAN[0]
    return max(0, min(n - 1, d * n // (GEN_SPAN[1] - GEN_SPAN[0] + 1)))


def _find(L_, ch):
    return [(x, y) for y, r in enumerate(L_['map']) for x, c in enumerate(r) if c == ch]


def _dummy(level_no, rng, up, down, landings):
    # four monster types per band of levels (MSLOTS), tougher further down
    bands = ['rbse', 'ekpf', 'pzfn', 'zinw', 'wiyg', 'ygdw']
    pool = bands[_band(level_no, len(bands))]
    for _ in range(500):
        g = [['#'] * 32 for _ in range(32)]
        rooms = []
        for _ in range(rng.randint(5, 7)):
            w, h = rng.randint(3, 7), rng.randint(3, 5)
            x, y = rng.randint(2, 29 - w), rng.randint(2, 29 - h)
            rooms.append((x, y, w, h))
            for yy in range(y, y + h):
                for xx in range(x, x + w):
                    g[yy][xx] = '.'

        def access(p):
            for dx, dy in ((0, 1), (1, 0), (0, -1), (-1, 0)):
                q = (p[0] + dx, p[1] + dy)
                if 1 <= q[0] <= 30 and 1 <= q[1] <= 30:
                    return q
        ua, da = access(up), access(down)
        pts = [(x + w // 2, y + h // 2) for x, y, w, h in rooms]
        rng.shuffle(pts)
        pts += [ua, da] + landings
        for a, b in zip(pts, pts[1:]):
            x, y = a
            hfirst = rng.random() < 0.5
            while (x, y) != b:
                if (hfirst and x != b[0]) or y == b[1]:
                    x += 1 if b[0] > x else -1
                else:
                    y += 1 if b[1] > y else -1
                g[y][x] = '.'
        for p in [ua, da] + landings:
            g[p[1]][p[0]] = '.'
        g[up[1]][up[0]] = '<'
        g[down[1]][down[0]] = '>'
        # everything reachable from the up stairs, and the down stairs next to it
        seen, q = {ua}, [ua]
        while q:
            x, y = q.pop()
            for dx, dy in ((0, 1), (1, 0), (0, -1), (-1, 0)):
                c = (x + dx, y + dy)
                if c not in seen and g[c[1]][c[0]] == '.':
                    seen.add(c)
                    q.append(c)
        floor = [(x, y) for y in range(32) for x in range(32) if g[y][x] == '.']
        if len(seen) != len(floor) or da not in seen:
            continue
        # doors in corridors (wall on both sides)
        cand = [(x, y) for x, y in floor if (x, y) not in [ua, da] + landings and
                ((g[y][x - 1] == '#' and g[y][x + 1] == '#' and g[y - 1][x] == '.' and g[y + 1][x] == '.') or
                 (g[y - 1][x] == '#' and g[y + 1][x] == '#' and g[y][x - 1] == '.' and g[y][x + 1] == '.'))]
        for x, y in rng.sample(cand, min(4, len(cand))):
            g[y][x] = 'D'
        # monsters away from the arrival point, items anywhere
        spots = [(x, y) for x, y in floor if g[y][x] == '.' and (x, y) not in [ua, da] + landings]
        far = [p for p in spots if abs(p[0] - ua[0]) + abs(p[1] - ua[1]) > 5]
        if len(far) < 8:
            continue
        picks = rng.sample(far, rng.randint(4, 5))
        for x, y in picks:
            g[y][x] = rng.choice(pool)
        items = []
        for x, y in rng.sample([p for p in spots if p not in picks], rng.randint(2, 3)):
            g[y][x] = '$'
            items.append([rng.choice(['APPLE', 'BREAD', 'BREAD', 'WATER', 'TORCH', 'REDPOTION', 'BLUEPOTION'])])
        items = [items[k] for k, _ in enumerate(sorted(
            [(y, x) for y in range(32) for x in range(32) if g[y][x] == '$']))]
        # colours by depth: grey, brown, sandstone, mossy floor, ice, then fire
        tints = [('DARK GREY', 'GREY'), ('BROWN', 'GREY'), ('BROWN', 'ORANGE'),
                 ('DARK GREY', 'GREEN'), ('BLUE', 'LIGHT BLUE'), ('RED', 'LIGHT RED')]
        tint = tints[_band(level_no, len(tints))]
        return {'map': [''.join(r) for r in g], 'items': items, 'triggers': [], 'generated': True,
                'colours': tint}
    raise RuntimeError('could not make generated level %d' % level_no)


_rng = _random.Random(1964)
_dum = []
if DUMMIES:
    _before = LEVELS[-2]    # the last hand-made level before the gap
    assert _find(_before, '>'), 'level %d needs stairs down (>) to the generated levels' % (len(LEVELS) - 1)
    assert _find(LEVELS[-1], '<'), 'the HEARTSTONE level needs stairs up (<)'
    _up = _find(_before, '>')[0]
    _last = _find(LEVELS[-1], '<')[0]
    _land = _find(_before, 'P')
for _n in range(DUMMIES):
    if _n == DUMMIES - 1:
        _down = _last
    else:
        while True:
            _down = (_rng.randint(2, 29), _rng.randint(2, 29))
            if abs(_down[0] - _up[0]) + abs(_down[1] - _up[1]) >= 12:
                break
    _dum.append(_dummy(GEN_FIRST + _n, _rng, _up, _down, _land if _n == 0 else []))
    _up = _down
LEVELS = LEVELS[:-1] + _dum + LEVELS[-1:]

# wall and floor colours: a level's optional 'colours': (walls, floor and ceiling)
COLOUR_NAMES = ['BLACK', 'WHITE', 'RED', 'CYAN', 'PURPLE', 'GREEN', 'BLUE', 'YELLOW', 'ORANGE',
                'BROWN', 'LIGHT RED', 'DARK GREY', 'GREY', 'LIGHT GREEN', 'LIGHT BLUE', 'LIGHT GREY']
DEFAULT_COLOURS = ('DARK GREY', 'GREY')


def colour_no(c, lv):
    if isinstance(c, int):
        assert 0 <= c <= 15, 'level %d: colour %d is not 0-15' % (lv + 1, c)
        return c
    name = c.upper().replace('_', ' ').replace('GRAY', 'GREY')
    assert name in COLOUR_NAMES, 'level %d: unknown colour %s (use one of %s)' % (
        lv + 1, c, ', '.join(COLOUR_NAMES))
    return COLOUR_NAMES.index(name)


lv_tint = []
for _lv, _L in enumerate(LEVELS):
    _wc, _fc = (colour_no(c, _lv) for c in _L.get('colours', DEFAULT_COLOURS))
    assert _wc != 0, 'level %d: black walls cannot be seen' % (_lv + 1)
    lv_tint.append(_wc << 4 | _fc)                 # screen colours of the 3D view

CH = {'#': T_WALL, '.': T_FLOOR, 'D': T_DOORC, 'O': T_DOORO, 'L': T_LOCKED | 0x10,
      'Y': T_LOCKED | 0x20, 'Q': T_LOCKED | 0x30, '>': T_STDN, '<': T_STUP, 'P': T_PIT,
      '_': T_PLATE, 'S': T_SWITCH, 'T': T_TELE, 'F': T_FOUNT, 'A': T_SHRINE, 'X': T_FAKE,
      'H': T_GATEC | F_GATE, 'W': T_WRIT, '!': T_FLOOR, '@': T_FLOOR, '$': T_FLOOR, '*': T_FLOOR}
for c in MON:
    CH[c] = T_FLOOR

mapbytes = []
objs = []      # (type, lvl, x, y)
mons = []      # (type, lvl, x, y)
hidden = []    # (lvl, x, y) of the hidden traps
trigs = []     # (lvl, x, y, act, a1, a2, a3)
wmsgs = []
start = None
stairs = {}
grids = []
def _is_boss(k):            # its pictures are only there on its own level (build_art.py)
    p = os.path.join(MONDIR, '..', 'art', 'monsters', MONSTERS[k - 1]['file'][:-4] + '.png')
    return os.path.exists(p) and open(p, 'rb').read(24)[16:] == bytes([0, 0, 1, 128, 0, 0, 0, 96])


BOSSES = [k for k in range(1, len(MONSTERS) + 1) if _is_boss(k)]
assert len(BOSSES) <= 1, 'only one boss for now'
BOSS_DROP = 0
if BOSSES:
    _lv = [n for n, L_ in enumerate(LEVELS) if any(MONSTERS[BOSSES[0] - 1]['letter'] in r for r in L_['map'])]
    assert len(_lv) == 1, 'the boss must be on exactly one level'
    with open(os.path.join(OUT, 'boss.txt'), 'w') as fh:        # its type, its level, all types there
        fh.write(' '.join(str(v) for v in [BOSSES[0], _lv[0]] + sorted(
            {MON[c] for r in LEVELS[_lv[0]]['map'] for c in r if c in MON})))

for lv, L_ in enumerate(LEVELS):
    rows = [(r + '#' * 32)[:32] for r in L_['map']]
    rows += ['#' * 32] * (32 - len(rows))
    grids.append(rows)
    gates, dests, tcells, spots = [], [], [], []
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            assert c in CH, (lv, x, y, c)
            mapbytes.append(CH[c])
            if c == '@':
                start = (lv, x, y)
            if c == '$':
                spots.append((x, y))
            if c in MON:
                mons.append((MON[c], lv, x, y))
                if MON[c] in BOSSES and 'boss_drops' in L_:     # hidden until it dies (src\\boss.asm)
                    BOSS_DROP = IT[L_['boss_drops']]
                    objs.append((BOSS_DROP | 0x80, lv, x, y))
            if c == 'H':
                gates.append((x, y))
            if c == '*':
                dests.append((x, y))
            if c in 'S_TW!':
                tcells.append((x, y))
            if c == '!':
                hidden.append((lv, x, y))
            if c in '<>':
                stairs[(lv, c)] = (x, y)
    assert len(spots) == len(L_['items']), 'level %d has %d $ squares but %d lists in items' % (
        lv + 1, len(spots), len(L_['items']))
    for (x, y), lst in zip(spots, L_['items']):
        hide = 0
        for k, n in enumerate(lst):
            where = 'level %d, item spot at x %d y %d' % (lv + 1, x, y)
            if n.split(':')[0] == 'CHEST':           # a chest: the rest of the list is inside
                assert k == 0, '%s: CHEST must come first in its list' % where
                objs.append((IT['CHEST'], lv, x, y))
                key = n[6:]
                if key:                              # locked: a hidden marker names the key
                    assert key in ('IRONKEY', 'GOLDKEY', 'SKULLKEY'), \
                        '%s: %s is not a key (IRONKEY, GOLDKEY or SKULLKEY)' % (where, key)
                    objs.append((IT[key] | 0xc0, lv, x, y))
                hide = 0x80
                continue
            assert n in IT and n not in ('NONE', 'OPENCHEST'), '%s: unknown item %s' % (where, n)
            objs.append((IT[n] | hide, lv, x, y))
    assert len(tcells) == len(L_['triggers']), 'level %d has %d trigger squares (S _ T W !) but %d entries in triggers' % (
        lv + 1, len(tcells), len(L_['triggers']))
    # one entry per S _ T W square, in reading order: an action, or a list of
    # actions all done together: ('toggle', g) ('open', g) ('close', g) with g a
    # gate number (H in reading order, from 0) or a list of them, ('tele', n)
    # to the n-th *, ('msg', line1, line2), ('arrow', damage), ('poison', HP)
    for (x, y), t in zip(tcells, L_['triggers']):
        where = 'level %d trigger at column %d, row %d' % (lv + 1, x, y)
        for a in (t if isinstance(t, list) else [t]):
            assert isinstance(a, tuple) and a, '%s: %r is not an action' % (where, a)
            if a[0] in ('toggle', 'open', 'close'):
                for g in (a[1] if isinstance(a[1], (list, tuple)) else [a[1]]):
                    assert 0 <= g < len(gates), '%s: gate %d, but the level has %d gates (H)' % (
                        where, g, len(gates))
                    gx, gy = gates[g]
                    trigs.append((lv, x, y, {'toggle': 1, 'open': 2, 'close': 3}[a[0]], gx, gy))
            elif a[0] == 'tele':
                assert 0 <= a[1] < len(dests), '%s: destination %d, but the level has %d (*)' % (
                    where, a[1], len(dests))
                dx, dy = dests[a[1]]
                trigs.append((lv, x, y, 4, dx, dy))
            elif a[0] == 'msg':
                trigs.append((lv, x, y, 5, len(wmsgs), 0))
                wmsgs.append((a[1], a[2]))
            elif a[0] in ('arrow', 'poison'):
                top = 100 if a[0] == 'arrow' else 255
                assert len(a) == 2 and isinstance(a[1], int) and 1 <= a[1] <= top, '%s: %r needs a number, 1-%d' % (where, a, top)
                trigs.append((lv, x, y, {'arrow': 6, 'poison': 7}[a[0]], a[1], 0))
            else:
                raise AssertionError('%s: unknown action %r (toggle, open, close, tele, msg, arrow, poison)' % (where, a[0]))

# stairs consistency
for lv in range(len(LEVELS) - 1):
    assert (lv, '>') in stairs and (lv + 1, '<') in stairs and stairs[(lv, '>')] == stairs[(lv + 1, '<')], \
        'level %d stairs down (>) at %s must be on the same square as level %d stairs up (<) at %s (column, row)' % (
            lv + 1, stairs.get((lv, '>')), lv + 2, stairs.get((lv + 1, '<')))
# pits must land on floor
for lv, rows in enumerate(grids):
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c == 'P':
                assert grids[lv + 1][y][x] not in '#SFAWXHDLYQ<>T', \
                    'level %d pit (P) at column %d, row %d falls onto %r on level %d: it needs floor there' % (
                        lv + 1, x, y, grids[lv + 1][y][x], lv + 2)

# connectivity check (treat all doors/gates/fake walls as passable)
for lv, rows in enumerate(grids):
    seen = set()
    sx = None
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c in '@<' and sx is None:
                sx = (x, y)
    if lv > 0:
        x0, y0 = stairs[(lv, '<')]
        sx = None
        for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
            if rows[y0 + dy][x0 + dx] == '.':
                sx = (x0 + dx, y0 + dy)
                break
    assert sx, 'level %d: the stairs up (<) at %s need a floor square (.) beside them' % (
        lv + 1, stairs.get((lv, '<')))
    q = deque([sx])
    seen.add(sx)
    walk = set('.@$*_!PDOLYQHXT') | set(MON)
    tele = {}
    for t in trigs:
        if t[0] == lv and t[3] == 4:
            tele[(t[1], t[2])] = (t[4], t[5])
    while q:
        x, y = q.popleft()
        if (x, y) in tele:
            n = tele[(x, y)]
            if n not in seen:
                seen.add(n)
                q.append(n)
            continue
        for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < 32 and 0 <= ny < 32 and (nx, ny) not in seen and rows[ny][nx] in walk:
                seen.add((nx, ny))
                q.append((nx, ny))
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c in '.$*_!' or c in MON:
                assert (x, y) in seen, ('unreachable', lv, x, y, c)

_main = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'main.asm')).read()
NOBJ, NMON, LVMON = (int(re.search(r'^%s\s*=\s*(\d+)' % k, _main, re.M).group(1))
                     for k in ('NOBJ', 'NMON', 'LVMON'))
assert len(objs) <= NOBJ - 16, ('%d objects; NOBJ in src\\main.asm (%d) must leave 16 free for '
                               'dropped items' % (len(objs), NOBJ))
assert len(mons) <= NMON, ('%d monsters; NMON in src\\main.asm is %d' % (len(mons), NMON))
NTRIG = len(trigs)
# random dungeons (src\\random.asm): the monsters from weak to strong, where each
# level starts to pick from them, and two things a level's chest may hold.
# A change here needs a new RD_VER in random.asm.
RD_KINDS = 5
rd_mon = sorted((k for k in range(1, len(MONSTERS) + 1) if k not in BOSSES), key=lambda k: (MONSTERS[k - 1]['xp'], MONSTERS[k - 1]['hp'], k))
RD_GEAR = [('LEATHER', 'LEATHER'), ('LEATHER', 'SWORD'), ('LEATHER', 'BOW'), ('SWORD', 'AXE'),
           ('CHAINMAIL', 'LEATHER'), ('LIFESCROLL', 'BOW'), ('CHAINMAIL', 'AXE'), ('CHAINMAIL', 'LIFESCROLL'),
           ('CHAINMAIL', 'AXE'), ('LIFESCROLL', 'CHAINMAIL'), ('CHAINMAIL', 'AXE'), ('LIFESCROLL', 'LIFESCROLL')]
NLEV = len(LEVELS)
DOOR_TYPES = (2, 3, 4, 14)      # T_DOORC T_DOORO T_LOCKED T_GATEC: the only
                                # cells that change in play, always to each other


def rle_encode(data):
    """(count 1..255, value) pairs, count 0 ends."""
    out, k = [], 0
    while k < len(data):
        n = 1
        while k + n < len(data) and data[k + n] == data[k] and n < 255:
            n += 1
        out += [n, data[k]]
        k += n
    return out + [0]


# one file per level: RLE map, RLE seeable-cell mask (128 bytes), then
# objects and monsters as (type, x, y)
maxdoor = 0
lvx = []
total = 0
budget = []                    # per level, for tools/budget.py
for lv in range(NLEV):
    cells = mapbytes[lv * 1024:(lv + 1) * 1024]
    assert not any(c & 0x80 for c in cells)
    maxdoor = max(maxdoor, sum(1 for c in cells if c & 15 in DOOR_TYPES))
    lo = [o for o in objs if o[1] == lv]
    lm = [m for m in mons if m[1] == lv]
    assert len(lm) <= LVMON, ('level %d has %d monsters; LVMON in src\\main.asm is %d'
                              % (lv + 1, len(lm), LVMON))
    kinds = sorted(set(m[0] for m in lm))
    print('level %2d monsters: %s' % (lv + 1, ' '.join(MONSTERS[k - 1]['name'] for k in kinds)))
    # seeable cells: open, or next to an open cell (8 neighbours). Only these
    # can be explored, so only their bits are kept for a visited level.
    def open_(x, y):
        return 0 <= x < 32 and 0 <= y < 32 and cells[y * 32 + x] & 15 != 1
    see = [open_(x, y) or any(open_(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1))
           for y in range(32) for x in range(32)]
    mask = [sum(128 >> j for j in range(8) if see[k * 8 + j]) for k in range(128)]
    lvx.append((sum(see) + 7) // 8)
    body = rle_encode(cells) + rle_encode(mask)
    body += [len(lo)] + [v for o in lo for v in (o[0], o[2], o[3])]
    body += [len(lm)] + [v for m in lm for v in (m[0], m[2], m[3])]
    assert len(body) <= 3072                    # loaded into VIEWBUF
    with open(os.path.join(OUT, 'ddlev%s.prg' % chr(97 + lv)), 'wb') as fh:
        fh.write(bytes([0, 0] + body))          # load address unused
    total += len(body)
    budget.append({'level': lv + 1, 'generated': bool(LEVELS[lv].get('generated')),
                   'file': len(body), 'doors': sum(1 for c in cells if c & 15 in DOOR_TYPES),
                   'objects': len(lo), 'monsters': len(lm),
                   'types': [MONSTERS[k - 1]['name'] for k in kinds], 'explored': lvx[-1],
                   'kinds': {MONSTERS[k - 1]['name']: sum(1 for m in lm if m[0] == k) for k in kinds},
                   'triggers': sum(1 for t in trigs if t[0] == lv),
                   'colours': [COLOUR_NAMES[lv_tint[lv] >> 4], COLOUR_NAMES[lv_tint[lv] & 15]]})
    print('level %d file: %d bytes, %d doors, %d objects, %d monsters'
          % (lv, len(body), sum(1 for c in cells if c & 15 in DOOR_TYPES), len(lo), len(lm)))

with open(os.path.join(OUT, 'levels.asm'), 'w') as fh:
    w = fh.write
    w('; generated levels (the maps, items and monsters are in the DDLEVn files)\n')
    # build.ps1 -Level n: a new game starts beside that level's stairs up
    start_dir, lv_ = 1, int(os.environ.get('DD_LEVEL') or 0)
    if lv_ > 1:
        assert lv_ <= len(LEVELS), 'there are only %d levels' % len(LEVELS)
        rows_ = LEVELS[lv_ - 1]['map']
        (ux, uy), = _find(LEVELS[lv_ - 1], '<')
        start_dir, x_, y_ = next((d, ux + dx, uy + dy) for d, (dx, dy) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0)))
                                 if rows_[uy + dy][ux + dx] not in '#')
        start = (lv_ - 1, x_, y_)
    w('BOSS_DROP = %d\n' % BOSS_DROP)
    w('START_LVL = %d\nSTART_X = %d\nSTART_Y = %d\n' % tuple(start))
    w('START_DIR = %d\n' % start_dir)
    w('NTRIG = %d\n' % NTRIG)
    w('NHID = %d\n' % len(hidden))
    if hidden:
        for name, k in (('ht_lvl', 0), ('ht_x', 1), ('ht_y', 2)):
            w(name + '\n' + asm_bytes([t[k] for t in hidden]) + '\n')
    w('NLEV = %d\n' % NLEV)
    w('MAXDOOR = %d                 ; most door/gate cells on one level\n' % max(maxdoor, 8))      # (8: RD_DOORS)
    offs = [sum(lvx[:k]) for k in range(NLEV + 1)]
    w('LVX_TOTAL = %d              ; explored bits of all levels (seeable cells only)\n' % offs[-1])
    w('lvx_lo  .byte ' + ','.join('<(lv_expl+%d)' % o for o in offs) + '\n')
    w('lvx_hi  .byte ' + ','.join('>(lv_expl+%d)' % o for o in offs) + '\n')
    w('lv_tint .byte ' + ','.join('$%02x' % t for t in lv_tint) + '  ; walls / floor colours\n')
    last_ = max(1, NLEV - 1)
    w('RD_NMON = %d\n' % len(rd_mon))
    w('rd_mon\n' + asm_bytes(rd_mon) + '\n')
    w('rd_mbase\n' + asm_bytes([round(k * (len(rd_mon) - RD_KINDS) / last_) for k in range(NLEV)]) + '\n')
    w('rd_gear\n' + asm_bytes([IT[n] for k in range(NLEV) for n in RD_GEAR[round(k * (len(RD_GEAR) - 1) / last_)]]) + '\n')
    for n, i in (('APPLE', 'APPLE'), ('BREAD', 'BREAD'), ('WATER', 'WATER'), ('TORCH', 'TORCH'), ('RED', 'REDPOTION'),
                 ('BLUE', 'BLUEPOTION'), ('CHEST', 'CHEST'), ('HEART', 'HEARTSTONE')):
        w('RI_%s = %d\n' % (n, IT[i]))
    w('doortype .byte ' + ','.join('1' if t in DOOR_TYPES else '0' for t in range(16)) + '\n')
    for name, k in (('tr_lvl', 0), ('tr_x', 1), ('tr_y', 2), ('tr_act', 3), ('tr_a1', 4),
                    ('tr_a2', 5)):
        w(name + '\n' + asm_bytes([t[k] for t in trigs]) + '\n')
    w('wmsg_lo\n        .byte ' + ','.join('<wmsg%d' % k for k in range(len(wmsgs) * 2)) + '\n')
    w('wmsg_hi\n        .byte ' + ','.join('>wmsg%d' % k for k in range(len(wmsgs) * 2)) + '\n')
    for k, (a, b) in enumerate(wmsgs):
        w('wmsg%d  .null "%s"\n' % (2 * k, a))
        w('wmsg%d  .null "%s"\n' % (2 * k + 1, b))
print('explored bits per level (bytes):', lvx, 'total', sum(lvx), 'instead of', 128 * NLEV)
import json  # noqa: E402
with open(os.path.join(OUT, 'budget.json'), 'w') as fh:
    json.dump({'levels': budget, 'objects': len(objs), 'NOBJ': NOBJ, 'monsters': len(mons),
               'NMON': NMON, 'LVMON': LVMON, 'MSLOTS': MSLOTS, 'maxdoor': maxdoor,
               'explored': sum(lvx), 'messages': len(wmsgs),
               'monster_types': [m['name'] for m in MONSTERS]}, fh, indent=1)
print('levels ok: objects', len(objs), 'monsters', len(mons), 'triggers', NTRIG,
      'level files', total, 'bytes')

# ---------------------------------------------------------------------------
# Floor item sprites: art (12 MC px wide, bottom aligned), three sizes each,
# plus screen positions and occluders for the squares straight ahead and
# one to each side (columns -1..1, depths 0..3).
# --- item art: tools/import_sprites.py rewrites this block ----------------
# ITEM_ART: up to 10 rows of 12 pixels each (drawn double height), on the floor.
# ITEM_SMALL: hand-drawn sprites (21 rows of 12) by size: 1 big at full height,
# 2 half, 3 third; sizes not listed are made from ITEM_ART.
# Entries for names not in ITEMS are pictures kept for items still to come.
ITEM_ART = {
    'DAGGER': ["....k.......", "....k.......", "cccckwwwww..", "cccckwwwwww.",
               "cccckwwwww..", "....k.......", "....k......."],
    'SWORD': ["..k.........", "..k.........", "cckwwwwwwww.", "cckwwwwwwwww",
              "cckwwwwwwww.", "..k.........", "..k........."],
    'AXE': ["........kkk.", "......kkwwkk", ".......kwwk.", "kkkkcckkwwkk",
            "kcccccccwwwc", ".....kkkwwkk"],
    'MACE': [".........kw.", "........kwwk", "cccccccckwww", "cccccccckwww",
             "........kwwk", ".........kw."],
    'STAFF': ["..........ww", "..........ww", "cccccccccccc", "cccccccccccc",
              "kkkkkkkkkkkk"],
    'BOW': ["...cccccc...", ".cc......cc.", "c..........c", "c..........c",
            "wwwwwwwwwwww"],
    'TORCH': [".........ww.", "........wwww", "........cwwc", ".........cc.",
              "ccccccccccc.", "cccccccc...."],
    'APPLE': ["......k.....", "......k.....", "....cc.cc...", "...ccccccc..",
              "..ccwcccccc.", "..cwwcccccc.", "..ccccccccc.", "..ccccccccc.",
              "...ccccccc..", "....ccccc..."],
    'BREAD': ["...cccccc...", ".cccwcccwcc.", "ccwcccwccccc", "cccccccccccc",
              "cccccccccccc", ".kkkkkkkkkk."],
    'WATER': ["..kk........", "..cc........", ".cccccc.....", "cccccccccc..",
              "ccwccccccccc", "cccccccccccc", ".cccccccccc.", "..kkkkkkkk.."],
    'IRONKEY': [".cccc.......", "cc..cc......", "cc..cccccccc", "cc..cccccccc",
                "cc..cc..c.c.", ".cccc...c.c."],
    'SKULLKEY': [".wwww.......", "wkwwkw......", "wwwwwwcccccc", ".wkkw.cccccc",
                 ".w..w...c.c.", "........c.c."],
    'REDPOTION': ["....kkkk....", ".....ww.....", ".....ww.....", "....wccw....",
                  "...wccccw...", "...wccccw...", "...wccccw...", "....wwww...."],
    'LEATHER': ["..cc....cc..", ".cccc..cccc.", "cccccccccccc", "cc.cccccc.cc",
                "...cccccc...", "...cwccwc...", "...cccccc...", "...cccccc..."],
    'CHAINMAIL': ["..cc....cc..", ".ckck..ckck.", "ckckckckckck", "cc.kckckc.cc",
                  "...ckckck...", "...kckckc...", "...ckckck...", "...kckckc..."],
    'HEARTSTONE': ["....wwww....", "...wccccw...", "..cccwwccc..", ".ccccwwcccc.",
                   ".cccccccccc.", "..cccccccc..", "...cccccc...", "....cccc....",
                   ".....cc....."],
    'CHEST': [".kkkkkkkkkk.", "kcccccccccck", "kcwccccccwck", "kkkkkkkkkkkk",
              "kcwcwkkwcwck", "kcccwkkwccck", "kcccccccccck", "kcwccccccwck",
              "kcwccccccwck", "kcccccccccck"],
    'OPENCHEST': [".kcccccccck.", ".kcccccccck.", "kkkkkkkkkkkk", "kkwkwwkwkwkk",
                  "kcwcwkkwcwck", "kcccwkkwccck", "kcccccccccck", "kcwccccccwck",
                  "kcwccccccwck", "kcccccccccck"],
    'LIFESCROLL': ["..kkkkkkkk..", ".kkkkkkkkk..", ".kccwwwwwkk.", ".kkkwkkkkwk.",
                   "..kwkkkkwk..", "..kwwwwwwk..", ".kwkkkkwk...", ".kwwwwwwk...",
                   "kcckkkkkkk..", ".kkkwcwck..."],
}
ITEM_ART['GOLDKEY'] = ITEM_ART['DRAGONKEY'] = ITEM_ART['IRONKEY']
ITEM_ART['BLUEPOTION'] = ITEM_ART['REDPOTION']
ITEM_ART['SLING'], ITEM_ART['WAND'] = ITEM_ART['BOW'], ITEM_ART['STAFF']      # (not seen on the X16)
ITEM_COL = {'DAGGER': 9, 'SWORD': 9, 'AXE': 9, 'MACE': 9, 'STAFF': 9, 'BOW': 9,
            'TORCH': 8, 'APPLE': 2, 'BREAD': 8, 'WATER': 9, 'IRONKEY': 12, 'GOLDKEY': 7,
            'SKULLKEY': 15, 'REDPOTION': 2, 'BLUEPOTION': 14, 'LEATHER': 9, 'CHAINMAIL': 15, 'HEARTSTONE': 10,
            'CHEST': 9, 'OPENCHEST': 9, 'LIFESCROLL': 7, 'DRAGONKEY': 2, 'SLING': 9, 'WAND': 14}
ITEM_SMALL = {
    ('AXE', 1): ["............", "............", "............", "............",
        "............", "............", "............", "............",
        "............", "............", "........kkk.", ".......kwwk.",
        "......kwwwwk", ".......kwwk.", ".......kwwk.", ".......kwwk.",
        "kkkkcckkwwkk", "kcccccccwwwc", "ckccckkcwwwc", ".....kkkwwkk",
        "........kk.."],
    ('CHEST', 1): ["............", "..kkkkkkkk..", ".kcccccccck.", "kcccccccccck",
        "kcwccccccwck", "kcwccccccwck", "kcwccccccwck", "kkkkkkkkkkkk",
        "kcwccwwccwck", "kcwcwkkwcwck", "kcccwkkwccck", "kcccwkkwccck",
        "kccccwwcccck", "kcccccccccck", "kcwccccccwck", "kcwccccccwck",
        "kcwccccccwck", "kcwccccccwck", "kcwccccccwck", "kcccccccccck",
        ".kkkkkkkkkk."],
    ('CHEST', 2): ["............", "............", "............", "............",
        "............", "............", "............", "............",
        "............", "............", "............", "...kcccck...",
        "...kwccck...", "...kwccck...", "...kwcwck...", "...kckkck...",
        "...kccwck...", "...kwccck...", "...kwccck...", "...kwccck...",
        "...kkkkkk..."],
    ('CHEST', 3): ["............", "............", "............", "............",
        "............", "............", "............", "............",
        "............", "............", "............", "............",
        "............", "............", "....kkkk....", "....wccc....",
        "....kkkk....", "....ckkc....", "....cccc....", "....wccc....",
        "....kcck...."],
    ('OPENCHEST', 1): ["..kkkkkkkk..", ".kcccccccck.", ".kcwwcccwck.", ".kcccccccck.",
        ".kcccccccck.", "kkkkkkkkkkkk", "kwkwwkkwwkwk", "kkwkwwkwkwkk",
        "kcwccwwccwck", "kcwcwkkwcwck", "kcccwkkwccck", "kcccwkkwccck",
        "kccccwwcccck", "kcccccccccck", "kcwccccccwck", "kcwccccccwck",
        "kcwccccccwck", "kcwccccccwck", "kcwccccccwck", "kcccccccccck",
        ".kkkkkkkkkk."],
    ('LIFESCROLL', 1): ["............", "............", "..kkkkkkkk..", "..kkkkkkkk..",
        ".kccwwwwwk..", ".kccwwwwwk..", ".kkkwkkkkwk.", ".kkkwkkkkwk.",
        "...kwwwwwwk.", "..kwkkkkwk..", "..kwkkkkwk..", "..kwwwwwwk..",
        "..kwwwwwwk..", ".kwkkkkwk...", ".kwkkkkwk...", ".kwwwwwwk...",
        ".kwwwwwwk...", "kcckkkkkkk..", "kcckkkkkkk..", ".kkkwcwck...",
        ".kkkwcwck..."],
    ('LIFESCROLL', 2): ["............", "............", "............", "............",
        "............", "............", "............", "............",
        "............", "............", "............", "....kkkk....",
        "...kcwwk....", "...kkkkkk...", "....kwwwk...", "....kkkk....",
        "....kwwk....", "...kkkkk....", "...kwwwk....", "...kkkkk....",
        "...kk..k...."],
}
# --- end of item art -------------------------------------------------------
for n, a in ITEM_ART.items():
    assert all(len(r) == 12 for r in a), n


ispr = []
for name in ITEMS[1:]:
    small = {f: ITEM_SMALL[(name, f)] for f in (1, 2, 3) if (name, f) in ITEM_SMALL}
    for view in item_views(ITEM_ART[name], small):
        ispr += sprite_bytes(view)

IART_H = 16         # typical art height used for placement / occlusion
ipos_x, ipos_y, iblk = [], [], []
for d in range(4):
    for i in (-1, 0, 1):
        z = d if d else 0.65
        s = 2 if d == 0 else 1                      # sprite expansion
        f = {0: 1, 1: 1, 2: 2, 3: 3}[d]
        hx = CX + F * i / z
        base = CY + F * 0.5 / z
        aw = 12 * 2 * s / f / 2                     # half art width in hires px
        ah = IART_H * s / f
        ok = (d == 0 and i == 0) or (d > 0 and hx - aw >= 0 and hx + aw <= 192)
        ok = ok and base <= 127
        if not ok:
            ipos_x.append(0)
            ipos_y.append(0)
            iblk.append([])
            continue
        ipos_x.append(int(round(hx - 12 * s + 24)))
        ipos_y.append(int(round(base - 21 * s + 50)))
        box = set((px, py) for px in range(int((hx - aw) / 2), int((hx + aw) / 2) + 1)
                  for py in range(int(base - ah), int(base) + 1) if 0 <= px < 96 and 0 <= py < 128)
        cands = []
        for (bi, bd), fp in footprint.items():
            if bd >= d or not fp or not box:
                continue
            cov = len(box & fp) / len(box)
            if cov >= 0.6:
                cands.append((-cov, bd, bd * 11 + bi + 5))
        cands.sort()
        iblk.append([c[2] for c in cands[:4]])

with open(os.path.join(OUT, 'items.asm'), 'w') as fh:
    w = fh.write
    w('; generated floor item sprites: per item big / half / third (3 x 64 bytes)\n')
    # store each 64-byte sprite from its first non-empty row only; the
    # engine clears the block and copies the rest (saves ~1.9 KB)
    offs, lens, data = [], [], []
    w('item_spr\n')
    for k in range(len(ispr) // 64):
        sp = ispr[k * 64:k * 64 + 63]
        r0 = next((r for r in range(21) if any(sp[r * 3:r * 3 + 3])), 20)
        offs.append(r0 * 3)
        lens.append(63 - r0 * 3)
        w('isp%d\n' % k + asm_bytes(sp[r0 * 3:]) + '\n')
        data += sp[r0 * 3:]
    # tables indexed by item * 3 + size (item 0 unused)
    w('isp_lo  .byte 0,0,0,' + ','.join('<isp%d' % k for k in range(len(offs))) + '\n')
    w('isp_hi  .byte 0,0,0,' + ','.join('>isp%d' % k for k in range(len(offs))) + '\n')
    w('isp_off .byte 0,0,0,' + ','.join('%d' % v for v in offs) + '\n')
    w('isp_len .byte 0,0,0,' + ','.join('%d' % v for v in lens) + '\n')
    print('item sprite data: %d bytes (was %d)' % (len(data), len(ispr)))
    w('it_spcol\n' + asm_bytes([0] + [ITEM_COL[n] for n in ITEMS[1:]]) + '\n')
    w('ipos_x\n' + asm_bytes(ipos_x) + '\n')
    w('ipos_y\n' + asm_bytes(ipos_y) + '\n')
    for k in range(4):
        w('ipos_b%d\n' % k + asm_bytes([(b[k] if len(b) > k else 0xff) for b in iblk]) + '\n')
print('item sprites:', len(ispr), 'bytes; positions', list(zip(ipos_x, ipos_y)), 'blockers', iblk)

# ---------------------------------------------------------------------------
# Monsters beside the squares straight ahead (left and right, 1-3 ahead):
# where their sprite goes, and which nearer squares hide which of its
# columns. One square ahead the middle picture is drawn at double size (the
# size of a close-up), two ahead at its own size, three ahead the far one.
# For each position: up to SM_MAX blockers, each a view-grid index (vg) and
# three AND masks for the sprite's row bytes (zero bits = hidden columns):
# a column is hidden if a solid blocker covers half of it or more.
SM_MAX = 8
sm_x, sm_y, sm_blk = [], [], []
for d in (1, 2, 3):
    for side in (-1, 1):
        ex = 2 if d == 1 else 1                     # sprite expansion
        hx = CX + F * side / d
        base = CY + F * 0.5 / d
        w, h = 24 * ex, 21 * ex                     # hires px, rows
        x0, top = hx - w / 2, base - h
        sm_x.append(int(round(x0 + 24)))
        sm_y.append(int(round(top + 50)))
        cols = []                                   # MC pixels of each sprite column
        for c in range(12):
            xa, xb = x0 + c * 2 * ex, x0 + (c + 1) * 2 * ex
            cols.append(set((int(hx_) // 2, y) for hx_ in range(int(xa), int(xb))
                            for y in range(max(0, int(top)), min(128, int(base)))
                            if 0 <= hx_ < 192))
        blk = []
        for (bi, bd), fp in footprint.items():
            if not fp or not (bd < d or (bd == d and abs(bi) < 1)):
                continue
            hide = [c for c in range(12) if cols[c] and len(cols[c] & fp) * 2 >= len(cols[c])]
            if not hide:
                continue
            masks = [0xff, 0xff, 0xff]
            for c in hide:
                masks[c // 4] &= ~(3 << (6 - 2 * (c % 4))) & 0xff
            blk.append((-len(hide), bd * 11 + bi + 5, masks))
        blk.sort()
        assert len(blk) <= SM_MAX, ('side monster blockers', d, side, len(blk))
        sm_blk.append([(v, m) for _, v, m in blk])
with open(os.path.join(OUT, 'sidemon.asm'), 'w') as fh:
    w = fh.write
    w('; generated: monsters on the side squares, positions 0-5 = (depth 1-3) x (left, right)\n')
    w('sm_x    .byte %s\n' % ','.join(str(v) for v in sm_x))
    w('sm_y    .byte %s\n' % ','.join(str(v) for v in sm_y))
    offs = [sum(len(b) for b in sm_blk[:k]) for k in range(7)]
    w('sm_b0   .byte %s           ; first blocker of each position (and the end)\n'
      % ','.join(str(o) for o in offs))
    allb = [b for bl in sm_blk for b in bl]
    w('sm_vg   .byte %s\n' % ','.join(str(v) for v, _ in allb))
    for k in range(3):
        w('sm_m%d   .byte %s\n' % (k, ','.join('$%02x' % m[k] for _, m in allb)))
print('side monsters: positions', list(zip(sm_x, sm_y)), 'blockers', [len(b) for b in sm_blk])
