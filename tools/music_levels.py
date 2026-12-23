"""Measures how loud each instrument in build_music.py's SONGS really is.

  music_levels.py song N          (N = 0, 1) writes gen\\song2.bin: half of the
                                  instruments, one note a second at full volume
  music_levels.py read 0.WAV 1.WAV  reads the two recordings, checks the pitches
                                  and writes tools\\music_levels.txt

After each "song": pack_data.py dir, assemble, pack_data.py FOLDER, and
tools\\test.ps1 -Wav -Build FOLDER.
"""
import math
import os
import statistics
import sys
import wave

import build_music as bm

STEP = 60                       # frames from note to note


def notes():
    """[(instrument, median note)] of everything the songs use"""
    use = {}
    for _, mid, _, conf in bm.SONGS:
        ev = bm.read(os.path.join(bm.ROOT, 'music', mid))
        for ch, insts in conf.items():
            for inst, *_ in insts:
                use.setdefault(inst, []).extend(e[4] for e in ev if e[2] == 'on' and e[3] == ch)
    return sorted(((i, statistics.mode(n) if i == 'drums' else statistics.median_low(n)) for i, n in use.items()), key=str)


def part(n):
    """the instruments of recording n: six FM ones and either the PSG or the drums"""
    use = notes()
    fm = [u for u in use if not isinstance(u[0], str)]
    return fm[n * 6:n * 6 + 6] + [u for u in use if isinstance(u[0], str) and (u[0] == 'drums') == (n == 1)]


LEAD = 120                      # frames of silence first, while the picture loads


def song(n):
    bm.LEVEL.clear()
    head = bytearray([0] + [128] * 8 + [3] * 8 + [0] * 96)
    body, fm, psg = bytearray([0x7f + LEAD]), 0, 0
    for inst, note in part(n):
        if inst in bm.PSG:
            d = bm.arrange([(0, 3, 'on', 0, note, 127), (0.7, 1, 'off', 0, note, 0)],
                           {0: [(inst, 1, 'C', 0)]}, False)[0]
            nl = len(bm.PSG[inst]['layers'])
            for j in range(nl):
                for t in range(6):
                    head[17 + 16 * t + psg + j] = d[17 + 16 * t + j]
                f = bm.psg_freq(note, (5, -5)[j] if nl == 2 else 0)
                body += bytes([8 + psg + j, f & 255, f >> 8])
            body.append(0x7f + 42)
            body += bytes(0x28 + psg + j for j in range(nl))
            psg += nl
        else:
            v = 7 if inst == 'drums' else fm
            fm += 1
            if inst == 'drums':
                body += bytes([0x68 + v, note])
            else:
                head[1 + v] = inst
                body += bytes([v, bm.kc(note)])
            body += bytes([0x7f + 42, 0x20 + v])
        body.append(0x7f + STEP - 42)
    open(os.path.join(bm.ROOT, 'gen', 'song2.bin'), 'wb').write(bytes(head + body) + b'\xff')


def read(n, path):
    import numpy as np
    w = wave.open(path)
    fr = w.getframerate()
    a = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, w.getnchannels()) / 32768.0
    on = int(np.argmax(np.abs(a).max(1) > 0.002))       # the first note
    for k, (inst, note) in enumerate(part(n)):
        s = a[on + int(k * STEP / bm.FPS * fr):][:int(0.68 * fr)]
        win = int(0.2 * fr)                             # the loudest 0.2 s
        p = max(float((s[i:i + win] ** 2).mean()) for i in range(0, len(s) - win, win // 4))
        db = 10 * math.log10(p + 1e-12)
        m = s[int(0.1 * fr):].mean(1)
        f = np.abs(np.fft.rfft(m * np.hanning(len(m)), 1 << 17))
        hz = fr / (1 << 17)
        want = 440 * 2 ** ((note - 69) / 12)

        def near(x):                                    # strength at x times the pitch
            i = int(want * x / hz)
            return f[int(i * 0.985):int(i * 1.015) + 2].max()
        top = (int(np.argmax(f[int(25 / hz):])) + int(25 / hz)) * hz
        print('%-9s note %3d  %6.1f dB  strongest %6.0f Hz = %5.2f x the note;  1/2 x %3.0f%%, 1 x %3.0f%%, 2 x %3.0f%%'
              % (inst, note, db, top, top / want, *(100 * near(x) / f.max() for x in (0.5, 1, 2))))
        yield '%-9s %6.1f' % (inst, db)


if sys.argv[1] == 'song':
    song(int(sys.argv[2]))
else:
    lines = [x for n in (0, 1) for x in read(n, sys.argv[2 + n])]
    open(bm.LEVEL_FILE, 'w').write('# dB of each instrument at full volume (music_levels.py)\n'
                                   + '\n'.join(lines) + '\n')
