"""Picture helpers shared by build_data.py, dump_sprites.py and import_sprites.py.

Pictures are lists of strings, one character per C64 multicolour pixel:
  .  transparent      k  black ($d025)      c  own colour      w  white ($d026)
A sprite is 21 rows of 12 such pixels.
"""
import os

VAL = {'.': 0, 'k': 1, 'c': 2, 'w': 3}
CHR = '.kcw'


def sprite_bytes(grid):
    """21 rows x 12 pixels -> 64 bytes"""
    out = []
    for y in range(21):
        row = grid[y] if y < len(grid) else '.' * 12
        for b in range(3):
            v = 0
            for p in range(4):
                v |= VAL[row[b * 4 + p]] << (6 - 2 * p)
            out.append(v)
    out.append(0)
    return out


def sprite_rows(data):
    """64 bytes -> 21 rows x 12 pixels"""
    return [''.join(CHR[(data[y * 3 + b] >> (6 - 2 * p)) & 3] for b in range(3) for p in range(4))
            for y in range(21)]


# --- monsters: picture = 21 rows x 24 pixels ---------------------------------
def _pick(a, b):
    return b if b != '.' else a


def monster_mid(art):
    """automatic middle-distance view: half width"""
    return [''.join(_pick(r[2 * x], r[2 * x + 1]) for x in range(12)) for r in art]


def monster_far(art):
    """automatic far view: 8 x 14, centred, on the floor"""
    far = []
    for y in range(14):
        r = art[min(20, int(y * 21 / 14))]
        far.append(''.join(_pick(r[2 * x], r[2 * x + 1]) for x in range(12)))
    far = ['.' * 12] * 7 + far
    return ['..' + ''.join(r[int(x * 12 / 8)] for x in range(8)) + '..' for r in far]


def monster_sprites(art, mid=None, far=None):
    """near (4 sprites, double height), mid, far: 384 bytes"""
    tall = [r for r in art for _ in (0, 1)]          # 42 x 24
    spr = []
    for (y0, x0) in ((0, 0), (0, 12), (21, 0), (21, 12)):
        spr += sprite_bytes([row[x0:x0 + 12] for row in tall[y0:y0 + 21]])
    spr += sprite_bytes(mid or monster_mid(art))
    spr += sprite_bytes(far or monster_far(art))
    assert len(spr) == 384
    return spr


MONREC = 1024
"""a monster type in the cartridge: near/mid/far (384 bytes) at 0, the attack
pictures (384 bytes) at 384, then padding to 1024. Without a drawn attack
picture the game shows the normal one (the monster still lunges)."""


def monster_record(m):
    """the cartridge's 1024 bytes for one read_monster() dict"""
    atk = m.get('atkpic') or m['pic']
    rec = monster_sprites(m['pic'], m['mid'], m['far'])
    rec += monster_sprites(atk)
    return rec + [0] * (MONREC - len(rec))


FIELDS = ('name', 'letter', 'colour', 'hp', 'attack', 'defence', 'speed', 'xp')
SECTIONS = {'picture': 24, 'mid': 12, 'far': 12, 'attack': 24}  # width of each picture


# a monster's attack sound: "sound: <wave> <pitch> <sweep> <length> [attack decay]"
WAVES = {'triangle': 0x10, 'saw': 0x20, 'pulse': 0x40, 'noise': 0x80}
DECAY_MS = [6, 24, 48, 72, 114, 168, 204, 240, 300, 750, 1500, 2400, 3000, 9000, 15000, 24000]


def parse_sound(text, where):
    """'noise 12 -2 20 [0 6]' -> (wave, pitch, sweep, length, ad) for the effect tables"""
    p = text.split()
    assert len(p) in (4, 6) and p[0].lower() in WAVES, (
        '%s: sound is "<wave> <pitch> <sweep> <length>" and optionally "<attack> <decay>", '
        'wave one of %s: not "%s"' % (where, ', '.join(WAVES), text))
    try:
        n = [int(v) for v in p[1:]]
    except ValueError:
        raise AssertionError('%s: sound numbers must be whole numbers: "%s"' % (where, text))
    pitch, sweep, length = n[:3]
    assert 1 <= pitch <= 255, '%s: sound pitch is 1-255' % where
    assert -128 <= sweep <= 127, '%s: sound sweep is -128 to 127' % where
    assert 1 <= length <= 255, '%s: sound length is 1-255 frames' % where
    if len(n) == 5:
        attack, decay = n[3:]
        assert 0 <= attack <= 15 and 0 <= decay <= 15, '%s: sound attack and decay are 0-15' % where
    else:                                       # fade out over about the length
        attack, decay = 0, next(k for k, ms in enumerate(DECAY_MS) if ms >= length * 20 or k == 15)
    return WAVES[p[0].lower()], pitch, sweep & 255, length, attack << 4 | decay


def read_monster(path):
    """a monsters/*.txt file -> dict (pic, and mid/far when hand-drawn)"""
    info, pics, cur = {}, {}, None
    for line in open(path, encoding='utf-8'):
        line = line.rstrip()
        if not line or line.startswith('#'):
            continue
        key = line.rstrip(':').strip().lower()
        if line.endswith(':') and key in SECTIONS:
            cur = key
            pics[cur] = []
        elif cur:
            pics[cur].append(line)
        else:
            k, _, v = line.partition(':')
            info[k.strip().lower()] = v.strip()
    where = os.path.basename(path)
    for k in FIELDS:
        assert k in info, '%s: missing "%s:"' % (where, k)
    assert 'picture' in pics, '%s: missing "picture:"' % where
    for sec, pic in pics.items():
        w = SECTIONS[sec]
        assert len(pic) == 21, '%s: "%s" needs 21 rows, not %d' % (where, sec, len(pic))
        for r, row in enumerate(pic):
            assert len(row) == w, '%s: %s row %d is %d wide, not %d' % (where, sec, r + 1, len(row), w)
            bad = set(row) - set(VAL)
            assert not bad, '%s: %s row %d has %s (use . k c w)' % (where, sec, r + 1, ''.join(sorted(bad)))
    name = info['name'].upper()
    assert 1 <= len(name) <= 10, '%s: name must be 1-10 letters' % where
    nums = {k: int(info[k]) for k in FIELDS[2:]}
    assert 0 <= nums['colour'] <= 15, '%s: colour is 0-15' % where
    for k in FIELDS[3:]:
        assert 0 <= nums[k] <= 255, '%s: %s is 0-255' % (where, k)
    assert nums['speed'] >= 1 and nums['hp'] >= 1, '%s: hp and speed must be at least 1' % where
    letter = info['letter']
    assert len(letter) == 1 and letter.islower(), '%s: letter must be one lower-case letter' % where
    sound = parse_sound(info['sound'], where) if info.get('sound') else None
    return dict(nums, name=name, letter=letter, pic=pics['picture'], sound=sound,
                mid=pics.get('mid'), far=pics.get('far'), atkpic=pics.get('attack'), file=where)


def write_monster(path, colour, pic, mid, far, attack=None):
    """rewrite the colour and pictures of a monsters/*.txt file, keeping the rest"""
    keep = []
    for line in open(path, encoding='utf-8'):
        if line.rstrip().rstrip(':').strip().lower() in SECTIONS and line.rstrip().endswith(':'):
            break
        if line.lower().startswith('colour:'):
            line = 'colour:  %d\n' % colour
        keep.append(line)
    text = ''.join(keep).rstrip('\n') + '\n\npicture:\n' + '\n'.join(pic) + '\n'
    for sec, p in (('mid', mid), ('far', far), ('attack', attack)):
        if p:
            text += '\n%s:\n' % sec + '\n'.join(p) + '\n'
    open(path, 'w', encoding='utf-8').write(text)


# --- floor items: art = up to 10 rows x 12 pixels, drawn double height --------
def shrink(art, f):
    """Scale art by 1/f, keeping the dominant non-transparent colour per block."""
    h, w = len(art), 12
    nw, nh = max(1, round(w / f)), max(1, round(h / f))
    out = []
    for y in range(nh):
        row = ''
        for x in range(nw):
            cnt = {}
            tot = 0
            for sy in range(int(y * h / nh), max(int(y * h / nh) + 1, int((y + 1) * h / nh))):
                for sx in range(int(x * w / nw), max(int(x * w / nw) + 1, int((x + 1) * w / nw))):
                    tot += 1
                    c = art[sy][sx]
                    if c != '.':
                        cnt[c] = cnt.get(c, 0) + 1
            if cnt and sum(cnt.values()) * 3 >= tot:
                row += max(cnt, key=lambda k: (cnt[k], k == 'c'))
            else:
                row += '.'
        pad = (12 - nw) // 2
        out.append(('.' * pad + row + '.' * 12)[:12])
    return out


def bottom(art):
    return ['.' * 12] * (21 - len(art)) + art


def item_views(art, small=None):
    """big / half / third sprites (21 x 12 each).
    small: hand-drawn sprites by size, {1: big at full height, 2: half, 3: third}"""
    small = small or {}
    if small.get(1):
        big = small[1]
        tall = [r for r in big if r != '.' * 12] and big[next(i for i, r in enumerate(big) if r != '.' * 12):]
    else:
        tall = [r for r in art for _ in (0, 1)]      # MC pixels are 2:1
        big = bottom(tall)
    assert len(tall) <= 21
    return [big] + [small.get(f) or bottom(shrink(tall, f)) for f in (2, 3)]


# --- the item list ----------------------------------------------------------------
# ITEMS in tools/build_data.py is the one list of items. The PNG files are
# named after it: sprites/items/NN_<name>_<size>.png, the name in lower case
# unless it has a longer file name here.
ITEM_FILE = {'WATER': 'waterskin', 'IRONKEY': 'iron_key', 'GOLDKEY': 'gold_key',
             'SKULLKEY': 'skull_key', 'REDPOTION': 'red_vial', 'BLUEPOTION': 'blue_vial',
             'LEATHER': 'leathers'}


def item_stem(key):
    return ITEM_FILE.get(key, key.lower())


def read_items(build_data_path):
    """ITEMS from tools/build_data.py, without NONE"""
    import ast
    import re
    src = open(build_data_path, encoding='utf-8').read()
    m = re.search(r'^ITEMS = (\[.*?\])', src, re.M | re.S)
    return ast.literal_eval(m.group(1))[1:]
