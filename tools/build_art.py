"""The monsters' and items' pictures for the game, from the PNG files in art\\.

Picks the 32 palette colours that suit all of them best (they can also use the
doors' and stairs' colours of the 3D view, black and white), darkens the far
views and writes
  gen\\art.bin          the pictures, column by column: lines to skip, count, a byte a pixel
  gen\\art.asm          where each is, its size and place
  gen\\art_pal.txt      the 32 colours, for build_cast.py's palettes
  gen\\art_preview.png  all of them in the final colours
A monster without a PNG file gets its C64 picture (monsters\\*.txt).
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from artfile import ITEM_BOX, MON_BOX, item_files, load, monster_files, write_png    # noqa: E402
from build_cast import C64, FADE, FIXED, entry, steps                                # noqa: E402
from spritelib import read_monster                                                   # noqa: E402

GEN = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gen')
BANK = 8192
OWN = [n * 16 + k for k in (4, 5) for n in range(16)]       # the palette entries for these colours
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


def choose(hist, fixed, n):
    """k-means: n colours that go with the fixed ones; hist = {rgb12: weight}"""
    keys = np.array(sorted(hist))
    w = np.array([hist[k] for k in keys]) ** .6
    pts = lab(np.stack([keys >> 8, keys >> 4 & 15, keys & 15], 1) * 17)
    fx = lab(fixed)
    cen = np.zeros((0, 3))
    for _ in range(n):                          # start with the worst served colours
        d = ((pts[:, None] - np.vstack([fx, cen])[None]) ** 2).sum(2).min(1)
        cen = np.vstack([cen, pts[(d * w).argmax()]])
    for _ in range(40):
        own = ((pts[:, None] - np.vstack([fx, cen])[None]) ** 2).sum(2).argmin(1) - len(fx)
        for k in range(n):
            s = own == k
            if s.any():
                cen[k] = np.average(pts[s], 0, w[s])
    grid = np.array([(r, g, b) for r in range(16) for g in range(16) for b in range(16)]) * 17
    gl, out = lab(grid), []
    for c in cen:                               # the nearest colours VERA has, all different
        for k in np.argsort(((gl - c) ** 2).sum(1)):
            if tuple(grid[k]) not in out:
                out.append(tuple(int(v) for v in grid[k]))
                break
    return sorted(out, key=lambda c: lab(c)[0])


def main():
    pics, names = [], []
    for kind, files, boxes, height in (('monster', monster_files(), MON_BOX, 64), ('item', item_files(), ITEM_BOX, 32)):
        for name, path in files:
            if os.path.exists(path):
                views = load(path, boxes, height)
            else:
                assert kind == 'monster', '%s is missing: run tools\\draw_art.py' % path
                print('%s has no picture in art\\monsters: using the C64 one' % name)
                views = c64_picture(name)
            for v, k in zip(views, LIGHT[kind]):
                pics.append((np.clip(v[..., :3] * k, 0, 255), v[..., 3] >= 128))
                names.append((kind, name))
    hist = {}
    for rgb, on in pics:
        q = np.round(rgb[on] / 17).astype(int)
        for c, n in zip(*np.unique(q[:, 0] << 8 | q[:, 1] << 4 | q[:, 2], return_counts=True)):
            hist[int(c)] = hist.get(int(c), 0) + int(n)
    # what is there already: black, white, and the view's colours at full light
    fixed = [(BLACK, (0, 0, 0)), (WHITE, (255, 255, 255))] + [
        (entry(0, k), tuple(v * 17 for v in steps(np.array(c) * FADE[0][0] / 17))) for k, c in FIXED.items()]
    own = choose(hist, [c for _, c in fixed], len(OWN))
    open(os.path.join(GEN, 'art_pal.txt'), 'w').write(''.join('%d %d %d %d\n' % ((e,) + c) for e, c in zip(OWN, own)))
    num = np.array([e for e, _ in fixed] + OWN, np.uint8)
    val = np.array([c for _, c in fixed] + own)
    vl = lab(val)

    data, table, index = bytearray(), [], []
    err = []
    for rgb, on in pics:
        h, w = on.shape
        assert on.any(), 'an empty picture'
        d = ((lab(rgb)[:, :, None] - vl[None, None]) ** 2).sum(3)
        ix = np.where(on, num[d.argmin(2)], 0).astype(np.uint8)
        err.append(np.sqrt(d.min(2)[on]).mean())
        ys, xs = np.where(on.any(1))[0], np.where(on.any(0))[0]
        y0, y1, x0, x1 = ys[0], ys[-1] + 1, xs[0], xs[-1] + 1
        part = b''
        for x in range(x0, x1):                                 # a column: lines to skip, count, pixels
            c = np.where(on[y0:y1, x])[0]
            a, n = (c[0], c[-1] + 1 - c[0]) if len(c) else (0, 0)
            part += bytes([a, n]) + ix[y0 + a:y0 + a + n, x].tobytes()
        if len(data) % BANK + len(part) > BANK:                 # none crosses into another bank
            data.extend(b'\0' * (-len(data) % BANK))
        table.append((len(data) // BANK, 0xa000 + len(data) % BANK, x1 - x0, y1 - y0, (x0 - w // 2) & 255, h - y0))
        data.extend(part)
        index.append(ix)
    data.extend(b'\0' * (-len(data) % BANK))
    open(os.path.join(GEN, 'art.bin'), 'wb').write(data)
    nm = len(monster_files())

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
    print('pictures: %d monsters, %d items, %d banks, mean colour error %.3f'
          % (nm, len(rows) - nm, len(data) // BANK, np.mean(err)))


if __name__ == '__main__':
    main()
