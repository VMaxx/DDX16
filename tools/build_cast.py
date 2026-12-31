"""Textures and tables for the 3D view (src\\cast.asm).

The party always stands in the middle of a square and looks one of four ways,
so the rays of the 192 pixel columns are always the same: all their crossings
with the squares' sides are worked out here. The game only follows each one
until a square is solid.

Writes gen\\cast.bin (whole RAM banks), gen\\cast.asm (small tables) and
gen\\cast_preview.png (the textures). `main` lists the banks.

Colours: 32 (RAMPS) in 6 shades of distance. The textures
(art\\walls, see walls.py) are made of (ramp, brightness) pairs; the levels' own colours only change the palette.
"""
import os
import re
import struct
import sys
import zlib

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from walls import BLACK, FIXED, NAMES, RAMPS, load_all           # noqa: E402

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
GEN = os.path.join(ROOT, 'gen')
BANK, FIRST = 8192, 3                   # first bank (DATA_BANK in pack_data.py)
F = 64.0                                # as in build_data.py: 128 lines = 1 square at 0.5
COLS, DEPTH, SHADES = 192, 7, 6

# ---------------------------------------------------------------- colours
# the levels' colours (build_data.py's 'colours') as stone
TINT = [(0, 0, 0), (200, 200, 205), (152, 66, 54), (92, 150, 164), (122, 84, 142), (88, 122, 72), (74, 88, 152),
        (172, 150, 84), (166, 102, 54), (134, 100, 64), (172, 108, 94), (120, 120, 120), (140, 140, 140),
        (122, 166, 104), (112, 134, 186), (166, 163, 156)]
# brightness of the shades 0-5 (near to far) with full light and with the torch
# burnt out; as it burns down, the view goes from one to the other in 7 steps
# (`dark`, calc_light in src\game.asm)
FULL, OUT, DARKS = (1.00, .66, .36, .20, .10, .05), (.46, .18, .05, .0, .0, .0), 8
FADE = [tuple(a + (b - a) * d / (DARKS - 1) for a, b in zip(FULL, OUT)) for d in range(DARKS)]
C64 = [0x000, 0xfff, 0x733, 0x7ab, 0x739, 0x594, 0x338, 0xbc7,
       0x742, 0x440, 0xa76, 0x555, 0x777, 0xad8, 0x76b, 0xaaa]
def steps(rgb):
    """To VERA's 16 steps a channel. The middle channel is rounded and the others
    keep their distance from it, so that dark stone does not change its hue."""
    lo, mid, hi = np.argsort(rgb, kind='stable')
    m, out = int(round(rgb[mid])), [0, 0, 0]
    far = [max(1 if m and d > .1 * rgb[hi] else 0, int(round(d))) for d in (rgb[hi] - rgb[mid], rgb[mid] - rgb[lo])]
    out[mid], out[hi], out[lo] = min(15, m), min(15, m + far[0]), min(15, max(0, m - far[1]))
    return out


def view_colours(tint, dark):
    """[shade][colour] as VERA has them, 12 bits"""
    wall, floor = np.array(TINT[tint >> 4], float), np.array(TINT[tint & 15], float) * .72
    if tint & 15 in (11, 12):                   # grey floors: earth brown, to stand apart from the walls
        floor = np.array((138, 117, 92)) * (.62 if tint & 15 == 11 else .72)
    rgb = np.zeros((32, 3))
    for k in range(10):
        rgb[k] = wall * (.14 + 1.28 * (k + .3) / 10)
    for k in range(8):
        rgb[10 + k] = floor * (.14 + 1.28 * (k + .3) / 8)
    for k, c in FIXED.items():
        rgb[k] = c
    out = []
    for s in range(SHADES):
        out.append([r << 8 | g << 4 | b for r, g, b in (steps(c * FADE[dark][s] / 17) for c in rgb)])
    return out


def level_tints():
    text = open(os.path.join(GEN, 'levels.asm')).read()
    return [int(v, 16) for v in re.findall(r'\$([0-9a-f]{2})', re.search(
        r'^lv_tint\s+\.byte ([$0-9a-f,]+)', text, re.M).group(1))]


ALERT = 255                             # the map's red dots (split_geom.py), as bright in the dark


# Palette entries: 0 and 16n+3 belong to the text and map. The view has the first of the
# others: far away many of its colours are the same with only 16 steps a channel, and
# those that are so on every level, however far the torch is down, share an entry (black
# ones the text's black). The nearest shade keeps an entry for each colour: build_glide.py
# finds the next shade by it. All that is left is for the monsters and items (build_art.py).
def slots():
    looks = [view_colours(t, d) for t in sorted(set(level_tints())) for d in range(DARKS)]
    free = [e for e in range(1, 256) if e % 16 != 3 and e != ALERT]
    out, known = {}, {(0,) * len(looks): 3}
    for s in range(SHADES):
        for c in range(32):
            k = tuple(v[s][c] for v in looks) if s else c
            if k not in known:
                known[k] = free.pop(0)
            out[s, c] = known[k]
    return out, free


SLOT, LEFT = slots()


def entry(shade, colour):
    return 0 if colour == BLACK else SLOT[shade, colour]


ENTRY = np.array([[entry(s, c) if c < 32 else 0 for c in range(256)] for s in range(SHADES)], np.uint8)


def palette(tint, dark):
    pal = [0] * 256
    pal[ALERT] = 0xf22
    for n in range(16):
        pal[n * 16 + 3] = C64[n]
    for line in open(os.path.join(GEN, 'art_pal.txt')):     # the monsters and items (build_art.py)
        e, *c = map(int, line.split())
        r, g, b = steps(np.array(c) * FADE[dark][0] / 17)
        pal[e] = r << 8 | g << 4 | b
    for s, row in enumerate(view_colours(tint, dark)):
        for c, v in enumerate(row):
            assert SLOT[s, c] != 3 or v == 0
            pal[SLOT[s, c]] = v
    return b''.join(struct.pack('<H', v) for v in pal)


# what a map square (T_xx in main.asm) is: $80+n texture n of walls.NAMES, 1 pit, 2 plate,
# 3 teleporter, 4 its second picture, 5 open door or gate (cast.asm), 0 nothing
KIND = [0, 0x80, 0x81, 5, 0x82, 0x86, 0x87, 1, 2, 0x88, 3, 0x89, 0x8a, 0x80, 0x85, 0x8b]
# and every other half second
MOVES = {3: 4}
MOVES.update((0x80 + NAMES.index(n), 0x80 + NAMES.index(n + '2')) for n in ('fountain', 'shrine'))
KIND += [MOVES.get(k, k) for k in KIND]


# ------------------------------------------------------------ floor, ceiling
def band(z):
    return np.clip(np.floor(np.asarray(z) - .5), 0, SHADES).astype(int)


def flat_pictures(flat):
    """[background 128x192, pit 64x192, plate, teleporter, teleporter2], palette entries"""
    S = 4
    sub = (np.arange(128 * S) + .5) / S
    cs = (np.arange(COLS * S) + .5) / S
    yy, cc = np.meshgrid(sub, cs, indexing='ij')
    z = F * .5 / np.abs(yy - 64)
    x = (cc - 96) / F * z + .5
    fz = (z + .5) % 1
    u, v = (x % 1 * 64).astype(int), ((1 - fz) * 64).astype(int) % 64
    s = band(z[S // 2::S, S // 2::S])

    def shrink(val):
        return val.reshape(128, S, COLS, S).mean((1, 3))

    def index(ramp, val):
        base, n = RAMPS[ramp]
        c = base + np.clip((val * n).astype(int), 0, n - 1)
        return np.where(s < SHADES, ENTRY[np.minimum(s, 5), c], 0).astype(np.uint8)
    FLOOR, CEIL = flat['floor'][0], flat['ceiling'][0]
    up = yy < 64
    base = index('floor', shrink(np.where(up, CEIL.v[v, u], FLOOR.v[v, u])))
    out = [base]
    low = base[64:]
    xc, zc = (x % 1) - .5, fz - .5                      # from the square's centre
    # pit: follow the ray down into the hole to its far or side wall
    H = .37
    hole = (abs(xc) < H) & (abs(zc) < H)
    tz = (H - zc) / z                                   # to the far wall, in units of the ray
    a = xc / 1.0
    dx = (cc - 96) / F * z
    tx = np.where(dx > 0, (H - a) / np.maximum(dx, 1e-6), (-H - a) / np.minimum(dx, -1e-6))
    t = np.minimum(tz, tx)
    deep = .5 * t                                       # how far below the floor it hits
    along = np.where(tz < tx, a + dx * t, zc + z * t)
    brick = np.where((deep * 8 % 1 < .14) | ((along * 4 + np.floor(deep * 8) * .5) % 1 < .07), .1, 1.0)
    val = np.where(hole, np.clip(.62 - deep * 1.1, 0, 1) * brick * np.where(tz < tx, 1, .7), FLOOR.v[v, u])
    val = np.where(~hole & (abs(xc) < H + .05) & (abs(zc) < H + .05), .82, val)
    out.append(index('floor', shrink(val))[64:])
    # plate and teleporter: painted on the floor; what is not stone glows
    for n in ('plate', 'teleporter', 'teleporter2'):
        p, on = flat[n]
        pic = index('floor', shrink(np.where(up, CEIL.v[v, u], np.where(np.isin(p.r, ('floor', 'wall')), p.v, 0)[v, u])))
        c = p.colours(64)[v, u][S // 2::S, S // 2::S]
        glow = (on & ~np.isin(p.r, ('floor', 'wall')))[v, u][S // 2::S, S // 2::S] & (s < SHADES)
        pic = np.where(glow, ENTRY[np.clip(s - 1, 0, 5), c], pic)
        out.append(pic[64:].astype(np.uint8))
    return out, low


# ------------------------------------------------------------------- rays
WIDE = [int(1.5 * (d + .5) + .5) for d in range(DEPTH)]
OFFS = [sum(2 * w + 1 for w in WIDE[:d]) for d in range(DEPTH)]
GEND = sum(2 * w + 1 for w in WIDE)
MIPS = list(range(5, 35))                       # half heights drawn from 32 pixel textures (over 21: glide.asm)
FULL = list(range(21, 97))                      # ... and from 64 pixel ones
HALF = [0] + MIPS + FULL
NMIP = len(MIPS)


def rays():
    out = []
    for c in range(COLS):
        a = (c + .5 - 96) / F
        i = d = 0
        nf, ns, r = .5, .5 / abs(a), bytearray()
        while True:
            side = ns < nf
            z = ns if side else nf
            if side:
                i += 1 if a > 0 else -1
                ns += 1 / abs(a)
            else:
                d += 1
                nf += 1
            b = int(band(z))
            if b >= SHADES or d >= DEPTH:
                break
            n = min(96, max(5, int(round(F * .5 / z))))
            s = min(SHADES - 1, b + side)               # sides are a shade darker
            if side:                                    # u runs the same way on every face
                u = z % 1 - .5 if a < 0 else .5 - z % 1
            else:
                u = a * z + .5
            u = int(u % 1 * 64)
            if s < 2:
                q, x = 1 + NMIP + FULL.index(max(21, n)), u + 64 * s
            else:
                q, x = 1 + MIPS.index(min(21, n)), u // 2 + 32 * (s - 2)
                if n > 21:                              # only close to the party's own square
                    q, x = 1 + NMIP + FULL.index(n), u + 64
            assert abs(i) <= WIDE[d], (c, i, d)
            r += bytes([OFFS[d] + WIDE[d] + i, q, x])
        out.append(bytes(r) + bytes([GEND, 0, 0]))
    return out


def scalers():
    """6502 code for each half height: the texture column in tbuf -> VERA"""
    out = [None]
    for size, halves in ((32, MIPS), (64, FULL)):
        for n in halves:
            code, last = bytearray(), -1
            for y in range(max(0, n - 64), min(2 * n, n + 64)):
                v = int((y + .5) * size / (2 * n))
                if v != last:
                    code += bytes([0xad, (TBUF & 255) + v, TBUF >> 8])         # lda tbuf+v
                    last = v
                code += b'\x8d\x23\x9f'                         # sta VERA_D0
            out.append(bytes(code) + b'\x60')
    return out


OPEN = NAMES.index('open_door')
TBUF = 0x0700 + 0x80                            # cast.asm checks it


def main():
    data = bytearray()
    TEX, flat = load_all()
    names = {}

    def bank(name):
        data.extend(b'\0' * (-len(data) % BANK))
        names[name] = FIRST + len(data) // BANK

    bank('RAY_BANK')
    rl = []
    for r in rays():
        rl.append(0xa000 + len(data))
        data.extend(r)
    assert len(data) <= BANK, 'rays: %d' % len(data)
    bank('TEX_BANK')                            # a bank each: row v at v*128, shades 0 and 1
    cols = [t.colours(64) for _, t in TEX]
    on = TEX[OPEN][1].on                        # the open door: 0 is its opening, so black is
    on2 = on.reshape(32, 2, 32, 2).sum((1, 3)) >= 2     # entry 3, the text's

    def entries(k, s, c):
        e = ENTRY[s][c]
        return e if k != OPEN else np.where(on if len(c) == 64 else on2, np.where(e == 0, 3, e), 0).astype(np.uint8)
    for k, c in enumerate(cols):
        data.extend(np.concatenate([entries(k, 0, c), entries(k, 1, c)], 1).tobytes())
    bank('MIP_BANK')                            # two a bank: row v at v*256, shades 2-5
    small = [t.colours(32) for _, t in TEX]
    small += small[:len(small) % 2]             # (whole banks)
    for k in range(0, len(TEX), 2):
        data.extend(np.concatenate([entries(k + q, s, c) for q, c in enumerate(small[k:k + 2]) for s in range(2, 6)], 1).tobytes())
    pics, _ = flat_pictures(flat)
    bank('BG_BANK')                             # 128 bytes a column
    data.extend(pics[0].T.tobytes())
    bank('ALT_BANK')                            # 64 bytes a column, 1 1/2 banks each
    for p in pics[1:]:
        data.extend(p.T.tobytes())
    bank('SC_BANK')
    sc = [(0, 0)]
    sc += [None] * (len(HALF) - 1)

    def routines(which):
        for q, code in enumerate(scalers()):
            if q and (MIPS.index(21) + 1 < q <= NMIP) == which:
                if len(data) % BANK + len(code) > BANK:
                    data.extend(b'\0' * (-len(data) % BANK))
                sc[q] = FIRST + len(data) // BANK, 0xa000 + len(data) % BANK
                data.extend(code)
    routines(False)
    tints = level_tints()
    bank('PAL_BANK')                            # 512 bytes each: colours * 8 + darkness
    looks = sorted(set(tints))                  # (levels of the same colours share them)
    for t in looks:
        for dark in range(DARKS):
            data.extend(palette(t, dark))
    routines(True)                              # the glide's, where there is room
    data.extend(b'\0' * (-len(data) % BANK))
    open(os.path.join(GEN, 'cast.bin'), 'wb').write(data)

    def tab(name, vals):
        return name + '\n' + ''.join('        .byte %s\n' % ','.join('$%02x' % v for v in vals[k:k + 16])
                                     for k in range(0, len(vals), 16))
    with open(os.path.join(GEN, 'cast.asm'), 'w') as fh:
        w = fh.write
        w('; generated by build_cast.py\n')
        for n, v in names.items():
            w('%-8s = %d\n' % (n, v))
        w('CGDEPTH  = %d\nGEND     = %d\nNMIP     = %d\nTBUF     = $%04x\nOPEN_TEX = %d\n' % (DEPTH, GEND, NMIP, TBUF, OPEN))
        w(tab('cg_wide', WIDE))
        w(tab('pal_lvl', [looks.index(t) * DARKS for t in tints]))
        w(tab('cg_kind', KIND))
        w(tab('ray_lo', [v & 255 for v in rl]) + tab('ray_hi', [v >> 8 for v in rl]))
        w(tab('q_half', [min(64, n) for n in HALF]))
        w(tab('q_bank', [b for b, _ in sc]) + tab('q_lo', [v & 255 for _, v in sc]) + tab('q_hi', [v >> 8 for _, v in sc]))
        # columns of the open door: 5 if it has an opening, 0 if it is all wall
        w(tab('open64', np.where(on.all(0), 0, 5)) + tab('open32', np.where(on2.all(0), 0, 5)))
        w(tab('tex_move', [int(0x80 + k in MOVES or 0x80 + k in MOVES.values()) for k in range(128)]))
        w('vmap_hi .byte >V_MAPA, >V_MAPB\n')
    # the textures, 2x, for a look
    pal = palette(tints[0], 0)
    rgb = np.array([[(v >> 8 & 15) * 17, (v >> 4 & 15) * 17, (v & 15) * 17]
                    for v in struct.unpack('<256H', pal)], np.uint8)
    big = np.concatenate([np.concatenate([ENTRY[0][c] for c in (cols + [cols[0]] * 5)[k:k + 6]], 1) for k in (0, 6, 12)], 0)
    flat = np.concatenate([np.concatenate([pics[0], pics[0]], 1),
                           np.concatenate([pics[1], pics[2]], 1), np.concatenate([pics[3], pics[4]], 1)], 0)
    im = rgb[np.concatenate([big, flat], 0)].repeat(2, 0).repeat(2, 1)
    raw = b''.join(b'\0' + r.tobytes() for r in im)

    def chunk(t, c):
        return struct.pack('>I', len(c)) + t + c + struct.pack('>I', zlib.crc32(t + c))
    open(os.path.join(GEN, 'cast_preview.png'), 'wb').write(
        b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', im.shape[1], im.shape[0], 8, 2, 0, 0, 0))
        + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b''))
    print('view: %d banks (%s), %d crossings, %d squares seen'
          % (len(data) // BANK, ', '.join('%s %d' % (n[:-5].lower(), v) for n, v in names.items()),
             sum(len(r) // 3 for r in rays()), GEND))


if __name__ == '__main__':
    main()
