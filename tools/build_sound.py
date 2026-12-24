"""The recorded sounds: sounds\\*.wav -> DDSOUND.BIN, for an X16 with 1 MB of RAM.

  build_sound.py DIR      writes DIR\\DDSOUND.BIN, or removes it if there are no sounds

A file is named after a monster (rat.wav or 01_rat.wav) or an effect (step.wav,
door.wav, ...: EFFECTS), or a monster's death (rat_death.wav), or sounds\names.txt
says what it is for. It becomes 8 bit mono. The sample rates are the first of RATES
at which all fit in the upper half of the RAM.

DDSOUND.BIN is loaded to bank 64 on (src\\x16.asm). Its first page:
  0  "DDS", 3     VERA's sample rates: 4 all but the deaths   5 deaths
                  6 the attack of a monster without a death sound, when it dies
then, by number of the effect (a monster's death: DEATH + its number):
  $10 bank (0: no recording)    $5a page in the bank    $a4 length in pages
"""
import glob
import os
import re
import struct
import sys

import numpy as np

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
SOUNDS = os.path.join(ROOT, 'sounds')
EFFECTS = ['step', 'bump', 'swing', 'hit', 'hurt', 'spell', 'door', 'pick', 'die', 'tele', 'click',  # SFX_
           'switch', 'locked', 'lockedchest', 'openchest', 'gate', 'unlock', 'drop',
           'fountain', 'shrine', 'arrow', 'gas']
FIRST, BANKS = 64, 64
# (all but the deaths, the deaths), times 48828 / 128 Hz: 42 16 kHz, 32 12 kHz, 21 8 kHz
RATES = ((42, 42), (42, 32), (42, 21), (32, 32), (32, 21), (21, 21))
DYING = .7                      # speed of the attack sound as a death
LONGEST = 255                   # pages
DEATH, NAMES = 48, 74           # SFX_DEATH in src\main.asm
missing = {}                    # {name: file} in names.txt that are not there
volume = {}                     # {name: 0-1}, from names.txt; 1 if not there


def key(name):
    """'Rat Death', rat-death -> rat_death"""
    return re.sub(r'[ _-]+', '_', name.strip()).lower()


def name_of(path):
    return key(re.sub(r'^\d+_', '', os.path.splitext(os.path.basename(path))[0]))


def wav_files():
    """{name: path}. names.txt comes before the files' own names"""
    out, given = {}, {}
    missing.clear(), volume.clear()
    names = os.path.join(SOUNDS, 'names.txt')
    if os.path.exists(names):
        for line in open(names):
            line = line.split('#')[0].strip()
            if line:
                assert line.count('=') == 1, 'sounds\\names.txt: "%s" is not "name = file"' % line
                n, f = (v.strip() for v in line.split('='))
                f, _, vol = (v.strip() for v in f.partition(','))
                ns = [key(v) for v in n.split(',')]     # "rat_death, bat_death = squeal.wav"
                if vol:
                    m = re.match(r'(\d+)\s*%$', vol)
                    assert m and 1 <= int(m.group(1)) <= 100, 'sounds\\names.txt: the volume in "%s" is not 1%% to 100%%' % line
                    volume.update({n: int(m.group(1)) / 100 for n in ns})
                f = f if f.lower().endswith('.wav') else f + '.wav'
                if not os.path.exists(os.path.join(SOUNDS, f)):
                    missing.update({n: f for n in ns})
                    continue
                given.update({n: os.path.join(SOUNDS, f) for n in ns})
    for f in sorted(glob.glob(os.path.join(SOUNDS, '*.wav'))):
        assert name_of(f) not in out, 'two sounds for %s: %s and %s' % (name_of(f), out[name_of(f)], f)
        out[name_of(f)] = f
    out.update(given)
    return out


def read_wav(path):
    """samples -1..1 in mono, rate"""
    d = open(path, 'rb').read()
    bad = os.path.basename(path) + ': '
    assert d[:4] == b'RIFF' and d[8:12] == b'WAVE', bad + 'not a WAV file'
    at, fmt, data = 12, None, None
    while at + 8 <= len(d):
        kind, n = d[at:at + 4], struct.unpack('<I', d[at + 4:at + 8])[0]
        if kind == b'fmt ':
            fmt = d[at + 8:at + 8 + n]
        elif kind == b'data':
            data = d[at + 8:at + 8 + n]
        at += 8 + n + (n & 1)
    assert fmt and data, bad + 'there is no sound in it'
    code, chans, rate, _, _, bits = struct.unpack('<HHIIHH', fmt[:16])
    if code == 0xfffe:
        code = struct.unpack('<H', fmt[24:26])[0]
    assert code in (1, 3), bad + 'it is compressed; save it as a PCM WAV'
    size = bits // 8
    data = data[:len(data) // (size * chans) * size * chans]
    if code == 3:
        x = np.frombuffer(data, {4: '<f4', 8: '<f8'}[size]).astype(float)
    elif size == 1:
        x = (np.frombuffer(data, np.uint8) - 128.0) / 128
    else:
        assert size in (2, 3, 4), bad + '%d bits a sample' % bits
        b = np.zeros((len(data) // size, 4), np.uint8)
        b[:, 4 - size:] = np.frombuffer(data, np.uint8).reshape(-1, size)
        x = b.reshape(-1).view('<i4') / 2.0 ** 31
    return x.reshape(-1, chans).mean(axis=1), rate


def resample(x, old, new):
    n = max(1, int(round(len(x) * new / old)))
    pad = np.concatenate([x, np.zeros(len(x))])         # (so the end does not wrap to the start)
    f = np.fft.rfft(pad)
    g = np.zeros(n + 1, complex)
    k = min(len(f), n + 1)
    g[:k] = f[:k]
    return np.fft.irfft(g, 2 * n)[:n] * (n / len(x))


def convert(path, code, vol=1):
    x, old = read_wav(path)
    x = x - x.mean()
    top = np.abs(x).max() if len(x) else 0
    assert top > 0, os.path.basename(path) + ': it is silent'
    loud = np.flatnonzero(np.abs(x) > top * .01)
    x = x[max(0, loud[0] - old // 500):loud[-1] + 1]    # no silence at either end
    rate = 48828.125 * code / 128
    x = resample(x, old, rate)
    if len(x) > LONGEST * 256:
        print('%s: only the first %.1f seconds are used' % (os.path.basename(path), LONGEST * 256 / rate))
        x = x[:LONGEST * 256]
    n = min(len(x), int(rate * .01))
    x[len(x) - n:] *= np.linspace(1, 0, n)              # ends without a click
    x = np.rint(x / np.abs(x).max() * 127 * vol).astype(np.int8).tobytes()
    return x + bytes(-len(x) % 256)


def effects():
    """{name: number of the effect} (gen\\monsters.asm has the monsters')"""
    s = open(os.path.join(ROOT, 'gen', 'monsters.asm')).read()
    ids = re.search(r'^mt_sfx\s+\.byte (.*)', s, re.M).group(1).split(',')[1:]
    out = {n: k for k, n in enumerate(EFFECTS)}
    for k, (n, i) in enumerate(zip(re.findall(r'^mn\d+\s+\.null "(.*)"', s, re.M), ids)):
        if '+' in i:
            out[key(n)] = len(EFFECTS) + int(i.split('+')[1])
            assert out[key(n)] < DEATH
        out[key(n) + '_death'] = DEATH + k
    return out


def main(out):
    out = os.path.join(out, 'DDSOUND.BIN')
    files, ids = wav_files(), effects()
    for n, f in missing.items():
        print('sounds: there is no %s for "%s" (sounds\\names.txt): it has the simple sound' % (f, n))
    for n in [n for n in files if n not in ids]:
        f = files.pop(n)
        assert name_of(f) == n, 'sounds\\names.txt: there is no monster or effect "%s". A death is "rat_death"; the effects are %s' % (
            n, ', '.join(EFFECTS))
        if f not in files.values():
            print('sounds: %s is not used (no monster or effect has that name; see sounds\\names.txt)' % os.path.basename(f))
    assert max(ids.values()) < NAMES
    if not files:
        if os.path.exists(out):
            os.remove(out)
        print('sounds: no recordings')
        return
    made = {}

    def sound(n, code):
        k = os.path.normcase(files[n]), code, volume.get(n, 1)
        if k not in made:
            made[k] = convert(*k)
        return made[k]
    deaths = [n for n in files if ids[n] >= DEATH]
    for code, dcode in RATES:
        snd = {n: sound(n, dcode if n in deaths else code) for n in files}
        size = 256 + sum(map(len, set(snd.values())))      # (a file used twice is there once)
        if size <= BANKS * 0x2000:
            break
    assert size <= BANKS * 0x2000, 'the sounds are too long: %dK, and there is room for 512K' % (size // 1024)
    head, data, where = bytearray(256), b'', {}
    head[:7] = b'DDS\3' + bytes([code, dcode, round(code * DYING)])
    for n, d in snd.items():
        at = where.setdefault(d, 256 + len(data))
        head[0x10 + ids[n]], head[0x5a + ids[n]] = FIRST + at // 0x2000, 0xa0 + at % 0x2000 // 256
        head[0xa4 + ids[n]] = len(d) // 256
        if at == 256 + len(data):
            data += d
    open(out, 'wb').write(bytes(head) + data)
    print('sounds: %d recordings at %d Hz, %dK of 512K' % (len(snd), 48828 * code // 128, size // 1024))
    if deaths:
        print('sounds: %d of them are deaths, at %d Hz' % (len(deaths), 48828 * dcode // 128))


if __name__ == '__main__':
    main(sys.argv[1])
