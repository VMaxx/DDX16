"""The monsters' and items' pictures for the game, from the PNG files in art\\.

Picks the 80 palette colours that suit all of them best (they can also use the
doors' and stairs' colours of the 3D view, black and white), darkens the far
views and writes
  gen\\art.bin          the pictures, column by column: lines to skip, count, a byte a pixel
  gen\\art.asm          where each is, its size and place
  gen\\art_pal.txt      the 80 colours, for build_cast.py's palettes
  gen\\art_preview.png  all of them in the final colours
A monster without a PNG file gets its C64 picture (monsters\\*.txt).
"""
import hashlib
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from artfile import ITEM_BOX, MON_BOX, is_boss, item_files, load, monster_files, write_png    # noqa: E402
from build_cast import C64, FADE, FIXED, LEFT, entry, steps                                # noqa: E402
from spritelib import read_monster                                                   # noqa: E402

GEN = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gen')
BANK = 8192
OWN = LEFT[:80]                         # the palette entries for these colours: what the view leaves free
BLACK, WHITE, GREY = 3, 1 * 16 + 3, 15 * 16 + 3
LIGHT = {'monster': (1, 1, .74, .50), 'item': (1, 1, .74, .50)}     # by distance: a little more than the walls get


def lab(rgb):
    """RGB 0-255 -> OKLab: distances as the eye sees them (hue counts more: few
    colours, and each monster should keep its own)"""
    c = np.asarray(rgb, float) / 255
    c = np.where(c > .04045, ((c + .055) / 1.055) ** 2.4, c / 12.92)
    m = c @ np.array([[.4122, .2119, .0883], [.5363, .6807, .2817], [.0515, .1074, .6300]])
    return np.cbrt(m) @ np.array([[.2105, 1.9780, .0259], [.7936, -2.4286, .7828], [-.0041, .4506, -.8087]]) * (1, 2.2, 2.2)


def c64_picture(name):
    d = os.path.join(GEN, '..', 'monsters')
    for f in sorted(os.listdir(d)):
        if f.endswith('.txt'):
            m = read_monster(os.path.join(d, f))
            if m['name'] == name:
                break
    c = C64[m['colour']]
    col = {'.': (0, 0, 0, 0), 'k': (0, 0, 0, 255), 'w': (255, 255, 255, 255),
           'c': ((c >> 8) * 17, (c >> 4 & 15) * 17, (c & 15) * 17, 255)}
    out = []
    for pic, box, step in ((m['picture'], 64, 1), (m.get('attack') or m['picture'], 64, 1), (m['picture'], 32, 2), (m['picture'], 32, 3)):
        a = np.array([[col[p] for p in r] for r in pic], np.uint8).repeat(2, 0).repeat(2, 1)[::-1][::step, ::step][::-1]
        full = np.zeros((64, box, 4), np.uint8)
        x = (box - a.shape[1]) // 2
        full[64 - a.shape[0]:, x:x + a.shape[1]] = a
        out.append(full)
    return out


def choose(pics, fixed, n):
    """n of VERA's 4096 colours that go with the fixed ones: as little squared error as
    possible, every monster and item counting the same. Starts with the ones that help
    most and then replaces them one by one while that helps. That takes a while, so the
    result is kept in gen\\art_pal.key until the pictures change."""
    weight = {}
    views = {}
    for name, _, _ in pics:
        views[name] = views.get(name, 0) + 1
    for name, rgb, on in pics:
        q = np.round(rgb[on] / 17).astype(int)
        for c, k in zip(*np.unique(q[:, 0] << 8 | q[:, 1] << 4 | q[:, 2], return_counts=True)):
            weight[int(c)] = weight.get(int(c), 0) + k / on.sum() / views[name]
    keys = np.array(sorted(weight))
    w = np.array([weight[k] for k in keys])
    key = hashlib.sha256(repr((2, n, fixed, [(int(k), round(float(v), 9)) for k, v in zip(keys, w)])).encode()).hexdigest()
    cache = os.path.join(GEN, 'art_pal.key')
    if os.path.exists(cache):
        old, *cols = open(cache).read().split()
        if old == key and len(cols) == n:
            return [tuple(int(d, 16) * 17 for d in c) for c in cols]
    print('choosing %d colours for the pictures ...' % n)
    pts = lab(np.stack([keys >> 8, keys >> 4 & 15, keys & 15], 1) * 17)
    grid = np.array([(r, g, b) for r in range(16) for g in range(16) for b in range(16)]) * 17
    miss = (((pts[:, None] - lab(grid)[None]) ** 2).sum(2) * w[:, None]).astype(np.float32)
    base = (((pts[:, None] - lab(fixed)[None]) ** 2).sum(2).min(1) * w).astype(np.float32)
    own = []
    for _ in range(n):
        m = np.minimum(base, miss[:, own].min(1)) if own else base
        own.append(int(np.minimum(m[:, None], miss).sum(0).argmin()))
    best = np.minimum(base, miss[:, own].min(1)).sum()
    for _ in range(3):
        before = best
        for i in range(n):
            m = np.minimum(base, miss[:, own[:i] + own[i + 1:]].min(1))
            c = np.minimum(m[:, None], miss).sum(0)
            if c.min() < best * (1 - 1e-6):
                own[i], best = int(c.argmin()), c.min()
        if best == before:
            break
    out = sorted((tuple(int(v) for v in grid[k]) for k in own), key=lambda c: lab(c)[0])
    open(cache, 'w').write(key + '\n' + ''.join('%x%x%x\n' % tuple(v // 17 for v in c) for c in out))
    return out


def boss_pictures(path):
    """the 4 big pictures, then the ones for 2 and 3 squares away"""
    big = load(path, (96,) * 4, 96)
    out = list(big)
    for size in (48, 36):
        k, n = size // 12, 96 // 12                         # 96 -> size: average n/k squares
        a = big[0].astype(float)
        rgb, on = a[..., :3], (a[..., 3] >= 128).astype(float)

        def up(m):
            return m.repeat(k, 0).repeat(k, 1).reshape((size, n, size, n) + m.shape[2:]).mean((1, 3))
        w = up(on)
        im = np.zeros((size, size, 4), np.uint8)
        im[..., :3] = np.round(up(rgb * on[..., None]) / np.maximum(w, .01)[..., None])
        im[..., 3] = 255 * (w >= .45)
        out.append(im)
    return out


def boss_file(ix, floor):
    """The 4 big pictures for things.asm: a column is two records, the first 64
    lines and the 32 below, each lines to skip, count, pixels. A record never
    crosses into another bank: 255 = go on in the next one."""
    data, table = bytearray(), []
    for p in ix:
        on = p > 0
        ys, xs = np.where(on.any(1))[0], np.where(on.any(0))[0]
        y0, x0, x1 = ys[0], xs[0], xs[-1] + 1
        table.append((len(data), x1 - x0, (x0 - 48) & 255, floor - y0))
        q = np.zeros((96, 96), np.uint8)
        q[:96 - y0] = p[y0:]
        for x in range(x1 - x0):
            for c in (q[:64, x0 + x], q[64:, x0 + x]):
                o = np.where(c)[0]
                a, n = (o[0], o[-1] + 1 - o[0]) if len(o) else (0, 0)
                rec = bytes([a, n]) + c[a:a + n].tobytes()
                if len(data) % BANK + len(rec) >= BANK:
                    data.append(255)
                    data.extend(b'\0' * (-len(data) % BANK))
                data.extend(rec)
    return data, table


def boss_place(big, small, table, data, nm):
    """gen\\boss.bin, and gen\\bossout.bin, the pictures it takes the place of
    while the party is on its level. Fills in table; returns lines for art.asm"""
    bd, bt = boss_file(big, 92)
    at = []
    for part, *_ in small:
        if len(bd) % BANK + len(part) > BANK:
            bd.extend(b'\0' * (-len(bd) % BANK))
        at.append(len(bd))
        bd.extend(part)
    nb = -(-len(bd) // BANK)
    bd.extend(b'\0' * (-len(bd) % BANK))
    kind, level, *there = (int(v) for v in open(os.path.join(GEN, 'boss.txt')).read().split())
    used = {t[0] for i, t in enumerate(table) if t and (i // 4 + 1 in there or i // 4 >= nm)}
    free = [b for b in range(len(data) // BANK - nb + 1) if not used & set(range(b, b + nb))]
    assert free, 'no %d banks of pictures that level %d can do without' % (nb, level + 1)
    b0 = free[0]
    print('boss: %d bytes, on level %d in the place of banks %d-%d of the pictures' % (sum(map(len, [bd])), level + 1, b0, b0 + nb - 1))
    k = (kind - 1) * 4
    table[k] = table[k + 1] = (b0, 0xa000, 1, 1, 0, 0)
    for j in (0, 1):
        table[k + 2 + j] = (b0 + at[j] // BANK, 0xa000 + at[j] % BANK) + small[j][1:]
    open(os.path.join(GEN, 'boss.bin'), 'wb').write(bd)
    open(os.path.join(GEN, 'bossout.bin'), 'wb').write(data[b0 * BANK:(b0 + nb) * BANK])
    out = 'PIC_BOSS = %d\nBOSS_LVL = %d\nBOSS_BANK = ART_BANK+%d\n' % (k, level, b0)
    for n, f in (('boss_bank', lambda t: 'BOSS_BANK+%d' % (t[0] // BANK)), ('boss_lo', lambda t: '$%02x' % (t[0] % BANK & 255)),
                 ('boss_hi', lambda t: '$%02x' % (0xa0 + (t[0] % BANK >> 8))), ('boss_w', lambda t: str(t[1])),
                 ('boss_x', lambda t: '$%02x' % t[2]), ('boss_t', lambda t: str(t[3]))):
        out += '%-9s .byte %s\n' % (n, ','.join(f(t) for t in bt))
    return out


def main():
    pics, names = [], []
    for kind, files, boxes, height in (('monster', monster_files(), MON_BOX, 64), ('item', item_files(), ITEM_BOX, 32)):
        for name, path in files:
            boss = kind == 'monster' and is_boss(path)
            if boss:
                views = boss_pictures(path)
            elif os.path.exists(path):
                views = load(path, boxes, height)
            else:
                assert kind == 'monster', '%s is missing: run tools\\draw_art.py' % path
                print('%s has no picture in art\\monsters: using the C64 one' % name)
                views = c64_picture(name)
            for v, k in zip(views, (1, 1, 1, 1, .74, .50) if boss else LIGHT[kind]):
                pics.append((np.clip(v[..., :3] * k, 0, 255), v[..., 3] >= 128))
                names.append((kind, name, boss))
    # what is there already: black, white, and the view's colours at full light
    fixed = [(BLACK, (0, 0, 0)), (WHITE, (255, 255, 255))] + [
        (entry(0, k), tuple(v * 17 for v in steps(np.array(c) * FADE[0][0] / 17))) for k, c in FIXED.items()]
    own = choose([(n[1], rgb, on) for (rgb, on), n in zip(pics, names)], [c for _, c in fixed], len(OWN))
    open(os.path.join(GEN, 'art_pal.txt'), 'w').write(''.join('%d %d %d %d\n' % ((e,) + c) for e, c in zip(OWN, own)))
    num = np.array([e for e, _ in fixed] + OWN, np.uint8)
    val = np.array([c for _, c in fixed] + own)
    vl = lab(val)

    data, table, index, big, small = bytearray(), [], [], [], []
    err = []
    for (rgb, on), (_, name, boss) in zip(pics, names):
        h, w = on.shape
        assert on.any(), 'an empty picture'
        d = ((lab(rgb)[:, :, None] - vl[None, None]) ** 2).sum(3)
        ix = np.where(on, num[d.argmin(2)], 0).astype(np.uint8)
        err.append(np.sqrt(d.min(2)[on]).mean())
        if boss and h == 96:
            big.append(ix)
            continue
        ys, xs = np.where(on.any(1))[0], np.where(on.any(0))[0]
        y0, y1, x0, x1 = ys[0], ys[-1] + 1, xs[0], xs[-1] + 1
        part = b''
        for x in range(x0, x1):                                 # a column: lines to skip, count, pixels
            c = np.where(on[y0:y1, x])[0]
            a, n = (c[0], c[-1] + 1 - c[0]) if len(c) else (0, 0)
            part += bytes([a, n]) + ix[y0 + a:y0 + a + n, x].tobytes()
        if boss:                                                # in its own file (boss_place)
            if h == 48:
                table += [None, None]
                index += [big[0][::2, ::2].repeat(2, 0).repeat(2, 1)[16:80, 16:80], big[3][16:80, 16:80]]
            table.append(None)
            small.append((part, x1 - x0, y1 - y0, (x0 - w // 2) & 255, h - y0 - 4 * h // 96))
            index.append(ix[-32:, (w - 32) // 2:(w + 32) // 2])
            index[-1] = np.pad(index[-1], ((32, 0), (0, 0)))
            continue
        if len(data) % BANK + len(part) > BANK:                 # none crosses into another bank
            data.extend(b'\0' * (-len(data) % BANK))
        table.append((len(data) // BANK, 0xa000 + len(data) % BANK, x1 - x0, y1 - y0, (x0 - w // 2) & 255, h - y0))
        data.extend(part)
        index.append(ix)
    data.extend(b'\0' * (-len(data) % BANK))
    open(os.path.join(GEN, 'art.bin'), 'wb').write(data)
    nm = len(monster_files())
    boss_asm = boss_place(big, small, table, data, nm) if big else 'PIC_BOSS = 255\n'

    def tab(label, vals):
        vals = list(vals)
        return label + '\n' + ''.join('        .byte %s\n' % ','.join('$%02x' % v for v in vals[k:k + 16])
                                      for k in range(0, len(vals), 16))
    # hit monsters flash white: every colour's stand-in
    flash = np.zeros(256, int)
    for e, l in zip(num, vl[:, 0]):
        flash[e] = e if l < .33 else GREY if l < .52 else WHITE
    with open(os.path.join(GEN, 'art.asm'), 'w') as fh:
        w = fh.write
        w('; generated by build_art.py: 4 pictures a monster (near, attack, 2 away, 3 away),\n'
          '; then 4 an item (own square, 1, 2, 3 away). pic_x: left edge from the middle;\n'
          '; pic_t: top edge above the floor\nPIC_ITEM = %d\n' % (nm * 4))
        w(boss_asm)
        w('pic_bank\n' + ''.join('        .byte %s\n' % ','.join('ART_BANK+%d' % t[0] for t in table[k:k + 8])
                               for k in range(0, len(table), 8)))
        for label, f in (('pic_lo', lambda t: t[1] & 255), ('pic_hi', lambda t: t[1] >> 8), ('pic_w', lambda t: t[2]),
                         ('pic_h', lambda t: t[3]), ('pic_x', lambda t: t[4]), ('pic_t', lambda t: t[5])):
            w(tab(label, (int(f(t)) for t in table)))
        w(tab('flashcol', (int(v) for v in flash)))
    # all of them, 3x
    rgb = np.full((256, 3), 60, np.uint8)
    rgb[num] = val
    rows = [np.concatenate(index[k:k + 4], 1) for k in range(0, len(index), 4)]
    ms = rows[:nm] + [np.zeros_like(rows[0])] * (-nm % 3)
    its = rows[nm:] + [np.zeros_like(rows[-1])] * (-(len(rows) - nm) % 4)
    a = np.concatenate([np.concatenate(ms[k:k + 3], 1) for k in range(0, len(ms), 3)], 0)
    b = np.concatenate([np.concatenate(its[k:k + 4], 1) for k in range(0, len(its), 4)], 0)
    b = np.pad(b, ((0, 0), (0, a.shape[1] - b.shape[1])))
    write_png(os.path.join(GEN, 'art_preview.png'), rgb[np.concatenate([a, b], 0)].repeat(3, 0).repeat(3, 1))
    print('pictures: %d monsters, %d items, %d banks, %d colours (room for %d), mean colour error %.3f'
          % (nm, len(rows) - nm, len(data) // BANK, len(OWN), len(LEFT), np.mean(err)))


if __name__ == '__main__':
    main()
