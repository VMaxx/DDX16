"""On the X16 only read_png is still used (artfile.py, build_font.py). The rest is
the C64 version's importer: it needs that project's sprites folder and dump_sprites.py.

Bring edited sprite PNGs back into the game's sources.

  python tools\\import_sprites.py            update the sources
  python tools\\import_sprites.py --check    only report what would change

Edit the PNGs that tools\\dump_sprites.py writes to sprites\\, then run this. It updates the
sources, then redraws all the PNGs from them.

  sprites\\monsters\\<name>_near.png   -> the picture in monsters\\NN_<name>.txt
  sprites\\monsters\\<name>_mid.png    -> its "mid:" picture
  sprites\\monsters\\<name>_far.png    -> its "far:" picture
  sprites\\monsters\\<name>_attack.png -> its "attack:" picture (close-up size), shown
                                      while it attacks the party
  sprites\\items\\NN_<name>_big.png    -> ITEM_ART in tools\\build_data.py
  sprites\\items\\NN_<name>_half.png   -> ITEM_SMALL (half size)
  sprites\\items\\NN_<name>_third.png  -> ITEM_SMALL (third size)

A big item drawn in row pairs is stored as ITEM_ART (up to 10 rows, drawn
double height); one drawn row by row is kept at full height in ITEM_SMALL.
An NN_<name>_big.png with a number after the last item is kept as pictures
for an item still to come (it joins the game when the item is added).

The middle and far monster views and the half and third item sizes are made
from the close-up picture unless you draw them yourself; the attack picture
is the close-up itself until you draw one. If one of those PNGs
is unchanged, it stays automatic (and follows your close-up edits); if you
changed it, your drawing is kept from then on.

A <name>_near.png with no monsters\\*.txt to match becomes a new monster,
with stats to fill in.

Colours: a sprite has black, white and one colour of its own. Pixels are
matched to the nearest C64 colour: black -> k, white -> w, any other -> the
own colour (the most used one becomes the sprite's colour). Transparent
pixels, and pure magenta (255, 0, 255) for paint programs without
transparency, are see-through. Keep the PNG's scale (any whole-number scale
works) and paint in blocks: each pixel is two dots wide, and close-up monster
pixels and floor items are also two rows tall.
"""
import ast
import os
import re
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from spritelib import (monster_mid, monster_far, read_monster, write_monster,  # noqa: E402
                       item_views, item_stem, FIELDS)

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
SPR = os.path.join(ROOT, 'sprites')
MONDIR = os.path.join(ROOT, 'monsters')
BUILD_DATA = os.path.join(ROOT, 'tools', 'build_data.py')
PAL = [(0x00, 0x00, 0x00), (0xff, 0xff, 0xff), (0x96, 0x28, 0x2e), (0x5b, 0xd6, 0xce),
       (0x9f, 0x2d, 0xad), (0x41, 0xb9, 0x36), (0x27, 0x24, 0xc4), (0xef, 0xf3, 0x47),
       (0x9f, 0x48, 0x15), (0x5e, 0x35, 0x00), (0xda, 0x5f, 0x66), (0x47, 0x47, 0x47),
       (0x78, 0x78, 0x78), (0x91, 0xff, 0x84), (0x68, 0x64, 0xff), (0xae, 0xae, 0xae)]


class Problem(Exception):
    pass


# --- PNG reading ---------------------------------------------------------------
def read_png(path):
    """-> (width, height, rows of (r, g, b, a))"""
    d = open(path, 'rb').read()
    if d[:8] != b'\x89PNG\r\n\x1a\n':
        raise Problem('not a PNG file')
    p, idat, pal, trns = 8, b'', [], b''
    while p + 12 <= len(d):
        n, t = struct.unpack('>I4s', d[p:p + 8])
        c = d[p + 8:p + 8 + n]
        p += 12 + n
        if t == b'IHDR':
            w, h, bd, ct, _, _, il = struct.unpack('>IIBBBBB', c)
        elif t == b'PLTE':
            pal = [tuple(c[i:i + 3]) for i in range(0, n - 2, 3)]
        elif t == b'tRNS':
            trns = c
        elif t == b'IDAT':
            idat += c
        elif t == b'IEND':
            break
    if il:
        raise Problem('interlaced PNGs are not supported: save it without interlacing')
    ch = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ct]
    bits = ch * bd
    stride = (w * bits + 7) // 8
    bpp = max(1, bits // 8)
    raw = zlib.decompress(idat)
    rows, prev, q = [], bytearray(stride), 0
    for _ in range(h):
        f, line = raw[q], bytearray(raw[q + 1:q + 1 + stride])
        q += 1 + stride
        for i in range(stride):
            a = line[i - bpp] if i >= bpp else 0
            b = prev[i]
            c = prev[i - bpp] if i >= bpp else 0
            if f == 1:
                line[i] = (line[i] + a) & 255
            elif f == 2:
                line[i] = (line[i] + b) & 255
            elif f == 3:
                line[i] = (line[i] + (a + b) // 2) & 255
            elif f == 4:
                pp = a + b - c
                pa, pb, pc = abs(pp - a), abs(pp - b), abs(pp - c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        prev = line

        def sample(x, k):          # k-th channel of pixel x, scaled to 0-255
            if bd == 16:
                return line[(x * ch + k) * 2]
            if bd == 8:
                return line[x * ch + k]
            pos = x * bits
            v = (line[pos // 8] >> (8 - bd - pos % 8)) & ((1 << bd) - 1)
            return v if ct == 3 else v * 255 // ((1 << bd) - 1)
        px = []
        for x in range(w):
            if ct == 3:
                i = sample(x, 0)
                px.append(pal[i] + ((trns[i] if i < len(trns) else 255),))
            elif ct == 0:
                g = sample(x, 0)
                px.append((g, g, g, 255))
            elif ct == 4:
                g = sample(x, 0)
                px.append((g, g, g, sample(x, 1)))
            elif ct == 2:
                px.append((sample(x, 0), sample(x, 1), sample(x, 2), 255))
            else:
                px.append(tuple(sample(x, k) for k in range(4)))
        rows.append(px)
    return w, h, rows


def nearest(p):
    """RGBA -> '.', or a C64 colour index"""
    if p[3] < 128 or p[:3] == (255, 0, 255):
        return '.'
    return min(range(16), key=lambda i: sum((a - b) ** 2 for a, b in zip(p[:3], PAL[i])))


def decode(path, dots_w, rows_h, tall):
    """PNG -> (rows of '.kcw', {colour index: count}, notes).
    dots_w x rows_h is the picture size in screen dots at scale 1; each pixel
    is 2 dots wide, and 2 rows tall when tall is set."""
    w, h, px = read_png(path)
    if w % dots_w or h % rows_h or w // dots_w != h // rows_h:
        raise Problem('is %d x %d: it must be %d x %d times a whole number (keep the scale)'
                      % (w, h, dots_w, rows_h))
    s = w // dots_w
    cell = [[nearest(px[y * s + s // 2][x * s + s // 2]) for x in range(dots_w)] for y in range(rows_h)]
    ph, pw = (2 if tall else 1), 2
    out, colours, mixed = [], {}, 0
    for y in range(rows_h // ph):
        row = ''
        for x in range(dots_w // pw):
            vals = [cell[y * ph + j][x * pw + i] for j in range(ph) for i in range(pw)]
            solid = [v for v in vals if v != '.']
            if len(set(vals)) > 1:
                mixed += 1
            if not solid:
                row += '.'
                continue
            v = max(set(solid), key=solid.count)
            if v == 0:
                row += 'k'
            elif v == 1:
                row += 'w'
            else:
                row += 'c'
                colours[v] = colours.get(v, 0) + 1
        out.append(row)
    notes = ['%d pixel(s) were not painted as whole blocks; the main colour of each was used'
             % mixed] if mixed else []
    return out, colours, notes


def own_colour(old, *tallies):
    tot = {}
    for t in tallies:
        for k, v in t.items():
            tot[k] = tot.get(k, 0) + v
    if not tot:
        return old, []
    best = max(tot, key=tot.get)
    notes = ['it uses %d colours of its own; a sprite has one, so %d was used'
             % (len(tot), best)] if len(tot) > 1 else []
    return best, notes


def small_choice(png_rows, old_effective, old_override, new_auto):
    """unchanged PNG: keep what was there; edited: keep the drawing (unless it
    matches the automatic picture anyway)"""
    if png_rows is None or png_rows == old_effective:
        return old_override
    return None if png_rows == new_auto else png_rows


# --- monsters ------------------------------------------------------------------
def import_monsters(check):
    changes = []
    files = sorted(f for f in os.listdir(MONDIR) if f.endswith('.txt'))
    known = {}
    for f in files:
        m = read_monster(os.path.join(MONDIR, f))
        known[m['name'].lower()] = (os.path.join(MONDIR, f), m)
    pdir = os.path.join(SPR, 'monsters')
    if not os.path.isdir(pdir):
        return changes
    for f in sorted(os.listdir(pdir)):
        if not f.endswith('_near.png'):
            continue
        name = f[:-len('_near.png')]
        try:
            pic, c1, notes = decode(os.path.join(pdir, f), 48, 42, True)
            views = {}
            for tag, size in (('mid', (24, 21, False)), ('far', (24, 21, False)),
                              ('attack', (48, 42, True))):
                pth = os.path.join(pdir, '%s_%s.png' % (name, tag))
                views[tag] = decode(pth, *size) if os.path.exists(pth) else (None, {}, [])
                notes += ['%s: %s' % (tag, n) for n in views[tag][2]]
        except Problem as e:
            raise Problem('sprites\\monsters\\%s: %s' % (f, e))
        if name not in known:
            changes.append(new_monster(name, pic, c1, views, files, known, check))
            continue
        path, m = known[name]
        colour, cn = own_colour(m['colour'], c1, views['mid'][1], views['far'][1], views['attack'][1])
        mid = small_choice(views['mid'][0], m['mid'] or monster_mid(m['pic']), m['mid'], monster_mid(pic))
        far = small_choice(views['far'][0], m['far'] or monster_far(m['pic']), m['far'], monster_far(pic))
        atk = small_choice(views['attack'][0], m['atkpic'] or m['pic'], m['atkpic'], pic)
        what = [w for w, a, b in (('close-up', pic, m['pic']), ('mid', mid, m['mid']),
                                  ('far', far, m['far']), ('attack', atk, m['atkpic']),
                                  ('colour', colour, m['colour'])) if a != b]
        if what:
            if not check:
                write_monster(path, colour, pic, mid, far, atk)
            changes.append('%s: %s%s' % (os.path.basename(path), ', '.join(what),
                                         ''.join('\n    note: ' + n for n in notes + cn)))
    return changes


def new_monster(name, pic, c1, views, files, known, check):
    if not re.fullmatch(r'[a-z][a-z ]{0,9}', name):
        raise Problem('sprites\\monsters\\%s_near.png: a new monster needs a name of 1-10 '
                      'letters (the file name before _near.png)' % name)
    used = {m['letter'] for _, m in known.values()}
    letter = next((c for c in 'abcdefghijklmnopqrstuvwxyz' if c not in used), None)
    if letter is None or len(files) >= 26:
        raise Problem('no room for another monster type (26 at most)')
    colour, _ = own_colour(12, c1, views['mid'][1], views['far'][1])
    num = max([int(f[:2]) for f in files if f[:2].isdigit()] + [0]) + 1
    path = os.path.join(MONDIR, '%02d_%s.txt' % (num, name.replace(' ', '_')))
    head = ''
    if files:                          # the explanation at the top of the others
        for line in open(os.path.join(MONDIR, files[0]), encoding='utf-8'):
            if not line.startswith('#'):
                break
            head += line
        head = re.sub(r'DDMON[A-Z]', 'DDMON%s' % chr(64 + num), head)
    if not check:
        with open(path, 'w', encoding='utf-8') as fh:
            fh.write(head + '\nname:    %s\nletter:  %s\ncolour:  %d\nhp:      30\nattack:  8\n'
                     'defence: 10\nspeed:   45\nxp:      25\n\npicture:\n' % (name.upper(), letter, colour))
        mid = views['mid'][0] if views['mid'][0] not in (None, monster_mid(pic)) else None
        far = views['far'][0] if views['far'][0] not in (None, monster_far(pic)) else None
        atk = views['attack'][0] if views['attack'][0] not in (None, pic) else None
        write_monster(path, colour, pic, mid, far, atk)
    return ('%s: NEW monster %s (map letter %s); its stats are placeholders, edit them'
            % (os.path.basename(path), name.upper(), letter))


# --- floor items -----------------------------------------------------------------
BLOCK_START = '# --- item art: tools/import_sprites.py rewrites this block'
BLOCK_END = '# --- end of item art'


def item_block(src):
    a = src.index(BLOCK_START)
    a = src.index('\n', a) + 1
    while src[a] == '#':                       # keep the comment lines under the marker
        a = src.index('\n', a) + 1
    b = src.index(BLOCK_END)
    ns = {}
    exec(src[a:b], ns)
    m = re.search(r'^ITEMS = (\[.*?\])', src, re.M | re.S)
    return a, b, ns['ITEM_ART'], ns['ITEM_COL'], ns['ITEM_SMALL'], ast.literal_eval(m.group(1))


def big_to_art(rows):
    """21 x 12 sprite rows (bottom aligned, rows doubled) -> art rows"""
    while rows and rows[0] == '.' * 12:
        rows = rows[1:]
    art, lossy = [], False
    for k in range(len(rows), 0, -2):
        pair = rows[max(0, k - 2):k]
        if len(pair) == 2 and pair[0] != pair[1]:
            lossy = True
        art.insert(0, ''.join(a if a != '.' else b for a, b in zip(pair[0], pair[-1])))
    return art, lossy


def fmt_rows(rows, indent):
    parts = ['"%s"' % r for r in rows]
    lines = [', '.join(parts[k:k + 4]) for k in range(0, len(parts), 4)]
    return '[' + (',\n' + ' ' * indent).join(lines) + ']'


def write_block(art, col, small, items):
    names = items + [n for n in art if n not in items]       # pictures for items to come last
    out = ['ITEM_ART = {\n']
    alias = []
    for n in names:
        same = next((o for o in names[:names.index(n)] if art[o] == art[n]), None)
        if same:
            alias.append("ITEM_ART['%s'] = ITEM_ART['%s']\n" % (n, same))
        else:
            out.append("    '%s': %s,\n" % (n, fmt_rows(art[n], len(n) + 9)))
    out.append('}\n')
    out += alias
    out.append('ITEM_COL = {' + ',\n            '.join(
        ', '.join("'%s': %d" % (n, col[n]) for n in names[k:k + 6]) for k in range(0, len(names), 6)) + '}\n')
    if small:
        out.append('ITEM_SMALL = {\n')
        for (n, f), rows in sorted(small.items(), key=lambda kv: (names.index(kv[0][0]), kv[0][1])):
            out.append("    ('%s', %d): %s,\n" % (n, f, fmt_rows(rows, 8)))
        out.append('}\n')
    else:
        out.append('ITEM_SMALL = {}\n')
    return ''.join(out)


def item_files(pdir, items):
    """(number, key, file stem) for every NN_<name>_big.png: the game's items in
    order, then pictures for items still to come (key: name in capitals)"""
    known = {n: (k, item_stem(k)) for n, k in enumerate(items, 1)}
    out = []
    for f in sorted(os.listdir(pdir)):
        m = re.fullmatch(r'(\d\d)_([a-z0-9_]+)_big\.png', f)
        if not m:
            continue
        n, dname = int(m.group(1)), m.group(2)
        if n in known and known[n][1] == dname:
            out.append((n, known[n][0], dname))
        elif n in known:
            raise Problem('sprites\\items\\%s: number %02d is the %s; a new item needs a number '
                          'after %02d' % (f, n, known[n][1], len(items)))
        else:
            out.append((n, dname.upper().replace('_', ''), dname))
    return out


def import_items(check):
    changes = []
    pdir = os.path.join(SPR, 'items')
    if not os.path.isdir(pdir):
        return changes
    src = open(BUILD_DATA, encoding='utf-8').read()
    a, b, art, col, small, items = item_block(src)
    items = items[1:]                                   # without NONE
    new_art, new_col, new_small = dict(art), dict(col), dict(small)
    for n, key, dname in item_files(pdir, items):
        base = os.path.join(pdir, '%02d_%s_' % (n, dname))
        try:
            big, c1, notes = decode(base + 'big.png', 24, 21, False)
            got = {}
            for f, tag in ((2, 'half'), (3, 'third')):
                got[f] = decode(base + tag + '.png', 24, 21, False) if os.path.exists(base + tag + '.png') \
                    else (None, {}, [])
                notes += ['%s: %s' % (tag, x) for x in got[f][2]]
        except Problem as e:
            raise Problem('sprites\\items\\%02d_%s: %s' % (n, dname, e))
        if all(r == '.' * 12 for r in big):
            raise Problem('sprites\\items\\%02d_%s_big.png: the picture is empty' % (n, dname))
        new = key not in art
        old_small = {f: small[(key, f)] for f in (1, 2, 3) if (key, f) in small}
        a_new, lossy = big_to_art(big)
        if lossy or len(a_new) > 10:      # not drawn in row pairs: keep it at full height
            a_new = a_new[-10:]
            full = big
        else:
            full = None
        if new:
            old_views = [None, None, None]
            old_small = {}
        else:
            old_views = item_views(art[key], old_small)
        new_auto = item_views(a_new, {1: full} if full else None)
        colour, cn = own_colour(col.get(key, 9), c1, got[2][1], got[3][1])
        what = []
        if new or big != old_views[0]:
            new_art[key] = a_new
            new_small.pop((key, 1), None)
            if full:
                new_small[(key, 1)] = full
            what.append('big' + (' (full height)' if full else ''))
        for f, tag in ((2, 'half'), (3, 'third')):
            keep = small_choice(got[f][0], old_views[f - 1], old_small.get(f), new_auto[f - 1])
            if keep != old_small.get(f):
                what.append(tag)
            new_small.pop((key, f), None)
            if keep:
                new_small[(key, f)] = keep
        if colour != col.get(key):
            what.append('colour')
        new_col[key] = colour
        if what:
            head = ('NEW item %s (%02d): pictures kept for when the item is added to the game; '
                    % (key, n)) if new else 'item %s: ' % key
            changes.append(head + ', '.join(what) + ''.join('\n    note: ' + x for x in notes + cn))
    if changes and not check:
        src = src[:a] + write_block(new_art, new_col, new_small, items) + src[b:]
        open(BUILD_DATA, 'w', encoding='utf-8').write(src)
    return changes


def main():
    check = '--check' in sys.argv[1:]
    try:
        changes = import_monsters(check) + import_items(check)
    except (Problem, AssertionError) as e:
        print('import_sprites: %s' % e)
        print('nothing was changed' if check else 'stopped there; files already updated stay updated')
        return 1
    if not changes:
        print('import_sprites: the PNGs match the sources; nothing to do')
        return 0
    print('import_sprites: %s' % ('would change' if check else 'updated'))
    for c in changes:
        print('  ' + c)
    if not check:
        refresh()
    return 0


def refresh():
    """rebuild the generated data and redraw every PNG, so automatic mid / far /
    half / third views follow the new pictures (and a second run finds nothing)"""
    import subprocess
    tools = os.path.dirname(os.path.abspath(__file__))
    for cmd in ([sys.executable, os.path.join(tools, 'build_data.py'), os.path.join(ROOT, 'gen')],
                [sys.executable, os.path.join(tools, 'dump_sprites.py'), '--force']):  # all imported
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode:
            print('import_sprites: %s failed:\n%s' % (os.path.basename(cmd[1]), (r.stdout + r.stderr)[-1500:]))
            return
    print('PNGs in sprites\\ redrawn from the new sources; run build.ps1 to put them in the game')


if __name__ == '__main__':
    sys.exit(main())
