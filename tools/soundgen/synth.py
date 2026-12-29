"""Instruments and effects shared by sfx.py and music.py. Everything is computed from scratch with numpy."""
import numpy as np

SR = 44100
rng = np.random.default_rng(7)


def t(dur): return np.arange(int(dur * SR)) / SR
def hz(midi): return 440.0 * 2 ** ((midi - 69) / 12)
def noise(n): return rng.standard_normal(n)


def band(x, lo=None, hi=None, soft=0.25):
    """Zero-phase band filter with gentle edges (log-frequency)."""
    n = len(x)
    f = np.fft.rfftfreq(n, 1 / SR) + 1e-6
    g = np.ones_like(f)
    if lo: g *= 1 / (1 + (lo / f) ** (1 / soft))
    if hi: g *= 1 / (1 + (f / hi) ** (1 / soft))
    return np.fft.irfft(np.fft.rfft(x) * g, n)


def adsr(n, a, r, curve=1.0):
    """Attack and release in seconds, flat between."""
    e = np.ones(n)
    na, nr = min(n, max(1, int(a * SR))), min(n, max(1, int(r * SR)))
    e[:na] *= np.linspace(0, 1, na) ** curve
    e[-nr:] *= np.linspace(1, 0, nr) ** 1.6
    return e


def decay(dur, tau, a=0.002):
    x = t(dur)
    e = np.exp(-x / tau) * np.minimum(1, x / a)
    k = min(len(e), int(0.01 * SR))
    e[-k:] *= np.linspace(1, 0, k)
    return e


def glide(dur, f0, f1, power=1.0):
    p = (t(dur) / dur) ** power
    return np.cumsum(f0 * (f1 / f0) ** p) / SR * 2 * np.pi


def modes(dur, freqs, amps, taus, a=0.0008):
    """Struck object: a sum of decaying partials."""
    x = t(dur)
    out = np.zeros_like(x)
    for f, m, tau in zip(freqs, amps, taus):
        if f < SR / 2.2:
            out += m * np.sin(2 * np.pi * f * x + rng.uniform(0, 6.28)) * np.exp(-x / tau)
    out *= np.minimum(1, x / a)
    k = min(len(out), int(0.02 * SR))
    out[-k:] *= np.linspace(1, 0, k)
    return out


# --- Pitched instruments. Each returns a mono note. ---

def strings(f, dur, a=0.5, r=0.7, bright=9, voices=4):
    n = int((dur + r) * SR); x = np.arange(n) / SR
    out = np.zeros(n)
    for v in range(voices):
        det = 1 + (v - (voices - 1) / 2) * 0.0028
        vib = 0.0022 * np.sin(2 * np.pi * (4.6 + 0.35 * v) * x + v) * np.minimum(1, x / 0.8)
        ph = 2 * np.pi * np.cumsum(f * det * (1 + vib)) / SR + rng.uniform(0, 6.28)
        for k in range(1, 26):
            if f * k > 9000: break
            out += np.sin(k * ph) / k * np.exp(-k / bright)
    return out / voices * adsr(n, a, r)


def ostinato(f, dur, bright=12):
    """Short bowed stroke."""
    n = int((dur + 0.12) * SR); x = np.arange(n) / SR
    out = np.zeros(n)
    for det in (0.9975, 1.0, 1.0031):
        ph = 2 * np.pi * f * det * x + rng.uniform(0, 6.28)
        for k in range(1, 22):
            if f * k > 8000: break
            out += np.sin(k * ph) / k * np.exp(-k / bright)
    out += band(noise(n), 900, 4000) * 0.12 * np.exp(-x / 0.03)
    return out / 3 * adsr(n, 0.018, 0.12) * (0.35 + 0.65 * np.exp(-x / (dur * 0.55)))


def choir(f, dur, a=0.9, r=1.1, vowel="ah"):
    forms = {"ah": [(650, 90, 1), (1080, 110, .55), (2650, 170, .16)], "oh": [(430, 80, 1), (820, 90, .45), (2500, 170, .08)],
             "oo": [(320, 70, 1), (700, 90, .2), (2300, 150, .04)]}[vowel]
    n = int((dur + r) * SR); x = np.arange(n) / SR
    out = np.zeros(n)
    for v in range(4):
        det = 1 + (v - 1.5) * 0.0042
        vib = 0.0045 * np.sin(2 * np.pi * (4.9 + 0.27 * v) * x + v * 1.7)
        ph = 2 * np.pi * np.cumsum(f * det * (1 + vib)) / SR + rng.uniform(0, 6.28)
        for k in range(1, 30):
            fk = f * k
            if fk > 4200: break
            g = sum(w * np.exp(-((fk - c) / (bw * 1.9)) ** 2) for c, bw, w in forms) + 0.05 / k
            out += g * np.sin(k * ph)
    out += band(noise(n), 1500, 5000) * 0.02
    return out / 4 * adsr(n, a, r)


def brass(f, dur, a=0.07, r=0.25, power=1.0):
    n = int((dur + r) * SR); x = np.arange(n) / SR
    e = adsr(n, a, r) * (0.75 + 0.25 * np.exp(-x / 0.25))
    out = np.zeros(n)
    for det in (0.997, 1.0025):
        ph = 2 * np.pi * f * det * x + 0.12 * np.sin(2 * np.pi * 5.1 * x) + rng.uniform(0, 6.28)
        for k in range(1, 20):
            if f * k > 7000: break
            out += np.sin(k * ph) * k ** -0.75 * e ** (1 + k * 0.22 / power) * np.exp(-k / (9 * power))
    return out / 3


def organ(f, dur, a=0.05, r=0.5):
    n = int((dur + r) * SR); x = np.arange(n) / SR
    out = np.zeros(n)
    for m, w in ((0.5, .7), (1, 1), (1.5, .35), (2, .6), (3, .3), (4, .35), (6, .12), (8, .14)):
        for det in (0.9985, 1.0016):
            out += w * np.sin(2 * np.pi * f * m * det * x + rng.uniform(0, 6.28))
    return out / 5 * adsr(n, a, r)


def pluck(f, dur=2.4, bright=1.0):
    x = t(dur)
    out = np.zeros_like(x)
    for k in range(1, 24):
        fk = f * k * (1 + 0.00012 * k * k)
        if fk > 9000: break
        out += np.sin(2 * np.pi * fk * x) * abs(np.sin(k * 0.62)) / k * np.exp(-x * (1.1 + 0.55 * k / bright))
    return out * np.minimum(1, x / 0.002) * adsr(len(x), 0.001, 0.2)


def bell(f, dur=5.0):
    return modes(dur, [f * r for r in (0.5, 1, 1.19, 1.5, 2, 2.74, 3.0, 4.07, 5.4)],
                 [.5, 1, .55, .3, .6, .25, .2, .15, .08], [3.2, 2.4, 1.8, 1.4, 1.2, .7, .6, .4, .25], 0.002)


def marimba(f, dur=0.9):
    """Dry bone-like knock with a pitch."""
    out = modes(dur, [f, f * 3.93, f * 9.2], [1, .3, .12], [.22, .07, .03])
    out[:900] += band(noise(900), 1500, 6000) * 0.15 * np.exp(-np.arange(900) / 180)
    return out


def flute(f, dur, a=0.12, r=0.3):
    n = int((dur + r) * SR); x = np.arange(n) / SR
    e = adsr(n, a, r)
    ph = 2 * np.pi * np.cumsum(f * (1 + 0.006 * np.sin(2 * np.pi * 4.8 * x) * np.minimum(1, x / 0.6))) / SR
    tone = np.sin(ph) + 0.28 * np.sin(2 * ph) + 0.1 * np.sin(3 * ph)
    return (tone + band(noise(n), f * 0.8, f * 3) * 0.35) * e * 0.8


def sub(f, dur, a=0.4, r=0.8):
    n = int((dur + r) * SR); x = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * x) + 0.4 * np.sin(4 * np.pi * f * x) + 0.22 * np.sin(6 * np.pi * f * x + 1)
    return s * (1 + 0.18 * np.sin(2 * np.pi * 0.23 * x)) * adsr(n, a, r)


# --- Drums ---

def taiko(size=1.0, dur=1.3):
    f = 58 / size
    x = t(dur)
    body = np.sin(glide(dur, f * 2.4, f, 0.22)) * np.exp(-x / (0.30 * size))
    over = np.sin(glide(dur, f * 4.1, f * 2.3, 0.2)) * np.exp(-x / 0.09) * 0.5
    slap = band(noise(len(x)), 300, 2600) * np.exp(-x / 0.028) * 0.55
    return np.tanh((body + over + slap) * 1.4) * np.minimum(1, x / 0.001)


def frame(dur=0.35):
    x = t(dur)
    return (np.sin(glide(dur, 330, 190, 0.3)) * np.exp(-x / 0.06) + band(noise(len(x)), 900, 5000) * np.exp(-x / 0.035) * 0.8) * adsr(len(x), .0008, .05)


def anvil(f=520, dur=1.6):
    r = (1, 1.51, 2.17, 2.76, 3.63, 4.41, 5.9, 7.3)
    return modes(dur, [f * k for k in r], [.6, .8, 1, .7, .6, .4, .3, .2], [.5, .45, .35, .3, .2, .16, .1, .07])


def shaker(dur=0.12):
    x = t(dur)
    return band(noise(len(x)), 4000, 11000) * np.minimum(1, x / 0.02) * np.exp(-x / 0.03)


# --- Space and finishing ---

def room_ir(seconds, damp=5000, width=1.0):
    n = int(seconds * 1.6 * SR); x = np.arange(n) / SR
    env = np.exp(-x * 6.9 / seconds) * np.minimum(1, x / 0.012)
    left, right = noise(n), noise(n)
    mid = (left + right) / 2
    out = []
    for c in (left, right):
        c = (mid * (1 - width) + c * width) * env
        dark = band(c, 160, damp * 0.35)
        out.append(band(c, 160, damp) * np.exp(-x * 3 / seconds) + dark)
    ir = np.array(out)
    return ir / np.sqrt((ir ** 2).sum(axis=1, keepdims=True))


def norm(x, peak): return x * peak / (np.abs(x).max() + 1e-9)
