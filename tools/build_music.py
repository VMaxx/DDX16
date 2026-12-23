"""Arranges the three songs for the X16's sound chips: the YM2151 (8 FM
voices, with the instruments in the X16's ROM) and the VERA PSG (16 voices).

  music\\marche_funebre.mid -> gen\\song0.bin   game over (Chopin)
  music\\opening_02.mid     -> gen\\song1.bin   victory   (Fantasy Musica)
  music\\opening_03.mid     -> gen\\song2.bin   title     (Fantasy Musica)

Every MIDI channel has its own instrument and its own voices (SONGS below),
so all the parts play. The player is src\\music.asm. Song format:

  0      1: starts again at the end
  1-8    FM instruments (ROM patch numbers) of voices 0-7; 9-16 their pan
         (1 left, 2 right, 3 both)
  17-    16 bytes each for PSG voices 8-23: waveform and pulse width; attack,
         decay (volume steps per frame * 16); sustain level (0-63); release;
         pan (bits 7-6 right, left; bit 0 vibrato)
  113-   events:
         $00+v kc          FM note       $08+v lo hi   PSG note (v 0-15)
         $20+v             note off (v 0-23 from here on)
         $40+v n           attenuation (FM 0.75 dB, PSG 0.5 dB steps)
         $60+v n           FM pan        $68+v n       FM drum n
         $80+n             wait n+1 frames             $ff  end
"""
import math
import os
import struct
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
FPS = 25175000 / (800 * 525)            # VERA's frame rate

# PSG instruments: waveforms of the layers (a note takes a voice for each),
# attack s, decay s, sustain, release s, vibrato
PULSE, SAW, TRI = 0x00, 0x40, 0x80
PSG = {
    'strings':  dict(layers=[SAW | 63], a=0.10, d=1.5, s=56, r=0.45, vib=1),
    'strings2': dict(layers=[SAW | 63, SAW | 63], a=0.10, d=1.5, s=56, r=0.45, vib=1),
    'choir':    dict(layers=[TRI | 63, PULSE | 22], a=0.16, d=2.0, s=58, r=0.40, vib=1),
}
# Loudness of each instrument at full volume in dB, measured in the emulator
# (tools\music_levels.py), so the MIDI volumes come out as meant.
LEVEL = {}
LEVEL_FILE = os.path.join(ROOT, 'tools', 'music_levels.txt')
if os.path.exists(LEVEL_FILE):
    for line in open(LEVEL_FILE):
        if line.strip() and line[0] != '#':
            k, v = line.split()
            LEVEL[k] = float(v)
TARGET = -20.0                          # dB of a note at MIDI volume and velocity 127

# channel: (instrument, voices, pan, trim in dB). An FM instrument is a ROM
# patch number or 'drums'. Pan: L, R, C, or M = follow the MIDI pan.
SONGS = [
    ('song0.bin', 'marche_funebre.mid', False, {
        0: [(60, 1, 'C', 0), ('strings2', 1, 'W', -9)],       # French horn, strings
        1: [(57, 1, 'L', -2), ('strings2', 1, 'W', -11)],     # trombone
        2: [(58, 1, 'C', 4), (47, 1, 'R', 3)]}),             # tuba and timpani
    ('song1.bin', 'opening_02.mid', False, {
        0: [('strings2', 2, 'W', -2)],                        # tremolo strings
        9: [('drums', 2, 'C', 1)],
        2: [('choir', 6, 'W', -3)],
        4: [(105, 1, 'L', 1)],                                # banjo
        6: [(104, 1, 'R', 2)],                                # sitar
        8: [(70, 1, 'C', 2)],                                 # bassoon
        11: [(71, 2, 'R', 0)],                                # clarinet
        13: [(75, 1, 'L', 2)]}),                              # pan flute
    ('song2.bin', 'opening_03.mid', True, {
        0: [('choir', 3, 'W', -2)],
        2: [(3, 3, 'C', 1)],                                  # piano
        4: [('strings', 3, 'R', -4)],
        6: [(53, 2, 'C', 3)],                                 # low voices
        8: [(47, 2, 'C', 5)],                                 # timpani
        11: [('strings', 5, 'L', -4)],
        13: [(46, 1, 'M', 3)]}),                              # harp
]


def read(path):
    """-> [(seconds, order, kind, channel, a, b)]: note-ons, note-offs, controllers"""
    d = open(path, 'rb').read()
    n, div = struct.unpack('>HH', d[10:14])
    p, ev = 8 + struct.unpack('>I', d[4:8])[0], []

    def var(q):
        v = 0
        while True:
            v = v << 7 | d[q] & 127
            q += 1
            if d[q - 1] < 128:
                return v, q
    for _ in range(n):
        q = p + 8
        p = end = q + struct.unpack('>I', d[p + 4:p + 8])[0]
        t = st = 0
        while q < end:
            dt, q = var(q)
            t += dt
            if d[q] & 128:
                st = d[q]
                q += 1
            if st == 0xff:
                kind = d[q]
                ln, q = var(q + 1)
                if kind == 0x51:
                    ev.append((t, 0, 'tempo', 0, int.from_bytes(d[q:q + 3], 'big'), 0))
                q += ln
            elif st >= 0xf0:
                ln, q = var(q)
                q += ln
            elif st >> 4 in (12, 13):
                q += 1
            else:
                a, b, k, c = d[q], d[q + 1], st >> 4, st & 15
                q += 2
                if k == 9 and b:
                    ev.append((t, 3, 'on', c, a, b))
                elif k in (8, 9):
                    ev.append((t, 1, 'off', c, a, 0))
                elif k == 11 and a in (7, 10):
                    ev.append((t, 2, 'cc', c, a, b))
    ev.sort(key=lambda e: e[:2])
    out, last, sec, us = [], 0, 0.0, 500000
    for t, o, kind, c, a, b in ev:
        sec += (t - last) * us / 1e6 / div
        last = t
        if kind == 'tempo':
            us = a
        else:
            out.append((sec, o, kind, c, a, b))
    return out


def kc(note):
    """MIDI note -> YM2151 key code"""
    m = note - 13
    return (m // 12) << 4 | (0, 1, 2, 4, 5, 6, 8, 9, 10, 12, 13, 14)[m % 12]


def psg_freq(note, cents=0):
    return min(65535, round(440 * 2 ** ((note - 69 + cents / 100) / 12) * 131072 / 48828.125))


def rate(steps, secs):
    return max(1, min(255, round(steps * 16 / (secs * FPS))))


class Part:
    """one instrument of one channel, with its voices"""

    def __init__(self, inst, count, pan, trim, first, layers):
        self.inst, self.pan, self.trim, self.layers = inst, pan, trim, layers
        self.fm = not isinstance(inst, str) or inst == 'drums'
        self.slots = [dict(v=[first + k * layers + j for j in range(layers)], note=None, t=-1, vel=0)
                      for k in range(count)]


def arrange(events, conf, loop):
    parts, fm, psg = {}, 0, 8
    head = bytearray([1 if loop else 0] + [128] * 8 + [3] * 8)
    cols = [[0] * 16 for _ in range(6)]
    for ch, insts in conf.items():
        for inst, count, pan, trim in insts:
            if not isinstance(inst, str) or inst == 'drums':
                pt = Part(inst, count, pan, trim, fm, 1)
                for k in range(fm, fm + count):
                    head[1 + k] = 128 if inst == 'drums' else inst
                    head[9 + k] = {'L': 1, 'R': 2}.get(pan, 3)
                fm += count
            else:
                i = PSG[inst]
                nl = len(i['layers'])
                pt = Part(inst, count, pan, trim, psg, nl)
                for k in range(count * nl):
                    x = psg - 8 + k
                    side = {'L': 0x40, 'R': 0x80, 'C': 0xc0}.get(pan, 0x40 << (k % nl))
                    for c, v in zip(cols, (i['layers'][k % nl], rate(63, i['a']), rate(63, i['d'] * 4),
                                           i['s'], rate(63, i['r']), side | i['vib'])):
                        c[x] = v
                psg += count * nl
            parts.setdefault(ch, []).append(pt)
    assert fm <= 8 and psg <= 24, 'too many voices: FM %d, PSG %d' % (fm, psg - 8)
    for c in cols:
        head += bytes(c)

    vol, mpan = {c: 100 for c in range(16)}, {c: 64 for c in range(16)}
    level, pans = {}, {k: head[9 + k] for k in range(8)}
    out, frame, t0 = [], 0, None
    stolen = 0

    def set_level(pt, slot, ch):
        db = 40 * math.log10(max(1, slot['vel']) / 127) + 40 * math.log10(max(1, vol[ch]) / 127)
        att = LEVEL.get(str(pt.inst), TARGET) - TARGET - db - pt.trim
        att = max(0, min(127 if pt.fm else 63, round(att / (0.75 if pt.fm else 0.5))))
        for v in slot['v']:
            if level.get(v) != att:
                level[v] = att
                out.append((frame, bytes([0x40 + v, att])))

    for sec, _, kind, ch, a, b in events:
        if t0 is None:
            if kind == 'on':
                t0 = sec
            else:
                if kind == 'cc':
                    (vol if a == 7 else mpan)[ch] = b
                continue
        frame = round((sec - t0) * FPS)
        if kind == 'cc':
            (vol if a == 7 else mpan)[ch] = b
            for pt in parts.get(ch, []) if a == 7 else []:
                for s in pt.slots:
                    if s['note'] is not None:
                        set_level(pt, s, ch)
            continue
        for pt in parts.get(ch, []):
            if kind == 'off':
                held = [s for s in pt.slots if s['note'] == a]
                if held and pt.inst != 'drums':
                    s = min(held, key=lambda s: s['t'])
                    s['note'], s['t'] = None, frame
                    out += [(frame, bytes([0x20 + v])) for v in s['v']]
                elif held:
                    held[0]['note'] = None
                continue
            if any(s['note'] == a and s['t'] == frame for s in pt.slots):
                continue                        # the same note twice
            free = [s for s in pt.slots if s['note'] is None]
            stolen += not free
            s = min(free or pt.slots, key=lambda s: s['t'])
            s.update(note=a, t=frame, vel=b)
            set_level(pt, s, ch)
            if pt.fm:
                v = s['v'][0]
                if pt.pan == 'M':
                    p = 1 if mpan[ch] < 43 else 2 if mpan[ch] > 84 else 3
                    if pans[v] != p:
                        pans[v] = p
                        out.append((frame, bytes([0x60 + v, p])))
                out.append((frame, bytes([0x68 + v, a]) if pt.inst == 'drums' else bytes([v, kc(a)])))
            else:
                for j, v in enumerate(s['v']):
                    f = psg_freq(a, (5, -5)[j] if pt.layers == 2 else 0)
                    out.append((frame, bytes([v, f & 255, f >> 8])))
    data, now = bytearray(head), 0
    for f, b in out + [(frame + (30 if loop else 120), b'')]:
        while f > now:
            n = min(127, f - now)
            data.append(0x7f + n)
            now += n
        data += b
    data.append(0xff)
    return bytes(data), frame / FPS, fm, psg - 8, stolen


def main():
    for out, mid, loop, conf in SONGS:
        d, secs, fm, psg, stolen = arrange(read(os.path.join(ROOT, 'music', mid)), conf, loop)
        open(os.path.join(ROOT, 'gen', out), 'wb').write(d)
        print('%-20s %5d bytes, %.0f s, %d FM + %d PSG voices, %d notes cut short'
              % (mid, len(d), secs, fm, psg, stolen))


if __name__ == '__main__':
    main()
