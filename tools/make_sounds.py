"""Makes starter sounds: the monsters' attacks (sounds\\rat.wav and so on), a door,
a chest that opens and the teleporter.

Every sound is computed here, none is a recording. A file that exists is left
alone, so replace them with your own as you like; to get one of these back,
delete the file and run this again. Not part of the build.
They are about as long as the monster takes between two attacks (its speed).
"""
import os
import wave

import numpy as np

SOUNDS = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sounds'))
R = 22050


def T(sec):
    return np.arange(int(sec * R)) / R


def curve(t, *pts):
    """a line through (time 0-1, value) points"""
    return np.interp(t / t[-1], [p[0] for p in pts], [p[1] for p in pts])


def noise(t, rng):
    return rng.uniform(-1, 1, len(t))


def wander(t, rng, hz, depth):
    """1 +- depth, changing about hz times a second"""
    n = int(t[-1] * hz) + 3
    return 1 + depth * np.interp(t * hz, np.arange(n), rng.uniform(-1, 1, n))


def buzz(t, freq, dark=1.0):
    """a voice's source: harmonics of freq (an array), falling by dark"""
    ph, out = 2 * np.pi * np.cumsum(freq * np.ones(len(t))) / R, np.zeros(len(t))
    for k in range(1, 60):
        on = freq * k < R * .45
        if not np.any(on):
            break
        out += np.sin(k * ph) * on / k ** dark
    return out


def bands(x, peaks, floor=0.0):
    """filter with moving peaks: each (frequency, width, level), numbers or arrays"""
    n, hop = 1024, 256
    win = np.hanning(n + 1)[:n]
    x = np.concatenate([np.zeros(n), x, np.zeros(n)])
    out, f = np.zeros(len(x)), np.fft.rfftfreq(n, 1 / R)
    for at in range(0, len(x) - n, hop):
        mid = min(max(at - n // 2, 0), len(x) - 2 * n - 1)
        g = np.full(len(f), floor)
        for p in peaks:
            c, w, a = (v[mid] if np.ndim(v) else v for v in p)
            g = g + a * np.exp(-((f - c) / w) ** 2)
        out[at:at + n] += np.fft.irfft(np.fft.rfft(x[at:at + n] * win) * g) * win
    return out[n:-n]


def ping(t, at, freq, decay, level=1.0):
    u = t - at
    return level * np.where(u >= 0, np.sin(2 * np.pi * freq * u) * np.exp(-np.maximum(u, 0) / decay), 0)


def bursts(t, ats, attack, decay):
    out = np.zeros(len(t))
    for a in ats:
        u = np.maximum(t - a, 0)
        out = np.maximum(out, np.where(t >= a, np.minimum(u / attack, 1) * np.exp(-u / decay), 0))
    return out


def drive(x, k):
    return np.tanh(k * x / np.abs(x).max())


def rat(r):
    t = T(.36)
    f = 2300 + 900 * np.sin(np.pi * np.minimum((t % .12) / .1, 1)) + 120 * np.sin(2 * np.pi * 70 * t)
    return (buzz(t, f, 1.6) + .15 * noise(t, r)) * bursts(t, (0, .12, .24), .008, .05)


def slime(r):
    t = T(.55)
    x = np.zeros(len(t))
    for at in np.sort(r.uniform(0, .4, 9)):
        u = np.maximum(t - at, 0)
        f0 = r.uniform(140, 330)
        x += np.where(t >= at, np.sin(2 * np.pi * f0 * (u + 6 * u * u)) * np.minimum(u / .006, 1) * np.exp(-u / .05), 0)
    return x + bands(noise(t, r) * wander(t, r, 40, .9), [(500, 260, .8)]) * curve(t, (0, .2), (.3, 1), (1, 0))


def skeleton(r):
    t = T(.5)
    x = np.zeros(len(t))
    for k, at in enumerate(np.cumsum(r.uniform(.025, .06, 10))):
        p = r.uniform(.85, 1.25)
        for f, d, a in ((950, .012, 1), (1750, .009, .8), (2900, .006, .6), (4300, .004, .4)):
            x += ping(t, at, f * p, d, a * r.uniform(.5, 1))
    return x


def spider(r):
    t = T(.45)
    chit = .5 + .5 * np.sign(np.sin(2 * np.pi * np.cumsum(curve(t, (0, 45), (1, 26))) / R))
    return bands(noise(t, r) * (.25 + chit), [(3400, 700, 1), (5600, 900, .8)]) * curve(t, (0, 0), (.08, 1), (.6, .8), (1, 0))


def imp(r):
    t = T(.6)
    f = curve(t, (0, 430), (1, 290)) * wander(t, r, 60, .04)
    x = bands(buzz(t, f, .8) + .5 * noise(t, r), [(850, 160, 1), (1700, 220, .8), (3000, 350, .5)])
    return x * bursts(t, (0, .13, .26, .39), .012, .055)


def golem(r):
    t = T(.8)
    grind = bands(noise(t, r) * wander(t, r, 45, 1), [(230, 130, 1), (700, 260, .45)]) * curve(t, (0, .4), (.5, 1), (.62, .5), (1, 0))
    u = np.maximum(t - .42, 0)
    thud = np.where(t >= .42, np.sin(2 * np.pi * (85 * u - 40 * u * u)) * np.exp(-u / .12), 0)
    return drive(grind / np.abs(grind).max() + 1.6 * thud, 2)


def bat(r):
    t = T(.3)
    f = 4300 - 1900 * np.minimum((t % .1) / .08, 1)
    return (buzz(t, f, 1.3) + .2 * noise(t, r)) * bursts(t, (0, .1, .2), .004, .035)


def beetle(r):
    t = T(.45)
    f = curve(t, (0, 95), (.4, 150), (1, 105)) * wander(t, r, 30, .05)
    x = bands(buzz(t, f, .3), [(1300, 350, 1), (2700, 500, .7)]) * curve(t, (0, 0), (.1, 1), (.8, .8), (1, 0))
    x /= np.abs(x).max()
    return x + ping(t, .0, 1900, .008, 1.2) + ping(t, .4, 1600, .01, 1.2)


def groan(t, r, f, forms, rough, air, dark=.7):
    f = f * wander(t, r, 30, .05)
    sub = 1 - rough * (.5 + .5 * np.sin(np.pi * np.cumsum(f) / R + 1))       # an octave below: growl
    return bands(buzz(t, f, dark) * sub * wander(t, r, 55, rough * .6) + air * noise(t, r), forms, .02)


def zombie(r):
    t = T(.95)
    x = groan(t, r, curve(t, (0, 78), (.35, 104), (1, 66)),
              [(curve(t, (0, 380), (.4, 640), (1, 360)), 130, 1), (curve(t, (0, 900), (.4, 1150), (1, 800)), 170, .7), (2400, 300, .25)], .4, .5)
    return x * curve(t, (0, 0), (.15, .9), (.6, 1), (1, 0))


def fungoid(r):
    t = T(.5)
    puff = bands(noise(t, r), [(curve(t, (0, 2600), (.3, 1300), (1, 500)), 700, 1)]) * curve(t, (0, 0), (.05, 1), (.35, .5), (1, 0))
    u = np.minimum(t, .09)
    return puff / np.abs(puff).max() + 1.1 * np.sin(2 * np.pi * (240 * u - 900 * u * u)) * np.exp(-t / .04)


def serpent(r):
    t = T(.7)
    return bands(noise(t, r) * wander(t, r, 25, .3), [(curve(t, (0, 4200), (.4, 6200), (1, 4600)), 1500, 1), (2600, 500, .2)]) \
        * curve(t, (0, 0), (.12, .7), (.45, 1), (1, 0))


def wraith(r):
    t = T(.58)
    f = curve(t, (0, 380), (.4, 760), (.6, 700), (1, 290)) * (1 + .035 * np.sin(2 * np.pi * 6.5 * t))
    x = buzz(t, f, 1.7) + .5 * buzz(t, f * 1.03, 1.9)
    air = bands(noise(t, r), [(f * 1.5, 260, 1), (f * 3, 400, .6)])
    return (x / np.abs(x).max() + .9 * air / np.abs(air).max()) * curve(t, (0, 0), (.25, 1), (.6, .9), (1, 0))


def gargoyle(r):
    t = T(.7)
    x = groan(t, r, curve(t, (0, 170), (.25, 255), (1, 120)), [(780, 200, 1), (1500, 260, .9), (2900, 450, .7)], .8, .9, .4)
    return drive(x, 2.5) * curve(t, (0, 0), (.06, 1), (.6, .8), (1, 0))


def demon(r):
    t = T(.85)
    f = curve(t, (0, 58), (.3, 82), (1, 44))
    x = groan(t, r, f, [(curve(t, (0, 300), (.35, 620), (1, 280)), 170, 1), (1150, 260, .6), (2300, 500, .3)], .8, 1.1, .5)
    return drive(x, 3) * curve(t, (0, 0), (.1, 1), (.6, .9), (1, 0))


def troll(r):
    t = T(.6)
    x = groan(t, r, curve(t, (0, 90), (.25, 128), (1, 68)), [(curve(t, (0, 420), (.3, 760), (1, 420)), 160, 1), (1250, 230, .6), (2500, 400, .25)], .6, .5, .6)
    return drive(x, 2) * curve(t, (0, 0), (.05, 1), (.5, .8), (1, 0))


def shade(r):
    t = T(.85)
    x = bands(noise(t, r), [(curve(t, (0, 500), (.3, 1100), (.6, 600), (1, 350)), 130, 1),
                            (curve(t, (0, 2300), (.3, 1500), (.6, 2500), (1, 1700)), 230, .8), (3900, 500, .3)])
    return x * curve(t, (0, 0), (.2, 1), (.4, .5), (.6, 1), (1, 0))


def icegoblin(r):
    t = T(.5)
    x = groan(t, r, curve(t, (0, 210), (.3, 330), (1, 190)), [(700, 170, 1), (1900, 280, .9), (3300, 450, .5)], .7, .5, .4)
    return drive(x, 2) * curve(t, (0, 0), (.05, 1), (.4, .6), (.55, 1), (1, 0))


def icelice(r):
    t = T(.45)
    x = np.zeros(len(t))
    for at in np.cumsum(r.uniform(.008, .022, 27)):
        x += ping(t, at, r.uniform(2400, 5600), .004, r.uniform(.4, 1))
    return x


def icemosq(r):
    t = T(.54)
    f = curve(t, (0, 560), (.45, 700), (.6, 610), (1, 520)) * (1 + .03 * np.sin(2 * np.pi * 27 * t))
    return bands(buzz(t, f, .5), [(1500, 700, 1), (3600, 1200, .6)], .15) * curve(t, (0, .05), (.45, 1), (1, 0))


def creak(t, r, rate, forms):
    """wood that sticks and slips: clicks, rate of them a second (an array)"""
    ph = np.cumsum(rate * wander(t, r, 14, .25)) / R
    x = np.diff(np.floor(ph), prepend=0) * r.uniform(.5, 1, len(t))
    return bands(x, forms)


def door(r):
    t = T(.95)
    x = creak(t, r, curve(t, (0, 38), (.5, 85), (.8, 60), (1, 40)), [(520, 110, 1), (1150, 180, .8), (2300, 300, .4)])
    x = x / np.abs(x).max() * curve(t, (0, .3), (.2, 1), (.7, .8), (.85, 0), (1, 0))
    latch = ping(t, .01, 1900, .01, .6) + ping(t, .01, 700, .02, .6)
    knock = bands(noise(t, r) * bursts(t, (.78,), .002, .035), [(160, 120, 1), (420, 150, .4)])
    return x + latch + 1.1 * knock / np.abs(knock).max()


def openchest(r):
    t = T(.75)
    x = creak(t, r, curve(t, (0, 60), (.6, 125), (1, 95)), [(800, 150, 1), (1700, 240, .8), (3000, 350, .4)])
    x = x / np.abs(x).max() * curve(t, (0, 0), (.16, 0), (.3, 1), (.7, .7), (.82, 0), (1, 0))
    clasp = sum(ping(t, a, f, .012, v) for a, f, v in ((.0, 2600, .9), (.0, 3700, .6), (.05, 2100, .8), (.05, 1300, .5)))
    knock = bands(noise(t, r) * bursts(t, (.6,), .002, .03), [(230, 150, 1), (600, 200, .5)])
    return x + clasp + knock / np.abs(knock).max()


def tele(r):
    t = T(1.1)
    x = np.zeros(len(t))
    for k, m in enumerate((1, 1.5, 2.02, 3.01, 4.05)):
        f = curve(t, (0, 170), (.55, 620), (1, 1250)) * m * (1 + .02 * np.sin(2 * np.pi * (7 + k) * t))
        x += np.sin(2 * np.pi * np.cumsum(f) / R) * (.6 + .4 * np.sin(2 * np.pi * (11 + 3 * k) * t + k)) / (1 + .5 * k)
    air = bands(noise(t, r), [(curve(t, (0, 700), (.6, 3000), (1, 6000)), 500, 1)])
    return (x / np.abs(x).max() + .6 * air / np.abs(air).max()) * curve(t, (0, 0), (.3, .7), (.6, 1), (1, 0))


if __name__ == '__main__':
    os.makedirs(SOUNDS, exist_ok=True)
    for k, make in enumerate((rat, slime, skeleton, spider, imp, golem, bat, beetle, zombie, fungoid, serpent, wraith,
                              gargoyle, demon, troll, shade, icegoblin, icelice, icemosq, door, openchest, tele)):
        path = os.path.join(SOUNDS, make.__name__ + '.wav')
        if os.path.exists(path):
            print('kept', path)
            continue
        x = make(np.random.default_rng(100 + k))
        n = int(.01 * R)
        x[-n:] *= np.linspace(1, 0, n)
        w = wave.open(path, 'wb')
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(R)
        w.writeframes(np.rint(x / np.abs(x).max() * 32000).astype('<i2').tobytes())
        w.close()
        print('%-10s %.2f s' % (make.__name__, len(x) / R))
