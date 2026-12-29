"""The score. Every piece is written into a circular buffer, so its tail and reverb wrap round and it loops without a seam.

One seven-note theme (degrees 1 5 6 5 3 2 1) runs through all of it, changed to suit each place."""
import numpy as np
from synth import *

MINOR = (0, 2, 3, 5, 7, 8, 10)
PHRYG = (0, 1, 3, 5, 7, 8, 10)
HARM = (0, 2, 3, 5, 7, 8, 11)


class Piece:
    def __init__(self, bpm, bars, root, scale, seconds=2.6, damp=4500):
        self.beat = 60 / bpm
        self.bars = bars
        self.n = int(round(bars * 4 * self.beat * SR))
        self.root, self.scale = root, scale
        self.dry = np.zeros((2, self.n)); self.send = np.zeros((2, self.n))
        self.seconds, self.damp = seconds, damp

    def note(self, degree, octave=0):
        o, d = divmod(degree, 7)
        return hz(self.root + self.scale[d] + 12 * (o + octave))

    def put(self, beat, x, vol=1.0, pan=0.0, wet=0.3):
        i = int(round(beat * self.beat * SR)) % self.n
        while len(x) > 0:                       # wrap round the end of the loop
            m = min(len(x), self.n - i)
            l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
            for c, g in ((0, l), (1, r)):
                self.dry[c, i:i + m] += x[:m] * vol * g
                self.send[c, i:i + m] += x[:m] * vol * g * wet
            x, i = x[m:], 0

    def render(self, rms, trim=0.0):
        ir = room_ir(self.seconds, self.damp)
        k = np.zeros((2, self.n)); m = min(self.n, ir.shape[1]); k[:, :m] = ir[:, :m]
        echo = np.fft.irfft(np.fft.rfft(self.send) * np.fft.rfft(k), self.n)
        out = self.dry + echo * 1.5
        # Tilted towards the middle and top: phone speakers give back almost nothing below 200 Hz.
        f = np.fft.rfftfreq(self.n, 1 / SR)
        tilt = np.clip((np.maximum(f, 1) / 300) ** 0.5, 0.5, 3.6)
        out = np.array([band(np.fft.irfft(np.fft.rfft(c) * tilt, self.n), 38, 13000) for c in out])
        out *= rms / np.sqrt((out ** 2).mean())
        out = np.tanh(out * 1.15) / 1.15
        return out * min(1, 0.89 / np.abs(out).max())


def theme(p, at, inst, octave, vol, pan=0, wet=.5, beats=(2, 1, 1, 2, 1, 1, 4), notes=(0, 4, 5, 4, 2, 1, 0)):
    b = at
    for d, ln in zip(notes, beats):
        p.put(b, inst(p.note(d, octave), ln * p.beat * .95), vol, pan, wet)
        b += ln


def chords(p, prog, inst, octave, vol, spread=.5, wet=.5, voicing=(0, 2, 4)):
    for bar, d in prog:
        nxt = min([b for b, _ in prog if b > bar] + [p.bars])
        for i, v in enumerate(voicing):
            p.put(bar * 4, inst(p.note(d + v, octave), (nxt - bar) * 4 * p.beat), vol, (i / max(1, len(voicing) - 1) * 2 - 1) * spread, wet)


def drums(p, bars, pattern, hit, vol, pan=0, wet=.25, swing=.06):
    """pattern: a string of 16 steps; digits are loudness."""
    for bar in bars:
        for i, c in enumerate(pattern):
            if c != ".":
                p.put(bar * 4 + i / 4, hit(), vol * int(c) / 9 * (1 + rng.uniform(-swing, swing)), pan, wet)


def riff(p, bars, prog, steps, octave, vol, inst=ostinato, ln=.25, pan=0, wet=.2):
    """steps: 16 scale offsets from the chord root, None for a rest."""
    table = dict(prog)
    cur = 0
    for bar in range(p.bars):
        cur = table.get(bar, cur)
        if bar not in bars: continue
        for i, s in enumerate(steps):
            if s is not None:
                p.put(bar * 4 + i / 4, inst(p.note(cur + s, octave), ln * p.beat), vol * (1.15 if i % 4 == 0 else .85), pan, wet)


def every(prog, bars, period): return [(b + k, d) for k in range(0, bars, period) for b, d in prog]


# --- Sanctum: the quiet place between runs ---

def sanctum():
    p = Piece(58, 16, 38, MINOR, 4.2, 4200)
    prog = every([(0, 0), (2, 5), (4, 3), (6, 4)], 16, 8)
    chords(p, prog, lambda f, d: choir(f, d, 1.6, 2, "oo"), 1, .35)
    chords(p, prog, lambda f, d: strings(f, d, 1.4, 2, 6), 1, .22, .8)
    chords(p, prog, lambda f, d: sub(f, d), 0, .32, 0, .1, (0,))
    table = dict(prog); cur = 0
    for bar in range(16):
        cur = table.get(bar, cur)
        for i, s in enumerate((0, 4, 7, 9, 11, 9, 7, 4)):
            p.put(bar * 4 + i / 2 + rng.uniform(0, .02), pluck(p.note(cur + s, 1), 3), .17 * (1.2 if i == 0 else 1), -.3 + i * .08, .7)
    theme(p, 4, lambda f, d: flute(f, d), 3, .11, .25, .9)
    theme(p, 36, lambda f, d: flute(f, d), 3, .11, .25, .9, notes=(0, 4, 7, 6, 4, 2, 0))
    for b in (0, 16, 32, 48): p.put(b, bell(p.note(0, 2), 6), .12, -.4, .9)
    return p.render(.085)


# --- Realms: a calm layer, and a fight layer of the same length that is faded in over it ---

def cinder():
    prog = every([(0, 0), (4, 1), (6, 0), (8, 5), (10, 6), (12, 0), (14, 1)], 16, 16) + [(16, 0), (18, 5), (20, 3), (22, 1)]
    a = Piece(100, 24, 38, PHRYG, 2.6)
    chords(a, prog, lambda f, d: strings(f, d, 1, 1.4, 6), 1, .2, .7)
    chords(a, prog, lambda f, d: sub(f, d, .6, 1), 0, .4, 0, .1, (0,))
    riff(a, range(24), prog, (0, None, None, None, 0, None, None, None, 0, None, None, 4, None, None, 1, None), 1, .13)
    drums(a, range(24), "7.........4.....", lambda: taiko(1.3), .4, 0, .5)
    for bar in range(3, 24, 4): a.put(bar * 4 + 2, anvil(250), .05, .5, .9)
    theme(a, 32, lambda f, d: brass(f, d, .2, .5, .55), 1, .2, -.2, .7)
    theme(a, 72, lambda f, d: choir(f, d, .3, .8, "oh"), 2, .2, .2, .8)
    b = Piece(100, 24, 38, PHRYG, 1.8)
    riff(b, range(24), prog, (0, 0, 7, 0, 0, 8, 0, 7, 0, 0, 7, 0, 4, 4, 3, 1), 1, .26, pan=-.2)
    riff(b, range(8, 24), prog, (7, None, 7, 7, None, 7, 9, None, 7, None, 7, 7, None, 11, 9, 8), 2, .12, pan=.35)
    drums(b, range(24), "9..5..8.9..56.7.", lambda: taiko(1), .6)
    drums(b, range(24), "..4...4...4.4.44", frame, .22, .3)
    drums(b, range(0, 24, 2), "7...............", lambda: anvil(410), .12, -.4, .6)
    chords(b, prog, lambda f, d: brass(f, d, .15, .5, .8), 1, .15, .6, .5, (0, 4))
    theme(b, 32, lambda f, d: brass(f, d, .05, .3, 1.1), 2, .2, 0, .5)
    theme(b, 80, lambda f, d: brass(f, d, .05, .3, 1.1), 2, .2, 0, .5, notes=(0, 4, 5, 7, 5, 4, 1), beats=(2, 1, 1, 2, 1, 1, 4))
    return a.render(.075), b.render(.105)


def ossuary():
    prog = every([(0, 0), (4, 3), (6, 4)], 24, 8)
    a = Piece(88, 24, 40, HARM, 3.4, 3600)
    chords(a, prog, lambda f, d: choir(f, d, 1.4, 1.6, "oo"), 1, .22, .8)
    chords(a, prog, lambda f, d: sub(f, d, .8, 1.2), 0, .36, 0, .1, (0,))
    riff(a, [b for b in range(24) if b % 4 != 3], prog, (7, None, None, 9, None, None, 11, None, None, 9, None, None, 8, None, None, None), 1, .17, lambda f, d: marimba(f), pan=.35, wet=.6)
    riff(a, range(1, 24, 2), prog, (None, None, 14, None, None, None, None, 13, None, None, None, None, 11, None, None, None), 1, .1, lambda f, d: marimba(f), pan=-.45, wet=.8)
    theme(a, 16, lambda f, d: flute(f, d), 2, .15, -.2, .9)
    theme(a, 64, lambda f, d: flute(f, d), 2, .15, -.2, .9, notes=(4, 5, 7, 6, 5, 4, 2))
    drums(a, range(0, 24, 2), "5.....3.........", lambda: taiko(1.4), .38, 0, .6)
    b = Piece(88, 24, 40, HARM, 2)
    drums(b, range(24), "9...6.7.8.6...7.", lambda: taiko(.95), .6)
    drums(b, range(24), "..53..53.53.5353", frame, .24, -.3)
    drums(b, range(24), "4.2.4.2.4.2.4.22", shaker, .3, .5, .1)
    riff(b, range(24), prog, (0, None, 0, 0, None, 2, 0, None, 4, None, 4, 3, None, 2, 1, None), 1, .28, pan=-.15)
    riff(b, range(8, 24), prog, (7, 9, 11, 9, 7, 9, 11, 13, 14, 13, 11, 9, 8, 9, 8, 6), 1, .13, lambda f, d: marimba(f), pan=.4, wet=.4)
    chords(b, prog, lambda f, d: strings(f, d, .4, .8, 10), 1, .16, .7, .4)
    theme(b, 48, lambda f, d: strings(f, d, .08, .3, 13), 2, .22, .1, .5)
    theme(b, 80, lambda f, d: strings(f, d, .08, .3, 13), 2, .22, .1, .5, notes=(4, 5, 7, 6, 4, 1, 0))
    return a.render(.075), b.render(.105)


def abyss():
    prog = every([(0, 0), (2, 5), (4, 2), (6, 4)], 24, 8)
    a = Piece(92, 24, 36, HARM, 4.4, 5200)
    chords(a, prog, lambda f, d: organ(f, d, .3, 1.2), 1, .11, .6, .7)
    chords(a, prog, lambda f, d: choir(f, d, 1.2, 1.8, "ah"), 2, .15, .9, .9)
    chords(a, prog, lambda f, d: sub(f, d, .6, 1.2), 0, .36, 0, .1, (0,))
    for bar in range(0, 24, 2): a.put(bar * 4, bell(a.note(0 if bar % 4 == 0 else 4, 2), 6), .1, .3 if bar % 4 else -.3, .9)
    riff(a, range(4, 24), prog, (14, None, None, None, 11, None, None, None, 9, None, None, None, 11, None, None, None), 1, .1, lambda f, d: pluck(f, 2.6), pan=-.35, wet=.9)
    theme(a, 32, lambda f, d: choir(f, d, .25, .9, "ah"), 2, .22, 0, .9)
    drums(a, range(0, 24, 4), "6...............", lambda: taiko(1.6), .4, 0, .8)
    b = Piece(92, 24, 36, HARM, 2.4)
    riff(b, range(24), prog, (0, 0, 0, 7, 0, 0, 6, 0, 0, 0, 4, 0, 0, 5, 4, 2), 1, .27, pan=-.2)
    riff(b, range(8, 24), prog, (14, 11, 9, 11, 14, 11, 9, 11, 13, 11, 9, 11, 13, 11, 8, 11), 1, .1, organ, .22, .3, .5)
    drums(b, range(24), "9.5...8.9.5.8.65", lambda: taiko(1), .6)
    drums(b, range(24), "....7.......7...", lambda: frame(.5), .4, .1, .5)
    drums(b, range(0, 24, 2), "6.......4.......", lambda: anvil(620), .08, .45, .8)
    chords(b, prog, lambda f, d: choir(f, d, .15, .7, "ah"), 2, .16, .7, .6)
    chords(b, prog, lambda f, d: brass(f, d, .12, .5, .8), 1, .14, .4, .4, (0, 4))
    theme(b, 32, lambda f, d: brass(f, d, .05, .3, 1.2), 2, .2, 0, .5)
    theme(b, 72, lambda f, d: brass(f, d, .05, .3, 1.2), 2, .2, 0, .5, notes=(4, 5, 7, 6, 5, 4, 0))
    return a.render(.075), b.render(.105)


# --- Guardians ---

def boss(bpm, root, scale, prog, line, high, lead, seed_notes, metal):
    p = Piece(bpm, 32, root, scale, 2)
    prog = every(prog, 32, 8)
    full = range(32)
    riff(p, full, prog, line, 1, .28, pan=-.15)
    riff(p, full, prog, line, 0, .2, pan=.1, wet=.1)
    riff(p, list(range(8, 16)) + list(range(20, 32)), prog, high, 2, .12, pan=.4)
    drums(p, full, "9..79..7..9.7.8.", lambda: taiko(1), .62)
    drums(p, range(8, 32), "....8.......8.55", lambda: frame(.45), .42, .1, .4)
    drums(p, full, "4242424242424242", shaker, .2, .5, .1)
    drums(p, full, "7.......5.......", lambda: anvil(metal), .1, -.45, .6)
    drums(p, (7, 15, 23, 31), "........66778899", lambda: taiko(.75), .45, -.2)
    chords(p, prog, lambda f, d: brass(f, d, .06, .4, 1), 1, .16, .5, .4)
    chords(p, [(b, d) for b, d in prog if b >= 16], lambda f, d: choir(f, d, .12, .6, "ah"), 2, .2, .8, .6)
    theme(p, 32, lead, 2, .26, 0, .5)
    theme(p, 48, lead, 2, .26, 0, .5, notes=seed_notes)
    theme(p, 96, lead, 2, .28, 0, .5)
    theme(p, 112, lead, 2, .28, 0, .5, notes=seed_notes)
    return p.render(.125)


def boss0(): return boss(132, 38, PHRYG, [(0, 0), (4, 1), (6, 0)], (0, 0, 7, 0, 0, 8, 0, 0, 7, 0, 0, 4, 0, 3, 1, 0), (7, 7, None, 7, 8, None, 7, None, 9, 9, None, 8, 7, None, 4, None),
                         lambda f, d: brass(f, d, .04, .25, 1.3), (0, 4, 7, 5, 4, 1, 0), 330)
def boss1(): return boss(126, 40, HARM, [(0, 0), (2, 3), (4, 0), (6, 4)], (0, None, 0, 2, 0, None, 4, 0, 0, None, 0, 5, 4, 2, 1, 0), (7, 9, 11, 9, 7, 9, 11, 13, 14, 13, 11, 9, 8, 9, 8, 6),
                         lambda f, d: strings(f, d, .05, .25, 16), (4, 5, 7, 6, 4, 1, 0), 700)
def boss2(): return boss(140, 36, HARM, [(0, 0), (2, 5), (4, 3), (6, 4)], (0, 0, 0, 7, 6, 0, 0, 5, 0, 0, 4, 0, 5, 4, 2, 1), (14, 11, 9, 11, 14, 11, 9, 11, 13, 11, 9, 11, 13, 11, 8, 11),
                         lambda f, d: brass(f, d, .04, .25, 1.2) * .7 + organ(f, d, .03, .25) * .5, (0, 4, 7, 6, 8, 4, 0), 520)


# --- Air of each place, twenty seconds round ---

def ambience(kind):
    n = SR * 20
    x = np.arange(n) / n * 2 * np.pi
    def gust(lo, hi, rates):
        ph = rng.uniform(0, 6.28, len(rates))
        e = sum(np.sin(r * x + a) for r, a in zip(rates, ph)) / len(rates)
        return band(noise(n), lo, hi, .12) * (0.55 + 0.45 * e) ** 1.5
    out = np.zeros((2, n))
    for c in range(2):
        if kind == 0:          # furnace: low rumble, crackle
            out[c] = gust(35, 140, (3, 5, 8)) * 1.6 + gust(200, 700, (4, 9, 13)) * .25
            for _ in range(110):
                i = rng.integers(0, n - 2000)
                out[c, i:i + 900] += crackle() * rng.uniform(.03, .3)
        elif kind == 1:        # open wastes: hollow wind
            out[c] = gust(240, 420, (2, 3, 5)) * 1.1 + gust(520, 760, (3, 4, 7)) * .5 + gust(50, 160, (2, 5)) * .8
        else:                  # abyss: deep hum, thin whistle
            out[c] = gust(40, 110, (1, 2, 3)) * 1.6 + gust(900, 1150, (2, 3, 5)) * .3 + gust(300, 420, (1, 3, 4)) * .5
            for m, w in ((36, 1), (43, .5), (48.1, .3)):
                f = round(hz(m) * 20) / 20      # a whole number of cycles, so it loops
                out[c] += .06 * w * np.sin(2 * np.pi * f * np.arange(n) / SR + c) * (.7 + .3 * np.sin((2 + c) * x))
    out *= .05 / np.sqrt((out ** 2).mean())
    return np.clip(out, -.9, .9)


def crackle():
    y = np.zeros(900)
    k = rng.integers(40, 300)
    y[:k] = noise(k) * np.exp(-np.arange(k) / (k * .3))
    return band(y, 500, 4500)


PIECES = dict(sanctum=lambda: {"sanctum": sanctum()},
              cinder=lambda: dict(zip(("cinder_calm", "cinder_fight"), cinder())),
              ossuary=lambda: dict(zip(("ossuary_calm", "ossuary_fight"), ossuary())),
              abyss=lambda: dict(zip(("abyss_calm", "abyss_fight"), abyss())),
              boss0=lambda: {"boss0": boss0()}, boss1=lambda: {"boss1": boss1()}, boss2=lambda: {"boss2": boss2()},
              air=lambda: {f"air{i}": ambience(i) for i in range(3)})
