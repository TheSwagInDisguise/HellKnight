"""Sound effects. Each function returns a mono array; build() makes several takes of the common ones."""
import numpy as np
from synth import *


def whoosh(dur, lo, hi, peak=0.45, sharp=2.2):
    """Air moving past: noise through a band that rises and falls with the swing."""
    n = int(dur * SR); x = np.arange(n) / n
    env = np.where(x < peak, (x / peak) ** sharp, ((1 - x) / (1 - peak)) ** (sharp * 0.9))
    out = np.zeros(n)
    steps = 7
    for i in range(steps):
        c = lo * (hi / lo) ** (i / (steps - 1))
        near = np.exp(-((env - i / (steps - 1)) / 0.22) ** 2)
        out += band(noise(n), c * 0.75, c * 1.35, 0.12) * near
    return out * env


def fit(*layers):
    n = max(int(at * SR) + len(l) for at, l in layers)
    out = np.zeros(n)
    for at, l in layers:
        i = int(at * SR); out[i:i + len(l)] += l
    return out


def wet(x, seconds=0.7, mix=0.25, damp=4500):
    ir = room_ir(seconds, damp)[0]
    n = len(x) + len(ir)
    y = np.fft.irfft(np.fft.rfft(x, n) * np.fft.rfft(ir, n), n)
    out = np.zeros(n); out[:len(x)] = x
    out += y * mix
    k = int(0.05 * SR); out[-k:] *= np.linspace(1, 0, k)
    last = np.nonzero(np.abs(out) > np.abs(out).max() * 0.002)[0][-1]
    return out[:last]


def thump(f0, f1, dur, tau): return np.sin(glide(dur, f0, f1, 0.35)) * decay(dur, tau, 0.001)
def crunch(dur, lo, hi, tau): return band(noise(int(dur * SR)), lo, hi) * decay(dur, tau, 0.0008)


def debris(dur, count, lo, hi):
    out = np.zeros(int(dur * SR))
    for _ in range(count):
        at = int(rng.beta(1.1, 3.5) * (dur - 0.09) * SR)
        f = rng.uniform(lo, hi)
        c = modes(0.08, [f, f * 1.7, f * 2.9], [1, .6, .3], [.012, .008, .005])
        out[at:at + len(c)] += c * rng.uniform(.2, 1)
    return out


def growl(dur, f0, f1, rough=0.6, forms=((420, 1), (950, .6), (2100, .25))):
    """A throat: a rough pulse train through moving formants."""
    x = t(dur)
    jitter = np.interp(x, np.linspace(0, dur, int(dur * 45) + 2), rng.normal(0, 0.06 * rough, int(dur * 45) + 2))
    f = f0 * (f1 / f0) ** (x / dur) * (1 + jitter)
    ph = 2 * np.pi * np.cumsum(f) / SR
    src = sum(np.sin(k * ph) / k ** 0.7 for k in range(1, 40) if f0 * k < 6000)
    src *= 1 + rough * np.sin(ph * 0.5) + rough * 0.6 * np.sin(2 * np.pi * 31 * x)
    src += noise(len(x)) * 0.9 * rough
    return np.tanh(sum(band(src, c * 0.72, c * 1.35, 0.1) * w for c, w in forms) * 0.9)


def swing(k): return norm(fit((0, whoosh(.26, 480, 2600 + 300 * k, .22, 1.6)), (.05, modes(.3, [2350 + 90 * k, 3720, 5210], [.05, .04, .02], [.09, .07, .04]))), .5)
def swing_pike(k): return norm(whoosh(.2, 700, 4200 + 300 * k, .35, 2.8), .45)
def swing_fist(k): return norm(whoosh(.15, 260, 1300 + 120 * k, .4, 1.8), .55)

def hit(k): return norm(wet(np.tanh(fit((0, thump(190 + 12 * k, 62, .2, .055)), (0, crunch(.12, 500, 3800, .018) * 1.3), (.004, crunch(.16, 150, 900, .04) * .8)) * 1.7), .35, .12), .8)
def hit_heavy(k): return norm(wet(np.tanh(fit((0, thump(150, 42, .45, .13) * 1.3), (0, crunch(.2, 400, 4500, .03) * 1.3), (.02, debris(.35, 14, 500, 1700) * .35), (0, anvil(300 + 25 * k, .6) * .12)) * 2), .6, .2), .95)
def enemy_hurt(k): return norm(fit((0, growl(.17, 190 + 30 * k, 120, .8) * decay(.17, .07, .008)), (0, crunch(.06, 800, 3000, .012) * .4)), .5)
def player_hurt(k): return norm(wet(np.tanh(fit((0, thump(130, 45, .4, .1) * 1.4), (0, anvil(410 + 20 * k, .5) * .35), (0, crunch(.15, 300, 3000, .035)), (.02, growl(.28, 135, 92, .35, ((520, 1), (1050, .7), (2500, .2))) * decay(.28, .11, .02) * .9)) * 1.5), .5, .16), .9)

def dash(k): return norm(fit((0, whoosh(.32, 300, 2100, .28, 1.5)), (0, thump(110, 50, .16, .05) * .35)), .55)
def cast(k):
    x = t(.55); fire = band(noise(len(x)), 250, 2600) * np.exp(-x / .16) * np.minimum(1, x / .015) * (1 + .5 * np.sin(2 * np.pi * 23 * x))
    return norm(wet(fit((0, fire), (0, np.sin(glide(.35, 170, 620, .7)) * decay(.35, .11, .01) * .5)), .7, .22), .6)
def special(k): return norm(wet(fit((0, whoosh(.5, 240, 2300, .4, 1.4)), (.1, whoosh(.36, 700, 4200, .5, 2) * .6), (0, thump(120, 48, .3, .1) * .7)), .6, .2), .75)
def slam(k): return norm(wet(np.tanh(fit((0, thump(125, 30, .9, .24) * 1.6), (0, crunch(.5, 120, 2400, .09) * 1.2), (.04, debris(.7, 34, 250, 1400) * .5)) * 1.8), .9, .25), 1)
def death(k): return norm(wet(fit((0, growl(.55, 210 - 20 * k, 62, .9) * decay(.55, .2, .015)), (.1, crunch(.4, 200, 2600, .1) * .5), (.16, debris(.45, 16, 700, 2600) * .3)), .7, .22), .62)
def explode(k): return norm(wet(np.tanh(fit((0, thump(115, 26, 1.1, .3) * 1.7), (0, crunch(.9, 60, 1900, .17) * 1.7), (.05, debris(.9, 30, 300, 1500) * .4)) * 1.7), 1.1, .3, 3200), 1)
def shoot(k):
    x = t(.22); s = np.sin(2 * np.pi * (210 + 14 * k) * x + 5 * np.exp(-x / .02)) * np.exp(-x / .035)
    return norm(fit((0, s), (0, crunch(.03, 1500, 7000, .005) * .8), (.015, whoosh(.2, 1500, 5200, .2, 1.6) * .6)), .5)
def orbs(k): return norm(wet(fit((0, sum(np.sin(glide(.5, f, f * .55)) * decay(.5, .13, .012) for f in (420, 633, 910)) / 3), (0, whoosh(.35, 400, 1900, .15, 1.2) * .5)), .9, .35), .5)

def pickup(k): return norm(wet(fit((0, bell(1175, .9) * .6), (.06, bell(1760, .9) * .5)), .8, .25), .45)
def coin(k): return norm(fit((0, modes(.28, [3150 + 160 * k, 4890, 7260], [1, .7, .35], [.07, .05, .03])), (.035, modes(.25, [3720 + 160 * k, 5600], [.6, .4], [.06, .04]))), .3)
def heal(k): return norm(wet(fit(*[(i * .07, choir(hz(m), .35, .08, .5, "oo")) for i, m in enumerate((62, 66, 69, 74))]), 1.2, .35), .5)
def boon(k):
    chord = [(i * .05, bell(hz(m), 2.6) * .4) for i, m in enumerate((62, 69, 74, 77, 81))] + [(0, choir(hz(m), .8, .15, .9) * .7) for m in (50, 57, 62, 65)]
    return norm(wet(fit((0, thump(90, 40, .6, .18) * .6), *chord), 2, .4), .75)
def door(k):
    x = t(1.3); grind = band(noise(len(x)), 60, 520) * (1 + .7 * np.sign(np.sin(2 * np.pi * 13 * x + 3 * np.sin(9 * x)))) * adsr(len(x), .12, .5)
    return norm(wet(np.tanh(fit((0, grind), (1.12, thump(95, 38, .6, .16) * 2.6), (1.12, crunch(.25, 150, 1800, .05)), (0, anvil(190, .8) * .25)) * 1.2), 1.4, .3, 3000), .8)
def roar(k): return norm(wet(np.tanh(growl(1.5, 92 - 9 * k, 54, 1.0, ((300, 1.2), (760, .8), (1650, .4), (2900, .15))) * adsr(int(1.5 * SR), .14, .75) * 1.6 + fit((0, thump(70, 34, 1.4, .5)), (1.49, np.zeros(1000)))[:int(1.5 * SR)] * .5), 1.8, .4, 3500), .95)
def urn(k): return norm(wet(fit((0, crunch(.1, 700, 6000, .02)), (0, modes(.25, [620 + 60 * k, 1130, 1890, 2740], [1, .8, .6, .4], [.05, .04, .03, .02])), (.01, debris(.5, 26, 1200, 4200) * .7)), .4, .14), .65)
def spikes(k): return norm(fit((0, whoosh(.09, 1500, 6000, .7, 2) * .5), (.05, modes(.35, [1480, 2230, 3510, 4980], [1, .8, .6, .3], [.09, .07, .05, .03])), (.05, thump(160, 70, .15, .04))), .5)
def portal(k):
    x = t(.95); s = sum(np.sin(glide(.95, f, f * 1.9, 1.6)) for f in (58, 87.4, 117)) / 3 * (x / .95) ** 1.4 * adsr(len(x), .05, .12)
    return norm(wet(fit((0, s), (0, whoosh(.95, 180, 1300, .85, 1.7))), 1.1, .35), .55)
def lightning(k): return norm(wet(np.tanh(fit(*[(i * .018 + rng.uniform(0, .012), crunch(.09, 900, 9000, .012) * (1 - i * .14)) for i in range(6)], (0, crunch(.5, 90, 900, .1) * .8)) * 1.6), .9, .22), .55)
def step(k): return norm(fit((0, thump(105 + 9 * k, 60, .09, .022)), (.004, crunch(.07, 700, 3600, .012) * .55), (.012, modes(.08, [2650 + 220 * k, 3900], [.1, .06], [.018, .012]))), .3)
def ui(k): return norm(wet(fit((0, modes(.14, [820, 1310, 2480], [1, .5, .2], [.03, .02, .012])), (0, thump(180, 110, .06, .02) * .5)), .3, .15), .35)
def clear(k): return norm(wet(fit((0, taiko(1.1) * .7), *[(.0, brass(hz(m), .9, .06, .8) * .55) for m in (50, 57, 62)], *[(.32, brass(hz(m), 1.1, .06, 1) * .5) for m in (54, 62, 66)]), 2, .35), .7)
def defeat(k): return norm(wet(fit(*[(i * .75, taiko(1.35, 1.6) * (.9 - .12 * i)) for i in range(4)], *[(i * .75, brass(hz(m), .8, .12, .9, .6) * .6) for i, ms in enumerate(((50, 57, 62), (49, 56, 61), (46, 53, 58), (38, 45, 53))) for m in ms], (2.25, bell(hz(38), 4) * .5)), 2.6, .45, 3200), .8)
def victory(k):
    parts = [(0, (50, 57, 62, 66)), (.7, (55, 59, 62, 67)), (1.4, (57, 61, 64, 69)), (2.1, (50, 57, 62, 66, 74))]
    return norm(wet(fit(*[(at, brass(hz(m), .62 if at < 2 else 2.4, .05, .5 if at < 2 else 1.4) * .42) for at, ms in parts for m in ms], *[(at, taiko(1.1) * .7) for at, _ in parts],
                        *[(2.1, choir(hz(m), 2.4, .3, 1.4) * .6) for m in (62, 66, 69, 74)], *[(2.1 + i * .1, bell(hz(m), 3) * .2) for i, m in enumerate((74, 78, 81, 86))]), 2.6, .4), .85)

def block(k): return norm(wet(np.tanh(fit((0, anvil(520 + 60 * k, .7) * .8), (0, crunch(.06, 900, 5200, .012)), (0, thump(170, 80, .12, .035) * .7)) * 1.3), .5, .16), .6)
def snarl(k): return norm(fit((0, growl(.5, 118 + 16 * k, 78, 1.0, ((520, 1), (1200, .8), (2600, .35))) * adsr(int(.5 * SR), .05, .2)), (.0, crunch(.4, 1200, 4200, .14) * .15)), .6)
def dig(k): return norm(wet(fit((0, debris(.6, 60, 250, 2200)), (0, crunch(.45, 90, 900, .13) * .7), (0, thump(95, 42, .3, .08) * .6)), .4, .14), .6)
def charge(k):
    x = t(.88); s = sum(np.sin(glide(.88, f, f * 2.6, 1.4)) for f in (146.8, 220, 331)) / 3 * (x / .88) ** 1.2 * (.75 + .25 * np.sin(2 * np.pi * (9 + 14 * x) * x))
    return norm(wet(fit((0, s), (0, whoosh(.88, 500, 3600, .95, 2.4) * .35)), .6, .22), .45)
def beam(k):
    x = t(.55); s = np.tanh(sum(np.sin(glide(.55, f, f * .6) + 2.5 * np.sin(2 * np.pi * 61 * x)) for f in (294, 441, 880)) * 1.2) * decay(.55, .16, .004)
    return norm(wet(np.tanh(fit((0, s * .7), (0, crunch(.4, 600, 6500, .07) * .9), (0, thump(140, 40, .4, .12) * .9)) * 1.3), .9, .26), .7)


# name -> (function, number of takes)
ALL = dict(swing=(swing, 3), swingPike=(swing_pike, 3), swingFist=(swing_fist, 3), hit=(hit, 4), hitHeavy=(hit_heavy, 2), enemyHurt=(enemy_hurt, 3),
           playerHurt=(player_hurt, 2), dash=(dash, 2), cast=(cast, 2), special=(special, 1), slam=(slam, 1), death=(death, 3), explode=(explode, 2),
           shoot=(shoot, 2), orbs=(orbs, 2), pickup=(pickup, 1), coin=(coin, 3), heal=(heal, 1), boon=(boon, 1), door=(door, 1), roar=(roar, 2),
           urn=(urn, 2), spikes=(spikes, 1), portal=(portal, 1), lightning=(lightning, 2), step=(step, 4), ui=(ui, 1), clear=(clear, 1),
           defeat=(defeat, 1), victory=(victory, 1), block=(block, 3), growl=(snarl, 3), dig=(dig, 2), charge=(charge, 1), beam=(beam, 2))
