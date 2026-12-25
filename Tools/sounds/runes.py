"""Runes, powers, signals and buttons: every sound in the second table of CATALOGUE.md.

`python3 runes.py` makes them all, `python3 runes.py beam match_3` only those named.
The recorded harp, glockenspiel, triangle, cymbals and bass drum come from `fetch.sh`, the other instruments from a SoundFont (see kit.py).
A sound is a stack of layers, and each layer is brought to a loudness of its own first, so the numbers in a stack are the mix as the ear hears it.
"""
import os
import sys
from functools import lru_cache
from multiprocessing import Pool

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")  # two processes are enough, the machine is shared

import numpy as np
from scipy import interpolate, signal

import kit
import music_hall as hall
from kit import GENERAL, RATE, band, bell, blow, clock, count, db, decay, dice, drive, fade, high, level, loudness, low, modal, noise, pan, play, put, ring_in, room, shelf

FIVE = [62, 64, 67, 69, 72, 74, 76, 79, 81, 84, 86]  # D4 E4 G4 A4 C5 D5 E5 G5 A5 C6 D6
HARP, CELESTA, DULCIMER = 46, 8, 15
FLUTE, PAN_FLUTE, SHAKUHACHI, OBOE, REED, SHAWM = 73, 75, 77, 68, 69, 111
AAH, OOH, SPACE, STRINGS, TREMOLO = 52, 53, 91, 49, 44
HORN, TROMBONE, TUBA, BRASS, TIMPANI, TAIKO, SWELL = 60, 57, 58, 61, 47, 116, 119


# ---- mixing ----

def hz(pitch):
    return 440 * 2 ** ((pitch - 69) / 12)


def both(x):
    """Mono to the same on both sides."""
    return x if x.ndim == 2 else np.stack([x, x], axis=1)


def at_level(x, lufs):
    """Scales a layer to a loudness, without touching its peaks."""
    return x * db(lufs - loudness(x))


def meet(out, x, at, reach=0.0045):
    """The moment close after `at` when the waves of `x` run with those already in `out`, so that notes of one pitch add up instead of eating each other."""
    k, n = count(at) if at else 0, min(count(0.5), len(x), len(out) - count(at) - count(reach))
    if n < count(0.25) or not np.any(out):
        return at
    lags = range(0, count(reach), 4)
    return at + max(lags, key=lambda i: float(out[k + i:k + i + n] @ x[:n])) / RATE


def stack(seconds, *layers, wide=False):
    """Lays sounds over each other. A layer is (sound, loudness, start) and, for a mono sound in a stereo stack, its side from -1 to 1.
    In mono, long layers move by a few milliseconds to agree with the first one, so the layer that carries the attack comes first."""
    out = np.zeros((count(seconds), 2)) if wide else np.zeros(count(seconds))
    for x, lufs, at, *side in layers:
        x = at_level(x, lufs)
        if wide:
            x = pan(x, side[0] if side else 0) if x.ndim == 1 else x
        else:
            at = meet(out, x, at)
        put(out, x, at)
    return fade(out, 0, 0.012)


def line(seconds, *points):
    """A curve through (time, value) points, straight in between."""
    t, v = zip(*points)
    return np.interp(clock(seconds), t, v)


def shaped(x, *points):
    """`x` under a volume curve given in (time, dB) points."""
    curve = db(line(len(x) / RATE, *points))
    return x * (curve if x.ndim == 1 else curve[:, None])


def widen(x, rng, amount=0.5, length=0.018):
    """Mono to a wide stereo that folds back to the same mono: the difference of the sides is a scattered copy of the sound."""
    h = np.zeros(count(length))
    h[np.sort(rng.integers(20, len(h), 14))] = rng.choice([-1, 1], 14) * np.linspace(1, 0.3, 14)
    side = high(signal.fftconvolve(x, h / np.sqrt((h ** 2).sum()))[:len(x)], 160)
    return np.stack([x + side * amount, x - side * amount], axis=1)


def narrow_lows(x, f=140):
    """Everything below `f` goes to the middle, where weight belongs, and the rest a little closer, so that nothing is lost on one speaker."""
    mid, side = x.mean(axis=1), (x[:, 0] - x[:, 1]) / 2 * 0.85
    side = high(side, f)
    return np.stack([mid + side, mid - side], axis=1)


def finish(x, lufs, begin=0.0005, end=0.08, ease=0.0, ceiling=0.89):
    """The last step of every sound: no rumble below hearing, `ease` dB less where ears tire, soft ends, the level of the catalogue."""
    x = high(x, 28, 2)
    if ease:
        x = bell(x, 3400, -ease, 0.75)
    return level(fade(x, begin, end), lufs, ceiling)


# ---- sampled strokes ----

def cents_off(x, f):
    """How far a sampled note is from the pitch it should have, by its strongest harmonic."""
    n = 2 ** 19
    begin = int(np.argmax(np.abs(x))) + count(0.03)
    part = x[begin:begin + count(0.8)]
    s, freqs = np.abs(np.fft.rfft(part * np.hanning(len(part)), n)), np.fft.rfftfreq(n, 1 / RATE)
    best = (0, 0.0)
    for k in (1, 2, 3):
        near = (freqs > f * k * 0.965) & (freqs < f * k * 1.036)
        i = int(np.argmax(s * near))
        best = max(best, (s[i], 1200 * np.log2(freqs[i] / (f * k))))
    return best[1]


def retune(x, cents):
    """Plays a sound faster or slower by a few cents."""
    ratio = 2 ** (cents / 1200)
    return interpolate.CubicSpline(np.arange(len(x)), x)(np.arange(0, len(x) - 1, ratio))


@lru_cache(maxsize=None)
def strokes(program, notes, hold=0.8, seconds=2.0, font=GENERAL, bank=0, top=127):
    """Single notes ((pitch, velocity), ...) of one instrument, each in tune, mono, and beginning with its first sound.
    Notes above `top` are played there and tuned up, for instruments whose highest samples are thin."""
    gap = seconds + 0.6
    tape = play([(i * gap + 0.05, min(p, top), v, hold) for i, (p, v) in enumerate(notes)], program, bank, font, seconds=len(notes) * gap).mean(axis=1)
    out = []
    for i, (p, _) in enumerate(notes):
        x = tape[count(i * gap + 0.04):count((i + 1) * gap)]
        begins = int(np.nonzero(np.abs(x) > np.abs(x).max() * 0.02)[0][0])
        x = x[max(begins - 24, 0):]
        x = retune(x, max(p - top, 0) * 100 - cents_off(x, hz(min(p, top))))
        out.append(fade(x[:count(seconds)], 0.0005, 0.05))
    return out


def stroke(program, pitch, velocity=85, hold=0.8, seconds=2.0, font=GENERAL, bank=0):
    """One note of an instrument, in tune."""
    return strokes(program, ((pitch, velocity),), hold, seconds, font, bank)[0]


# ---- bodies of bronze, glass, skin, wood and stone ----

def ringing(freqs, gains, t60s, seconds, contact):
    """Touches a body for no longer than its lowest tone allows, and keeps only what rings: no dull push at the start."""
    f = min(freqs)
    return high(blow(modal(freqs, gains, t60s, seconds), min(contact, 0.4 / f)), f * 0.6, 2)


def bowl(f, seconds, t60, rng, light=1.0, contact=0.0012):
    """A small bronze bowl. Each of its tones is a pair a little apart, so it breathes slowly instead of standing still."""
    ratios, gains = np.array([1, 2.0, 2.67, 4.02, 5.34, 8.06]), np.array([1, 0.16, 0.3, 0.1, 0.12, 0.04]) * np.array([1, 1, light, light, light, light])
    freqs, louds, t60s = [], [], []
    for r, g in zip(ratios, gains):
        apart = rng.uniform(0.5, 1.5) * (0.6 + 0.4 * r) / 2
        for share, off in ((0.78, 0), (0.22, apart)):
            freqs.append(f * r + off)
            louds.append(g * share * rng.uniform(0.85, 1.15) / (1 + (f * r / 3000) ** 3))
            t60s.append(t60 / r ** 0.7 * rng.uniform(0.85, 1.15))
    return ringing(freqs, louds, t60s, seconds, contact)


def glass(f, seconds, t60, rng, light=1.0, contact=0.0015):
    """A thin goblet touched softly."""
    freqs, louds, t60s = [], [], []
    for r, g in zip([1, 2.31, 4.24, 6.6], [1, 0.34 * light, 0.12 * light, 0.05 * light]):
        for share, off in ((0.75, 0), (0.25, rng.uniform(0.8, 2.2) * r)):
            freqs.append(f * r + off)
            louds.append(g * share * rng.uniform(0.8, 1.2) / (1 + (f * r / 3200) ** 3))
            t60s.append(t60 / r ** 0.6 * rng.uniform(0.8, 1.2))
    return ringing(freqs, louds, t60s, seconds, contact)


def gong(f, seconds, t60, rng, bloom=0.25, bright=2600, modes=90):
    """A great bronze gong: a clear low tone, then a wash of crowded tones that wakes up a moment after the blow."""
    t = clock(seconds)
    out = np.zeros(len(t))
    ladder = [(1, 1.0), (1.5, 0.35), (2, 0.6), (3, 0.42), (4, 0.25), (6, 0.12)]
    crowd = [(r, 0.2 / r ** 0.45) for r in np.exp(rng.uniform(np.log(1.9), np.log(bright / f), modes))]
    for i, (r, g) in enumerate(ladder + crowd):
        pitch = f * r * (1 + rng.uniform(-0.0012, 0.0012))
        ring = t60 / max(r, 1) ** 0.42 * rng.uniform(0.7, 1.2)
        wakes = 0.004 if i < len(ladder) else bloom * (r * f / bright) ** 0.6 * rng.uniform(0.5, 1.4)
        out += g * np.sin(2 * np.pi * pitch * t + rng.uniform(0, 6.28) * (i >= len(ladder))) * (1 - np.exp(-t / wakes)) * 10 ** (-3 * t / ring)
    return out


def skin(f, seconds, t60, rng, slap=0.4, contact=0.003):
    """A frame drum under the hand: a stretched skin and the slap of the fingers."""
    ratios = np.array([1, 1.59, 2.14, 2.30, 2.65, 2.92, 3.16, 3.5, 3.6, 4.06])
    gains = np.array([1, 0.55, 0.32, 0.25, 0.2, 0.16, 0.12, 0.1, 0.08, 0.06]) * rng.uniform(0.7, 1.3, 10)
    t = clock(seconds)
    body = modal(f * ratios * rng.uniform(0.99, 1.01, 10), gains, t60 / ratios ** 0.9, seconds)
    drop = thump(seconds, f * 1.5, f, 0.02, t60)
    hand = band(noise(seconds, rng), 350, 2600) * np.exp(-t / 0.007) * slap
    return blow(body, contact) + drop * 0.5 + hand * 0.35


def knock(f, seconds, rng, damp=0.05, contact=0.0006):
    """A small hard thing of wood or stone meets another: a few tones that die at once."""
    ratios = np.array([1, 1.83, 2.71, 3.6, 4.9]) * rng.uniform(0.94, 1.06, 5)
    gains = np.array([1, 0.7, 0.45, 0.25, 0.14]) * rng.uniform(0.6, 1.3, 5) / (1 + (f * ratios / 3500) ** 2)
    touch = band(noise(seconds, rng), 700, 3800) * np.exp(-clock(seconds) / 0.002) * 0.3
    return ringing(f * ratios, gains, damp / ratios ** 0.5, seconds, contact) + touch


def thump(seconds, start, end, fall, t60, attack=0.002):
    """Weight: a tone that drops from `start` to `end` Hz and dies."""
    t = clock(seconds)
    f = end + (start - end) * np.exp(-t / fall)
    return np.sin(2 * np.pi * np.cumsum(f) / RATE) * decay(seconds, t60, attack)


# ---- light, air and fire ----

def moving(x, width, *points):
    """Noise through a window that wanders: `points` are (time, Hz) and `width` is in octaves."""
    f, t, s = signal.stft(x, RATE, nperseg=1024, noverlap=768)
    times, centres = zip(*points)
    centre = np.interp(t, times, np.log2(centres))
    s *= np.exp(-0.5 * ((np.log2(np.maximum(f, 20))[:, None] - centre[None, :]) / width) ** 2)
    y = signal.istft(s, RATE, nperseg=1024, noverlap=768)[1]
    return np.pad(y, (0, max(0, len(x) - len(y))))[:len(x)]


def snaps(seconds, times, pitches, gains, rng, cycles=2.5, sides=None):
    """Many tiny cracks, each a tone pair that dies after a few of its own cycles. With `sides` it is stereo."""
    out = np.zeros((count(seconds), 2)) if sides is not None else np.zeros(count(seconds))
    for i, (at, f, g) in enumerate(zip(times, pitches, gains)):
        n = max(int(cycles * 4 * RATE / f), 12)
        t = np.arange(n) / RATE
        x = (np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28)) + 0.6 * np.sin(2 * np.pi * f * rng.uniform(1.25, 2.3) * t + rng.uniform(0, 6.28))) * np.exp(-t * f / cycles)
        x[:4] *= [0.2, 0.5, 0.8, 0.95]
        put(out, x if sides is None else pan(x, sides[i]), at, g)
    return out


def chances(seconds, rate, rng, cluster=0.35, spread=0.006):
    """Irregular moments, `rate` (a curve or a number) of them per second; some of them set off others right behind them."""
    curve = np.broadcast_to(rate, (count(seconds),))
    n = rng.poisson(curve.sum() / RATE)
    c = np.cumsum(curve)
    first = np.searchsorted(c, rng.uniform(0, c[-1], n)) / RATE
    more = np.concatenate([[a + rng.exponential(spread) for _ in range(rng.integers(1, 5))] for a in first[rng.random(n) < cluster]] or [[]])
    return np.sort(np.concatenate([first, more]))


def tear(seconds, rng, rate, pitch, spread=1.6, wild=0.9, sides=None, cycles=2.5):
    """Air or stone torn open: hundreds of irregular cracks. `rate` is per second; `pitch` in Hz; both may be curves from `line`. `sides` is a function of time."""
    times = chances(seconds, rate, rng)
    pitch = np.broadcast_to(pitch, (count(seconds),))
    k = np.minimum((times * RATE).astype(int), len(pitch) - 1)
    pitches = np.clip(pitch[k] * 2 ** rng.normal(0, spread / 2, len(k)), 60, 11000)
    gains = rng.lognormal(0, wild, len(k)) * (400 / pitches) ** 0.35
    return snaps(seconds, times, pitches, gains, rng, cycles, None if sides is None else np.clip([sides(a) for a in times], -1, 1))


def glitter(seconds, rng, rate, pitches, length=0.09, sides=None, dark=0.35):
    """Motes of light: tiny soft bells on the five tones, each a cluster rather than one pure tone."""
    times = chances(seconds, rate, rng, cluster=0.15, spread=0.03)
    out = np.zeros((count(seconds), 2)) if sides is not None else np.zeros(count(seconds))
    for at in times:
        f = hz(rng.choice(pitches)) * 2 ** (rng.normal(0, 4) / 1200)
        n = count(length * rng.uniform(0.6, 1.8))
        t = np.arange(n) / RATE
        x = sum(g * np.sin(2 * np.pi * f * r * t + rng.uniform(0, 6.28)) * np.exp(-t * r ** 0.5 * 5 / t[-1]) for r, g in ((1, 1), (1.004, 0.7), (2.01, 0.25 * dark), (2.76, 0.3 * dark)))
        x *= np.minimum(1, t / 0.004) * np.linspace(1, 0, n) ** 0.5
        put(out, x if sides is None else pan(x, float(rng.uniform(-1, 1) * sides)), at, rng.lognormal(0, 0.5) * (700 / f) ** 0.5)
    return out


def gleam(seconds, rng, rate, sides=None):
    """Gold dust in the light: very high, very quiet specks, above the range that tires the ear."""
    times = chances(seconds, rate, rng, cluster=0.3, spread=0.02)
    n = len(times)
    x = snaps(seconds, times, rng.uniform(5600, 9800, n), rng.lognormal(0, 0.7, n), rng, 26, None if sides is None else rng.uniform(-sides, sides, n))
    return high(x, 4500)


def flutter(seconds, rng, speed, depth=0.6):
    """An uneven trembling around 1, for flames and wings."""
    x = low(rng.standard_normal(count(seconds) + RATE), speed, 2)[RATE:]
    return np.clip(1 + depth * x / max(np.std(x), 1e-9), 0.05, None)


def early(x, share=0.006):
    """Cuts whatever silence stands before the first sound."""
    m = np.abs(x) if x.ndim == 1 else np.abs(x).max(axis=1)
    return x[max(int(np.nonzero(m > m.max() * share)[0][0]) - 4, 0):]


# ---- the magic of a match ----

LADDER = [p for p in range(36, 116) if p % 12 in (0, 2, 4, 7, 9)]  # the five tones, all the way up
HIGH = [p for p in LADDER if 86 <= p <= 98]  # where gold and glass shine, just below what tires the ear


@lru_cache(maxsize=None)
def recorded(kind, pitch, nth=0, seconds=2.0):
    """One stroke on a recorded instrument, in tune, stereo, from its first sound on. `nth` takes a neighbour's recording for another colour."""
    some = sorted(hall.recordings(kind), key=lambda r: abs(r[0] - pitch))
    from_pitch, _, _, x = some[min(nth, len(some) - 1)]
    ratio = 2 ** ((pitch - from_pitch) / 12)
    x = x[max(hall.begin(x, 0.03) - 24, 0):]
    x = hall.bent(x, ratio, min(count(seconds), int(len(x) / ratio) - 4))
    return fade(x, 0.0004, min(0.3, len(x) / RATE * 0.4))


@lru_cache(maxsize=None)
def recording(name, seconds, lo=30, hi=16000):
    """A recorded sound without a tone of its own, from its first moment on: `cymbal/crash1`. Stereo."""
    x = hall.read(next(hall.SAMPLES.glob(name + ".*")))
    x = x[max(hall.begin(x, 0.05) - 48, 0):][:count(seconds)]
    return fade(high(low(x, hi), lo), 0.0005, len(x) / RATE * 0.4)


def santur(f, seconds, t60, rng, bright=1.0):
    """A course of three metal strings under a light wooden hammer: together, but never quite. The bite is in its upper tones, and they are the first to go."""
    freqs, gains, t60s = [], [], []
    for _ in range(3):
        off, n = 2 ** (rng.normal(0, 2.5) / 1200), 1
        while f * n < 9500 and n < 26:
            freqs.append(f * off * n * np.sqrt(1 + 0.00022 * n * n))
            gains.append(abs(np.sin(np.pi * n * 0.137)) / n ** (1.25 - 0.45 * bright) * rng.uniform(0.8, 1.2))
            t60s.append(t60 / (1 + 0.16 * (n - 1)) * rng.uniform(0.85, 1.15))
            n += 1
    return ringing(freqs, gains, t60s, seconds, 0.00022)


def ting(f, seconds, t60, rng, dust=1.0):
    """A sliver of gold leaf and glass: a clear tone, two that belong to thin metal, and hardly anything where ears tire."""
    freqs, gains, t60s = [], [], []
    for r, g in ((1, 1), (2.756, 0.32), (5.404, 0.24 * dust), (8.93, 0.1 * dust)):
        tired = 0.22 if 2500 < f * r < 4600 else 1
        for off, share in ((0, 0.7), (rng.uniform(1.5, 5), 0.3)):
            freqs.append(f * r + off * r ** 0.5)
            gains.append(g * share * tired * rng.uniform(0.8, 1.2))
            t60s.append(t60 / r ** 0.55 * rng.uniform(0.85, 1.15))
    n = count(seconds)
    x = modal(freqs, gains, t60s, seconds)
    return high(blow(x, 0.0007) * np.minimum(1, np.arange(n) / 40), 300)


def motes(seconds, rng, rate, pitches, sides=1.0, length=0.3):
    """Sparks: tiny tuned bells of gold and glass that scatter left and right, never two in the same place. Stereo."""
    out, side = np.zeros((count(seconds), 2)), rng.choice([-1, 1])
    for at in chances(seconds, rate, rng, cluster=0.2, spread=0.022):
        f = hz(rng.choice(pitches))
        x = ting(f, min(length * 1.5, 0.8), length * rng.uniform(0.6, 1.4) * (1400 / f) ** 0.35, rng, rng.uniform(0.5, 1.6))
        side = -side
        put(out, pan(x, side * sides * rng.uniform(0.25, 1)), at, rng.lognormal(0, 0.25) * (1400 / f) ** 0.15)
    return out


def shine(seconds, rng, pitches, tremble=14):
    """Air that sings the five tones: each is a band of breath a few hertz wide, and both sides breathe on their own. Stereo."""
    t = clock(seconds)
    knots = np.arange(0, seconds + 0.2, 0.3 / tremble)
    out = np.zeros((len(t), 2))
    for p in pitches:
        for c in range(2):
            a, b = (interpolate.CubicSpline(knots, rng.standard_normal(len(knots)))(t) for _ in range(2))
            turn = 2 * np.pi * hz(p) * t
            out[:, c] += (a * np.cos(turn) + b * np.sin(turn)) * (1000 / hz(p)) ** 0.2
    return out


def gust(seconds, rng, width, *points):
    """A rush of air through a window that wanders, another one on each side. Stereo."""
    return np.stack([moving(noise(seconds, rng, -2), width, *points) for _ in range(2)], axis=1)


@lru_cache(maxsize=None)
def held(program, chord, velocity=100):
    """A chord that already sounds: the slow beginning of the voices is cut away, so that they can come as fast as light does. Stereo."""
    return play([(0, p, velocity, 2.6) for p in chord], program, seconds=2.6)[count(0.35):]


def breathed(program, chord, seconds, *points):
    """That chord under a curve of its own."""
    x = held(program, tuple(chord))[:count(seconds)]
    return shaped(x, *points)


DEEP = ("bassdrum/bdrum_fff_1", "bassdrum/bdrum_ff_1", "bassdrum/bdrum_fff_2")

# How the strings run up to the tone of a match, in steps of the five tones.
RUNS = {3: ((-3, -1, 0), (-2, -1, 0), (-4, -2, 0), (-3, -2, 0)),
        4: ((-4, -2, -1, 0), (-5, -3, -1, 0), (-3, -2, -1, 0), (-5, -2, -1, 0)),
        5: ((-6, -4, -2, -1, 0), (-5, -4, -2, -1, 0), (-7, -5, -3, -1, 0), (-5, -3, -2, -1, 0))}


TAKES = (8, 6, 5, 4, 4, 4, 4, 4, 4, 4, 4)  # the first ones are heard hundreds of times


def match_level(step):
    """How loud a match is, in LUFS: -17.5 at first, and a fifth of a decibel more with every step up to the eighth."""
    return -17.5 + 0.2 * min(step, 8)


def match(step, take):
    """The reward of the game. Gold and glass are struck, strings run up to the tone of the step in a tenth of a second, just before the stone gives way,
    air and light open to both sides, a warm push is felt under it, and sparks scatter. Each step of the chain is higher, wider and brings somebody new:
    voices from the third match on, a deep drum and a longer run from the fourth, bronze, horns and a rising sweep from the sixth, a cymbal and a
    whole choir from the ninth."""
    pitch, rng, up = FIVE[step], dice(1000 + step * 20 + take), step / 10
    home, s, side = LADDER.index(pitch), 1.05 + 0.7 * up, -1 if take % 2 else 1
    many = 3 + (take % 3 == 1) if step < 2 else 4 if step == 2 else 5
    steps, over = RUNS[many][take % 4], rng.uniform(0.092, 0.108) + 0.016 * min(step, 5) / 5
    layers = []

    # the strike, at once
    clear = pitch + (24 if step < 5 else 12)
    edge = shaped(band(noise(0.05, rng), 4800, 9500) + 0.7 * band(noise(0.05, rng), 700, 2100), (0, 0), (0.05, -40))
    layers += [(ting(hz(clear), 0.8, 0.5, rng, 1.3), -18.5, 0, 0.12 * side), (ting(hz(min(clear + 12, 98)), 0.6, 0.35, rng, 1.0), -21, 0.002, -0.3 * side),
               (recorded("glockenspiel", clear if clear < 96 else clear - 12, take % 2, 0.8), -23, 0),
               (widen(fade(edge, 0.0015, 0.01), rng, 0.6, 0.006), -27, 0), (knock(rng.uniform(900, 1100), 0.06, rng, 0.03, 0.0007), -30, 0),
               (recording(("triangle/hit1", "triangle/hit2")[take % 2], 0.6, 5200), -33 - 2 * up, 0)]

    # the strings
    for i, k in enumerate(steps):
        p, at, last = LADDER[home + k], over * (i / (many - 1)) ** 0.9, k == 0
        place, soft = side * (-0.75 + 1.1 * i / (many - 1)), 0 if last else -5 + 1.5 * i / (many - 1) + (2.5 if i == 0 else 0)
        layers += [(hall.turned(recorded("harp", p, take % 2 if last else 0, s - at), 0.6 * place), -24.5 + up + soft + last, at),
                   (santur(hz(p), min(s - at, 1.1), (1.1 if last else 0.6) * (440 / hz(p)) ** 0.25, rng, 1.15 - 0.4 * up), -21.5 + soft + last, at, place),
                   (low(strokes(DULCIMER, tuple((q, 100) for q in LADDER[8:36]), hold=1.2, top=86)[LADDER.index(p) - 8], 8500, 1), -24 + soft, at, place)]
        for octaves, gain in ((12, -22.5), (24, -22.5)):
            if p + octaves <= 96:
                layers.append((ting(hz(p + octaves), 0.7, 0.5, rng), gain + soft + (2.5 if last else 0) - 3 * up, at, -place))
    layers += [(bowl(hz(pitch), s - over, 1.3, rng, 1.6 - 1.2 * up, 0.0006), -27, over, -0.1 * side),
               (glass(hz(pitch + 12), s - over, 0.9, rng, 1.0 - 0.8 * up, 0.0008), -27 - 3 * up, over, 0.2 * side)]

    # air and light, opening
    opens = 0.10 + 0.05 * up
    rush = gust(0.62 + 0.5 * up, rng, 0.6, (0, 500), (opens, 2000), (0.5, 1100), (1.2, 800))
    layers += [(shaped(rush, (0, -16), (opens * 0.6, 0), (opens * 1.6, -3), (0.5 + 0.35 * up, -34), (1.2, -60)), -26.5 + 2 * up, 0),
               (shaped(gust(0.6 + 0.5 * up, rng, 0.35, (0, 5200), (opens * 1.5, 8200), (1.2, 7000)), (0, -10), (opens, 0), (0.45 + 0.4 * up, -30), (1.2, -60)), -29.5 + 1.5 * up, 0),
               (shaped(shine(s, rng, [q for q in HIGH + [110, 112, 115] if (q - pitch) % 12 in (0, 2, 5, 7)], 11), (0, -12), (opens + 0.06, 0), (0.4, -5), (s * 0.8, -30), (s, -60)), -18.5 - 0.5 * up, 0)]

    # the push
    push = thump(0.3, 175 + 25 * up, 88 - 14 * up, 0.022, 0.2 + 0.12 * up, 0.003)
    layers.append((drive(push, 1.6), -25 + 1.5 * up, 0))

    # sparks, most of them on the tone itself, its fifth and its fourth, two or three octaves above, some like dust far beyond
    kin = [q for q in LADDER if q >= 86 and (q - pitch) % 12 in (0, 5, 7)]
    tones = HIGH + 2 * [q for q in kin if q <= 98 or q >= 108] + 3 * [q for q in HIGH if (q - pitch) % 12 == 0]
    thick = line(s - 0.06, (0, 44 + 30 * up), (0.25, 40 + 34 * up), (0.5, 16 + 26 * up), (s * 0.75, 4 + 9 * up), (s - 0.06, 0))
    layers.append((shaped(motes(s - 0.06, rng, thick, tones, 1.0, 0.36 + 0.06 * up), (0, -5), (0.1, 0), (s * 0.45, 0), (s, -14)), -16 + 0.5 * up, 0.06))
    layers.append((gleam(s, rng, line(s, (0, 90), (0.14, 240 + 260 * up), (0.5, 60 + 90 * up), (s, 0)), 1.0), -32 + 2 * up, 0))

    fifth = (57, 62, 69, 74) if pitch % 12 in (2, 9) else (55, 62, 67, 74) if pitch % 12 == 7 else (57, 64, 69, 76) if pitch % 12 == 4 else (55, 60, 67, 72)
    if step >= 2:  # a breath of voices
        grown = min(step - 2, 6) / 6
        layers.append((breathed(AAH, fifth[1:] if step < 6 else fifth, s, (0, -24), (0.09, -2), (0.16, 0), (0.42 + 0.35 * grown, -9), (s, -44)), -26 + 3.5 * grown, 0.01))
    if step >= 3:  # weight
        layers += [(recording(DEEP[take % 3], 0.9, 35, 900), -25 + 3 * up, 0), (thump(0.5, 120, 55, 0.03, 0.42), -27 + 3 * up, 0)]
        above = [LADDER[home + k] for k in (1, 2, 3)] if step < 9 else [LADDER[home + k] for k in (-2, -1, 0)]
        for i, p in enumerate(above):  # the run goes on in glass, softer, up and away
            layers.append((ting(hz(p if p > 80 else p + 12), 0.6, 0.45, rng, 0.8), -26 - i, over + 0.045 * (i + 1), side * (0.5 + 0.25 * i)))
    if step >= 5:  # bronze and horns glow, and light sweeps up
        glow = min(step - 5, 4) / 4
        layers += [(breathed(BRASS, fifth[:3], s, (0, -20), (0.1, 0), (0.3, -4), (0.7, -20), (s, -50)), -25 + 2.5 * glow, 0.005),
                   (breathed(HORN, fifth[:2], s, (0, -20), (0.11, 0), (0.45, -5), (s, -44)), -25 + 2 * glow, 0.005),
                   (gong(hz(fifth[1] - 12), s, 1.5, rng, 0.05, 2400, 50), -26 + glow, 0, 0.1),
                   (shaped(gust(0.75, rng, 0.4, (0, 600), (0.55, 2300), (0.75, 7500)), (0, -20), (0.42, 0), (0.75, -36)), -27.5 + 2 * glow, 0.03)]
    if step >= 8:  # everybody
        layers += [(shaped(recording(("cymbal/crash1", "cymbal/crash2")[take % 2], 1.7, 4800), (0, -8), (0.05, 0), (0.8, -14), (1.7, -40)), -31 + step - 8, 0),
                   (breathed(TREMOLO, (74, 81, 86), s, (0, -20), (0.14, 0), (0.7, -6), (s, -40)), -27 + 0.5 * (step - 8), 0.02),
                   (breathed(AAH, (62, 69, 74, 81), s, (0, -20), (0.16, 0), (0.8, -7), (s, -40)), -23.5 + 0.5 * (step - 8), 0.02)]
    x = stack(s, *layers, wide=True)
    x = ring_in(x, room(0.55 + 0.5 * up, dice(990 + take), bright=7000, dark=0.6), 0.16)[:count(s)]
    x = shelf(x, 1500, 7.5 - 3.5 * up)
    x = drive(x * db(-16 - loudness(x)), 0.9)
    x = shaped(x, (0, 0), (s * 0.5, 0), (s, -14))
    return finish(narrow_lows(x), match_level(step), 0.0008, 0.3, ease=6 + 2 * up, ceiling=0.72)


# ---- what one kind of rune adds ----

POP = -21  # the stone breaks at the same moment: whatever is to be heard beside it has to be clear within a tenth of a second


def embers(seconds, rng, rate, pitch):
    """Specks of burning gold that crackle to all sides. Stereo."""
    return tear(seconds, rng, rate, pitch, 1.3, 0.7, lambda t: rng.uniform(-1, 1), cycles=5)


def pop_sun(take):
    """A flare of golden fire: it catches with a thud, roars up, and a short glow of brass and bronze stands in it while embers fly."""
    rng, s = dice(1200 + take), 0.8
    root = (62, 69) if take % 2 == 0 else (57, 62)
    top = rng.uniform(1700, 2100)
    trembling = flutter(s, rng, 26, 0.6)[:, None]
    flame = shaped(gust(s, rng, 0.7, (0, 420), (0.045, top), (0.2, top * 0.6), (s, 350)) * trembling, (0, -12), (0.028, 0), (0.13, -4), (0.4, -19), (s, -44))
    heat = shaped(gust(s, rng, 0.4, (0, 5000), (0.06, 7600), (s, 5200)) * trembling, (0, -16), (0.03, 0), (0.12, -7), (0.45, -30), (s, -50))
    catch = drive(thump(0.3, 220, 92, 0.028, 0.2), 1.6) + 0.3 * band(noise(0.3, rng), 250, 1100) * np.exp(-clock(0.3) / 0.018)
    glow = low(breathed(BRASS, (root[0], root[1], root[0] + 12), s, (0, -16), (0.035, 0), (0.12, -3), (0.34, -20), (s, -50)), 3000, 1)
    bronze = bowl(hz(root[1]), s, 1.0, rng, 2.0, 0.0006) + 0.7 * bowl(hz(root[0] + 12), s, 0.9, rng, 1.6, 0.0006)
    gold = motes(s, rng, line(s, (0, 40), (0.2, 26), (0.5, 0), (s, 0)), (86, 93, 98), 1.0, 0.22)
    x = stack(s, (catch, -26, 0), (flame, -20.5, 0), (heat, -27, 0), (glow, -24, 0.004), (bronze, -25.5, 0.002), (gold, -21.5, 0.01),
              (embers(s, rng, line(s, (0, 900), (0.06, 420), (0.4, 90), (s, 0)), line(s, (0, 2100), (0.1, 1700), (s, 1300))), -25, 0),
              (gleam(s, rng, line(s, (0, 500), (0.2, 160), (s, 0)), 1.0), -33, 0), wide=True)
    return finish(narrow_lows(shelf(x, 1500, 3)), POP, end=0.25, ease=4, ceiling=0.6)


def bubble(f, rise, t60, seconds, closes=0.045):
    """Water closing over a drop: a tone that climbs to `f` as the bubble shrinks away."""
    t = clock(seconds)
    pitch = f * (1 - rise * np.exp(-t / closes))
    phase = 2 * np.pi * np.cumsum(pitch) / RATE
    return (np.sin(phase) + 0.18 * np.sin(2 * phase + 1)) * decay(seconds, t60, 0.004)


def pop_eye(take):
    """A drop falls in, others leap up after it, and the water they open sings on two tones."""
    rng, s = dice(1210 + take), 0.85
    tones = ((81, 86, 93, 98), (86, 81, 93, 98), (74, 81, 86, 93), (81, 93, 86, 98))[take]
    side, layers = -1 if take % 2 else 1, []
    for i, p in enumerate(tones):
        at = (0, 0.058, 0.108, 0.168)[i] + (rng.uniform(-0.006, 0.006) if i else 0)
        layers.append((bubble(hz(p), 0.5 - 0.05 * i, 0.3 - 0.035 * i, 0.4, 0.034), -20.5 - 0.8 * i, at, side * (0, 0.55, -0.7, 0.8)[i]))
    drops = np.zeros((count(s), 2))
    for at in 0.05 + 0.5 * np.sort(rng.beta(1.3, 2.2, 15)):
        put(drops, pan(bubble(hz(rng.choice((86, 91, 93, 98))) * rng.uniform(0.99, 1.01), 0.3, 0.07, 0.12, 0.012), rng.uniform(-1, 1)), at, rng.uniform(0.3, 1))
    t = clock(s)
    singing = np.zeros((count(s), 2))
    for i, p in enumerate((74, 81, 93)):
        sway = 2 * np.pi * np.cumsum(hz(p) * (1 + 0.0035 * np.sin(2 * np.pi * 5.6 * t + i * 2))) / RATE
        singing += pan((np.sin(sway) + 0.3 * np.sin(2 * sway) + 0.12 * np.sin(3 * sway)) * (1 - 0.35 * np.cos(2 * np.pi * 5.6 * t + i)), (0, -0.7, 0.7)[i]) / (1 + i * 0.5)
    singing = shaped(singing, (0, -30), (0.05, -10), (0.16, 0), (0.4, -7), (s, -42))
    splash = shaped(gust(0.25, rng, 0.6, (0, 1500), (0.05, 6000), (0.25, 5200)), (0, 0), (0.03, -4), (0.25, -44))
    layers += [(splash, -25, 0), (drops, -23.5, 0), (singing, -23, 0.01), (recorded("marimba", 81 if take % 2 else 74, 0, 0.6), -27, 0), (thump(0.2, 240, 130, 0.015, 0.1), -30, 0),
               (motes(s - 0.1, rng, line(s - 0.1, (0, 22), (0.4, 8), (s - 0.1, 0)), (93, 98, 110, 117), 1.0, 0.35), -21.5, 0.06)]
    x = ring_in(stack(s, *layers, wide=True), room(0.6, dice(1219), bright=5200, early=6, first=0.013), 0.25)[:count(s)]
    return finish(narrow_lows(shelf(x, 1500, 3)), POP, end=0.25, ease=4, ceiling=0.6)


def pop_scarab(take):
    """A glittering rush of wings from one side to the other: every beat is a puff of air and a rattle of tiny gold plates that ring."""
    rng, s, side = dice(1220 + take), 0.68, -1 if take % 2 else 1
    wings, plates = np.zeros((count(s), 2)), np.zeros((count(s), 2))
    at, beat, speed, tones = 0.0, 0, rng.uniform(36, 40), (86, 93, 98, 93, 105, 98)
    while at < s - 0.09:
        u = at / s
        g = (0.55 + 0.45 * np.sin(np.pi * min(1, (u + 0.12) ** 0.7))) * (1 - u) ** 0.8 * rng.uniform(0.8, 1.15)
        place = side * np.clip(-0.85 + 2.3 * u + rng.normal(0, 0.12), -1, 1)
        n = count(0.024)
        puff = (band(noise(0.024, rng), 900, 2300) + 0.8 * band(noise(0.024, rng), 4800, 8500)) * np.sin(np.linspace(0, np.pi, n)) ** 2
        k = rng.integers(4, 7)
        rattle = snaps(0.05, np.sort(rng.uniform(0, 0.012, k)), rng.choice((1175, 1760, 2349, 4699, 5274, 7040), k) * rng.uniform(0.99, 1.01, k), rng.uniform(0.3, 1, k), rng, 9)
        put(wings, pan(puff, place), at, g), put(wings, pan(rattle, place), at, g * 0.7)
        put(plates, pan(ting(hz(tones[(beat + take) % 6]), 0.4, 0.2, rng, 1.5), np.clip(place + rng.normal(0, 0.3), -1, 1)), at + rng.uniform(0, 0.006), g * (0.5 if beat % 2 else 1))
        at += rng.normal(1, 0.06) / (speed * (1 + 0.5 * u))
        beat += 1
    shell = knock(rng.uniform(560, 680), 0.12, rng, 0.06, 0.0005) + 0.5 * thump(0.12, 260, 150, 0.012, 0.08)
    x = stack(s, (wings, -21, 0), (plates, -20.5, 0), (shell, -26, 0), (gleam(s, rng, line(s, (0, 420), (0.3, 200), (s, 0)), 1.0), -31, 0),
              (santur(hz(74), 0.5, 0.35, rng, 1.3), -28, 0, -0.5 * side), wide=True)
    return finish(narrow_lows(x), POP, end=0.15, ease=5, ceiling=0.6)


def pop_ankh(take):
    """One beat of a great heart, and bronze that wakes with it, warm and golden, with a voice inside."""
    rng, s = dice(1230 + take), 1.0
    low_tone, tone = ((50, 62), (57, 69), (50, 69), (57, 62))[take]
    first = drive(thump(0.35, 150, 72, 0.025, 0.26, 0.003), 2.4) + 0.5 * skin(118, 0.35, 0.16, rng, 0.3, 0.003)
    second = drive(thump(0.3, 170, 88, 0.02, 0.2, 0.003), 2.2) + 0.5 * skin(140, 0.3, 0.12, rng, 0.3, 0.003)
    late = 0.145 + rng.uniform(0, 0.015)
    waves = 1 + 0.3 * np.sin(2 * np.pi * 6.3 * clock(s) + rng.uniform(0, 6))
    metal = bowl(hz(tone), s, 1.7, rng, 2.4, 0.0004) + 0.6 * bowl(hz(low_tone), s, 1.6, rng, 2.0, 0.0008) + 0.5 * bowl(hz(tone + 12), s, 1.2, rng, 2.0, 0.0004)
    bell_like = ting(hz(tone + 24), s, 0.8, rng, 1.2) + 0.7 * ting(hz(tone + 19 if tone == 62 else tone + 17), s, 0.7, rng, 0.8)
    voice = breathed(OOH, (low_tone, tone, 74), s, (0, -20), (0.06, -4), (0.2, 0), (0.45, -8), (s, -44))
    x = stack(s, (first, -26, 0, 0), (second, -26, late, 0), (metal * waves, -20.5, 0.002, -0.25), (metal * (2 - waves), -20.5, 0.004, 0.25), (bell_like, -20, 0.001, 0.4),
              (ting(hz(tone + 24), 0.7, 0.6, rng, 1.4), -20, late, -0.5),
              (motes(s, rng, line(s, (0, 26), (0.4, 14), (s, 0)), (93, 98, 110), 1.0, 0.4), -23, 0.01), (voice, -27, 0),
              (recorded("glockenspiel", tone + 24, take % 2, 0.9), -25, 0), wide=True)
    return finish(narrow_lows(shelf(x, 1400, 5)), POP, end=0.3, ease=4, ceiling=0.6)


def pop_lotus(take):
    """Petals open like a harp, from the middle to both sides, on a breath of flute."""
    rng, s = dice(1240 + take), 0.9
    tones = ((69, 74, 81, 86, 93), (62, 69, 74, 81, 86), (74, 81, 86, 93, 98), (69, 74, 76, 81, 93))[take]
    layers = []
    for i, p in enumerate(tones):
        at, place = 0.032 * i, (-1 if (i + take) % 2 else 1) * i / 4
        layers += [(hall.turned(recorded("harp", p, 0, s - at), place), -22 - 0.5 * i, at), (santur(hz(p), min(s - at, 0.6), 0.45, rng, 0.9), -26.5 - 0.5 * i, at, place),
                   (ting(hz(p + 12 if p < 86 else p), 0.5, 0.4, rng, 0.7), -26 - 0.5 * i, at + 0.004, -place)]
    air = [noise(s, rng, -2) for _ in range(2)]
    breath = np.stack([sum(g * band(a, f * 0.88, f * 1.14) for f, g in ((880, 1), (1175, 0.7), (1760, 0.8), (2349, 0.45), (5600, 0.9), (7000, 0.7))) for a in air], axis=1)
    breath = shaped(breath * flutter(s, rng, 11, 0.25)[:, None], (0, -12), (0.05, 0), (0.16, -3), (0.4, -18), (s, -46))
    k = rng.integers(10, 14)
    petals = snaps(s, np.sort(np.append(0, rng.beta(1.1, 2.4, k - 1) * 0.45)), rng.uniform(1200, 2400, k), rng.uniform(0.3, 1, k), rng, 3, rng.uniform(-1, 1, k))
    flute = shaped(low(strokes(PAN_FLUTE, ((81, 92), (74, 92), (86, 88), (81, 86)), hold=0.3, seconds=0.8)[take], 5000), (0, 0), (0.3, -4), (0.8, -34))
    layers += [(breath, -22.5, 0), (petals, -27, 0), (flute, -24, 0.008, -0.15), (thump(0.2, 180, 110, 0.02, 0.12), -31, 0),
               (shaped(shine(s, rng, (93, 98, 110, 117), 9), (0, -20), (0.12, 0), (s, -34)), -23.5, 0)]
    return finish(narrow_lows(shelf(stack(s, *layers, wide=True), 1500, 3.5)), POP, end=0.3, ease=4, ceiling=0.6)


def pop_moon(take):
    """Cold glass and moonlight: a high clear tone that stands still and shivers, frost that runs away from it, and a thin cold breath."""
    rng, s = dice(1250 + take), 1.0
    a, b = ((86, 93), (81, 93), (86, 98), (81, 86))[take]
    t = clock(s)
    still = np.zeros((count(s), 2))
    for i, (p, g) in enumerate(((a, 1), (b, 0.75), (a - 12, 0.5))):
        for side, off in ((-0.8, -1.1), (0.8, 1.1)):  # the two sides are two hertz apart, and it circles
            still += pan(np.sin(2 * np.pi * (hz(p) + off) * t) + 0.16 * np.sin(2 * np.pi * (hz(p) * 2.31 + off * 2) * t) * 10 ** (-3 * t / 0.5), side) * g
    still = shaped(still, (0, -10), (0.004, 0), (0.09, -1), (0.45, -13), (s, -46))
    freezing = np.sort(rng.beta(1, 2.2, 26)) * 0.42
    away = rng.normal(0, 0.3, 26) + np.linspace(-1, 1, 26) * (-1 if take % 2 else 1)
    frost = snaps(s, freezing, hz(rng.choice((110, 112, 115, 117), 26)) * rng.uniform(0.98, 1.02, 26), rng.uniform(0.3, 1, 26), rng, 26, np.clip(away, -1, 1))
    x = stack(s, (still, -20.5, 0), (ting(hz(a + 12) if a < 86 else hz(a), s, 0.9, rng, 1.6), -22, 0, 0.2), (glass(hz(b), s, 1.0, rng, 2.0, 0.0006), -25, 0.045, -0.4),
              (low(strokes(CELESTA, ((a, 96),))[0], 7000), -25, 0, 0), (frost, -28.5, 0.01), (knock(1250, 0.05, rng, 0.02, 0.0005), -31, 0),
              (shaped(gust(s, rng, 0.22, (0, 1500), (0.12, 2300), (s, 1250)), (0, -20), (0.09, 0), (0.35, -14), (s, -46)), -28, 0),
              (shaped(shine(s, rng, (93, 98, 110, 117), 6), (0, -20), (0.1, 0), (s, -32)), -23.5, 0), wide=True)
    return finish(narrow_lows(x), POP, 0.0008, 0.35, ease=4, ceiling=0.6)


def crown(seconds, rng, tones, each=0.018, thick=60, air=0.12, sides=1.0):
    """What all greater magic wears on top: strings and gold struck from low to high, `each` seconds apart, a rush of bright air that opens, and a rain of sparks. Stereo."""
    layers, k = [], len(tones)
    for i, p in enumerate(tones):
        at, place = each * i, sides * (-0.8 + 1.6 * i / max(k - 1, 1)) * (-1 if i % 2 else 1)
        layers += [(santur(hz(p), min(seconds - at, 1.4), 1.0 * (440 / hz(p)) ** 0.25, rng, 1.1), -24, at, place),
                   (ting(hz(p + (24 if p < 72 else 12)), min(seconds - at, 1.0), 0.6, rng, 1.2), -23, at, -place)]
    sparks = HIGH * 2 + [110, 112, 115]
    layers += [(motes(seconds, rng, line(seconds, (0, thick), (seconds * 0.35, thick * 0.7), (seconds * 0.8, 6), (seconds, 0)), sparks, sides, 0.4), -20, 0),
               (shaped(gust(seconds, rng, 0.45, (0, 900), (air, 2200), (air * 3, 1500)), (0, -14), (air, 0), (air * 3, -14), (seconds, -50)), -26, 0),
               (shaped(gust(seconds, rng, 0.35, (0, 5200), (air * 1.5, 8000), (seconds, 6500)), (0, -8), (air, 0), (air * 4, -18), (seconds, -50)), -28, 0),
               (shaped(shine(seconds, rng, HIGH + [110, 112], 10), (0, -12), (air * 1.5, 0), (seconds, -30)), -25, 0),
               (gleam(seconds, rng, line(seconds, (0, 420), (seconds * 0.4, 160), (seconds, 0)), sides), -31, 0)]
    return shelf(stack(seconds, *layers, wide=True), 1500, 3)


# ---- a match of four and more ----

def flourish(take):
    """More than three at once: the run of the match does not stop at its tone but races on, up two octaves and out to both sides, over a breath that swells,
    and arrives at 0.44 s, when the rune of power locks into gold."""
    rng, s, lands = dice(1290 + take), 1.25, 0.44
    tones, side = [q for q in LADDER if 67 <= q <= 93], -1 if take % 2 else 1
    tones = (tones, tones[1:], [62] + tones[1::2] + [96])[take]
    layers, k = [], len(tones)
    for i, p in enumerate(tones):
        u = i / (k - 1)
        at, place, loud = 0.09 + (lands - 0.09) * u ** 0.85, side * (-0.9 + 1.8 * u), -7 + 7 * u
        layers += [(hall.turned(recorded("harp", p, i % 2, 0.9), place), -25 + loud, at), (santur(hz(p), 0.6, 0.45, rng, 1.0), -23.5 + loud, at, place),
                   (ting(hz(p + 12 if p < 87 else p), 0.6, 0.45, rng, 1.2), -22.5 + loud, at, -place)]
    swells = shaped(gust(s, rng, 0.55, (0, 420), (lands, 2300), (s, 1200)), (0, -26), (0.2, -10), (lands - 0.01, 0), (lands + 0.12, -12), (s, -50))
    bright = shaped(recording("cymbal/crash2", s, 4500)[::-1][-count(lands):], (0, -30), (lands, 0))
    layers += [(swells, -23, 0), (fade(bright, 0.01, 0.02), -29, 0), (breathed(AAH, (62, 69, 74, 81), s, (0, -26), (0.2, -9), (lands, 0), (0.7, -9), (s, -44)), -24, 0),
               (crown(s - lands, rng, (69, 74, 81, 86), 0.006, 70, 0.05), -16, lands), (thump(0.5, 140, 66, 0.03, 0.35), -27, lands)]
    x = ring_in(stack(s, *layers, wide=True), room(0.9, dice(1299), bright=7000), 0.2)[:count(s)]
    return finish(narrow_lows(x), -19, 0.004, 0.35, ease=6, ceiling=0.7)


# ---- runes of power ----

def gathered(seconds, rng, pitches):
    """Light drawn together: strings and gold heard backwards, air that rises, sparks that come faster and faster. Stereo."""
    n = count(seconds)
    back = np.zeros((n, 2))
    for i, p in enumerate(pitches):
        x = (at_level(santur(hz(p), 0.8, 0.6, rng, 1.0), -24) + at_level(ting(hz(p + 12), 0.8, 0.6, rng), -24))[:n][::-1]
        back += pan(np.pad(x, (n - len(x), 0)), -0.8 + 1.6 * i / max(len(pitches) - 1, 1))
    air = shaped(gust(seconds, rng, 0.5, (0, 420), (seconds, 2300)) + 0.4 * gust(seconds, rng, 0.35, (0, 5000), (seconds, 8000)), (0, -16), (seconds * 0.85, -1), (seconds, 0))
    rising = motes(seconds, rng, line(seconds, (0, 16), (seconds, 130)), [q + 12 for q in pitches], 0.9, 0.12)
    return shaped(stack(seconds, (back, -23, 0), (air, -23, 0), (rising, -21, 0), wide=True), (0, -9), (seconds, 0))


def born(take):
    """A rune of power comes into being: light gathers for a third of a second and locks into gold."""
    rng, s, lock = dice(1300 + take), 1.3, 0.27
    chord = [(62, 69, 74, 81), (62, 69, 76, 81), (62, 67, 74, 79)][take]
    latch = knock(rng.uniform(640, 720), 0.16, rng, 0.08, 0.0003) + 0.8 * knock(rng.uniform(250, 280), 0.16, rng, 0.07, 0.0008)
    gold = bowl(hz(chord[2]), 0.95, 1.4, rng, 1.8, 0.0004) + 0.7 * bowl(hz(chord[1]), 0.95, 1.4, rng, 1.6, 0.0005) + 0.5 * bowl(hz(50), 0.95, 1.4, rng, 1.0, 0.001)
    layers = [(gathered(lock, rng, (69, 74, 76, 79, 81)), -21, 0), (latch, -23.5, lock), (drive(thump(0.45, 165, 66, 0.028, 0.32), 1.8), -23, lock),
              (recording(DEEP[take], 0.7, 35, 700), -26, lock),
              (gold, -22, lock, 0.1), (crown(s - lock, rng, chord, 0.011, 80, 0.07), -16, lock),
              (breathed(AAH, chord, s - lock, (0, -14), (0.05, 0), (0.3, -8), (s - lock, -44)), -25, lock),
              (breathed(HORN, chord[:2], s - lock, (0, -12), (0.04, 0), (0.25, -10), (s - lock, -50)), -27, lock)]
    for i, p in enumerate(chord):
        layers.append((hall.turned(recorded("harp", p, 0, s - lock), -0.6 + 0.4 * i), -25, lock + 0.011 * i))
    x = ring_in(stack(s, *layers, wide=True), room(0.8, dice(1309), bright=7500), 0.18)[:count(s)]
    return finish(narrow_lows(shelf(x, 1500, 6)), -19, 0.003, 0.4, ease=6, ceiling=0.75)


def born_star(take):
    """The strongest rune is born: strings run up from the deep, everything rushes together and stands there as gold, with a choir in it."""
    rng, s, lock = dice(1310 + take), 1.9, 0.4
    run = (50, 57, 62, 64, 67, 69, 72, 74, 76, 79, 81, 84, 86)
    chord = [(50, 57, 62, 69, 74, 81, 86), (50, 57, 62, 67, 69, 74, 81)][take]
    left = s - lock
    layers = [(gathered(lock, rng, (69, 74, 76, 79, 81)), -20, 0), (bowl(hz(50), 0.8, 1.2, rng, 1.2), -31, 0)]
    for i, p in enumerate(run):
        at, place = lock * (i / len(run)) ** 0.8, -0.8 + 1.6 * i / len(run)
        layers += [(santur(hz(p), 0.7, 0.5, rng, 1.0), -29 + 0.6 * i, at, place), (hall.turned(recorded("harp", p, 0, 0.9), place), -30 + 0.6 * i, at)]
    for i, p in enumerate(chord):
        layers.append((hall.turned(recorded("harp", p, 0, left), 0.6 - 0.2 * i), -25.5, lock + 0.009 * i))
    latch = knock(560, 0.2, rng, 0.1, 0.0003) + knock(230, 0.2, rng, 0.09, 0.0008)
    layers += [(latch, -24, lock), (blast(0.8, rng, 170, 52, 0.55), -21.5, lock), (recording(DEEP[take * 2], 0.9, 35, 800), -24, lock),
               (gong(hz(50), left, 2.2, rng, 0.06, 3200, 90), -23, lock, -0.1),
               (breathed(AAH, chord[2:], left, (0, -14), (0.06, 0), (0.35, -3), (0.8, -12), (left, -46)), -21, lock),
               (breathed(BRASS, chord[:4], left, (0, -10), (0.05, 0), (0.3, -8), (left, -50)), -24, lock),
               (breathed(HORN, chord[1:4], left, (0, -10), (0.06, 0), (0.45, -6), (left, -48)), -24.5, lock), (recording("cymbal/crash1", left, 4500), -31, lock),
               (crown(left, rng, chord[2:], 0.012, 95, 0.09), -15.5, lock)]
    x = ring_in(stack(s, *layers, wide=True), room(1.3, dice(1319), bright=7500), 0.22)[:count(s)]
    x = shelf(x, 1500, 6)
    return finish(narrow_lows(drive(x * db(-17 - loudness(x)) * 1.2, 1.0)), -17, 0.003, 0.6, ease=5)


# ---- powers ----

def blast(seconds, rng, start=150, end=46, t60=0.7):
    """Weight and pressure: a falling tone that is overdriven enough to be heard on small speakers, and a burst of low air."""
    t = clock(seconds)
    push = low(noise(seconds, rng, -4), 320) * np.exp(-t / 0.09) * np.minimum(1, t / 0.002)
    return drive(thump(seconds, start, end, 0.045, t60, 0.0015) * 1.1 + 0.35 * push, 1.9)


def rip(seconds, rng, bright, dark, rate, away=None):
    """The tearing of light, stereo: a ragged crack at once, then a rush of irregular cracks that sinks and thins out. `away` is how fast it runs to the sides."""
    out = np.zeros((count(seconds), 2))
    thick = line(seconds, (0, rate * 2), (0.03, rate), (seconds * 0.3, rate * 0.5), (seconds, 0))
    sinks = line(seconds, (0, bright), (seconds * 0.35, bright * 0.5 + dark * 0.5), (seconds, dark))
    for side in (-1, 1):
        go = (lambda t, side=side: side * min(1, (t / away)) ** 0.7 + rng.normal(0, 0.12)) if away else (lambda t: rng.uniform(-1, 1))
        out += tear(seconds, rng, thick, sinks, 2.0, 0.95, go)
    return shaped(out, (0, 3), (0.03, 0), (seconds * 0.45, -10), (seconds, -34))


def chips(seconds, rng, n, lowest=500, highest=1700):
    """Small pieces of stone and gold that are knocked about."""
    out = np.zeros(count(seconds))
    for at in np.sort(rng.beta(1.2, 2.5, n)) * seconds * 0.9:
        put(out, knock(np.exp(rng.uniform(np.log(lowest), np.log(highest))), 0.08, rng, rng.uniform(0.02, 0.06), 0.0004), at, rng.uniform(0.2, 1) * (1 - at / seconds * 0.7))
    return out


def beam(take):
    """Light tears along a row and a column: a crack, a deep blast, a ragged rush that flies apart to both sides, and a burning chord of strings, brass and voices inside it."""
    rng, s = dice(1400 + take), 1.9
    a, b = [(62, 69), (62, 67), (57, 64), (62, 69)][take]
    crack = tear(0.05, rng, 4200, line(0.05, (0, 3000), (0.05, 1100)), 2.2, 0.8) * np.exp(-clock(0.05) / 0.018)
    rushing = np.stack([moving(noise(s, rng, -2), 0.7, (0, 2400), (0.12, 1500), (0.7, 420), (s, 180)) for _ in range(2)], axis=1)
    rushing = shaped(rushing * flutter(s, rng, 30, 0.35)[:, None], (0, -8), (0.05, 0), (0.35, -9), (s, -46))
    # light itself: a tone that dives as it flies past, hundreds of sparks behind it
    t, dive = clock(s), np.interp(clock(s), (0, 0.03, 0.35, s), (2349, 2349, 587, 294))
    ray = sum(np.sin(2 * np.pi * np.cumsum(dive * k) / RATE + k) / k for k in (1, 1.5, 2, 3))
    ray = widen(shaped(ray * flutter(s, rng, 60, 0.5), (0, -4), (0.02, 0), (0.2, -9), (0.5, -30), (s, -60)), rng, 0.8)
    light = shaped(play([(0, a, 105, 0.5), (0, b, 105, 0.5), (0, a + 12, 95, 0.5)], AAH, seconds=s), (0, 0), (0.3, -3), (s, -40))
    brass = shaped(play([(0, a - 12, 116, 0.45), (0, b - 12, 116, 0.45), (0, a, 110, 0.45)], BRASS, seconds=s), (0, 0), (0.3, -5), (1.0, -40))
    rumble = shaped(low(noise(s, rng, -6), 150) * flutter(s, rng, 9, 0.5), (0, -12), (0.12, 0), (s, -30))
    x = stack(s, (crack, -17, 0), (blast(s, rng, 160 - 8 * take, 47 + take, 0.75), -17, 0), (rip(1.4, rng, 2300, 450, 1000, 0.24), -16.5, 0.001), (rushing, -21, 0), (ray, -22, 0),
              (light, -22, 0.004), (low(brass, 3200), -21.5, 0.002), (gong(hz(a - 12), s, 1.6, rng, 0.05, 2600, 60), -23, 0), (rumble, -24, 0),
              (recording("cymbal/crash1", s, 4600), -28, 0), (crown(s, rng, (a, b, a + 12, b + 12, a + 24), 0.012, 110, 0.06), -17.5, 0.004),
              (chips(1.1, rng, 14), -31, 0.25, 0.4), (chips(1.1, rng, 14), -31, 0.22, -0.4), wide=True)
    x = ring_in(shelf(x, 1700, 3), room(1.1, rng, bright=5500), 0.3)[:count(s)]
    return finish(narrow_lows(drive(x * db(-15 - loudness(x)) * 1.4, 1.1)), -14, 0.0003, 0.5, ease=5)


def star(take):
    """Every rune of one colour is called: a blow, a great chord of bronze and glass that opens like a door of light, strings racing up through it, horns, a choir,
    and a sky of sparks."""
    rng, s = dice(1420 + take), 2.8
    chord = [(38, 50, 57, 62, 64, 69, 74, 81), (38, 50, 57, 62, 67, 69, 74, 79)][take]
    t = clock(s)
    opening = 1 - np.exp(-t / 0.16)
    voices = play([(0.0, p, 108, 1.4) for p in chord[2:7]], AAH, seconds=s) + 0.6 * play([(0.0, p, 100, 1.4) for p in chord[1:6]], SPACE, seconds=s)
    voices = low(voices, 900, 1) * (1 - opening)[:, None] + voices * opening[:, None]
    voices = shaped(voices, (0, -4), (0.3, 0), (1.3, -3), (s, -42))
    horns = play([(0, p, 116, 1.1) for p in chord[1:5]], HORN, seconds=s) + 0.6 * play([(0, p, 112, 1.1) for p in chord[1:5]], BRASS, seconds=s)
    horns = shaped(low(horns, 4000), (0, 0), (0.8, -3), (s, -40))
    layers = [(blast(1.2, rng, 150, 47, 0.9), -17.5, 0), (tear(0.06, rng, 2600, 1900, 2.0, 0.8) * np.exp(-clock(0.06) / 0.02), -21, 0),
              (recording(DEEP[take * 2], 1.2, 30, 900), -20, 0),
              (gong(hz(38), s, 3.2, rng, 0.16, 2600, 110), -20, 0, -0.15), (gong(hz(50), s, 2.4, rng, 0.1, 3000, 80), -22, 0, 0.25), (voices, -20, 0), (horns, -21, 0.003),
              (rip(0.9, rng, 1900, 500, 420, 0.3), -23, 0), (recording("cymbal/crash2", s, 3800), -26, 0), (crown(s, rng, chord[2:], 0.013, 120, 0.12), -16.5, 0)]
    for i, p in enumerate(chord[2:]):
        side = -0.7 + 1.4 * i / 5
        layers.append((hall.turned(recorded("harp", p, 0, s), side), -24, 0.013 * i))
        layers.append((bowl(hz(p), s, 2.4, rng, 1.4), -27, 0.013 * i, side * 0.6))
    climb = [q for q in LADDER if 62 <= q <= 98]
    for i, p in enumerate(climb):  # strings race up while the bridges of light are thrown
        at, side = 0.05 + 0.42 * (i / len(climb)) ** 0.9, (-1 if i % 2 else 1) * (0.3 + 0.7 * i / len(climb))
        layers += [(santur(hz(p), 0.8, 0.6, rng, 1.0), -26 + 0.15 * i, at, side), (ting(hz(p + 12 if p < 87 else p), 0.7, 0.6, rng, 1.2), -26.5 + 0.15 * i, at, -side)]
    x = ring_in(shelf(stack(s, *layers, wide=True), 1600, 3), room(1.8, rng, bright=6000), 0.3)[:count(s)]
    return finish(narrow_lows(drive(x * db(-15 - loudness(x)) * 1.2, 1.0)), -14, 0.0005, 0.9, ease=5)


def arc(take):
    """One bridge of light springs across: a white spark that whips upwards, and a string of gold plucked where it lands."""
    rng, s = dice(1440 + take), 0.5
    pitch = (69, 72, 74, 76, 79, 81, 74, 79)[take]
    t = clock(0.09)
    whip = np.sin(2 * np.pi * np.cumsum(np.geomspace(420, hz(pitch + 24), len(t))) / RATE) * np.minimum(1, t / 0.004) * np.exp(-t / 0.03) * flutter(0.09, rng, 180, 0.6)
    sparks = tear(0.25, rng, line(0.25, (0, 1300), (0.06, 520), (0.25, 0)), line(0.25, (0, 1500), (0.1, 2300), (0.25, 5600)), 1.3, 0.7, cycles=4)
    swish = moving(noise(s, rng, -2), 0.4, (0, 800), (0.07, 2200), (s, 1200)) + 0.4 * moving(noise(s, rng, -2), 0.35, (0, 5000), (0.1, 7600), (s, 6000))
    swish = shaped(swish, (0, -10), (0.05, 0), (s, -40))
    x = stack(s, (santur(hz(pitch), s, 0.5, rng, 1.2), -21.5, 0.002), (sparks, -23, 0), (whip, -25, 0), (swish, -24.5, 0), (ting(hz(pitch + 12), s, 0.45, rng, 1.4), -21, 0.004),
              (recorded("harp", pitch, take % 2, s).mean(axis=1), -24, 0.003), (gleam(s, rng, line(s, (0, 260), (s, 0))), -34, 0))
    return finish(shelf(x, 1600, 3), -26, end=0.18, ease=5, ceiling=0.6)


def gem(which, take):
    """A ruby in the sill fills with light: a little pour, then glass, bronze, strings and a voice, richer for each one. The fourth hums with power."""
    rng, s = dice(1460 + which * 10 + take), 1.15 + 0.12 * which
    pitch, ring = (62, 69, 74, 79)[which], 0.09
    left = s - ring
    pour = np.zeros((count(0.4), 2))
    for i in range(8):
        drop = bubble(hz(pitch) * (1 + 0.14 * i) * rng.uniform(0.97, 1.03), 0.35, 0.1, 0.15, 0.02)
        put(pour, pan(drop, rng.uniform(-0.8, 0.8)), 0.022 * i * rng.uniform(0.85, 1.15), 0.5 + 0.06 * i)
    chord = ((62, 69, 74), (57, 69, 74, 81), (62, 69, 74, 81), (55, 62, 74, 79, 86))[which]
    layers = [(pour, -26, 0), (glass(hz(pitch), left, 1.5, rng, 1.8, 0.0008), -25, ring), (bowl(hz(pitch), left, 1.6, rng, 2.0, 0.0006), -23.5, ring),
              (bowl(hz(pitch - 12), left, 1.6, rng, 1.0, 0.002), -26 + which, ring), (crown(left, rng, chord, 0.016, 34 + 14 * which, 0.09), -20 + 0.5 * which, ring),
              (breathed(AAH if which > 1 else OOH, chord, left, (0, -14), (0.07, 0), (0.3 + 0.1 * which, -6), (left, -44)), -27 + 1.2 * which, ring),
              (drive(thump(0.35, 130, 73, 0.03, 0.24), 1.5), -28 + which, ring)]
    for i, p in enumerate(chord):
        layers.append((hall.turned(recorded("harp", p, take, left), -0.5 + 0.25 * i), -24.5, ring + 0.016 * i))
    if which == 3:
        drone = low(sum(strokes(TROMBONE, ((43, 80), (50, 80), (55, 74)), hold=0.7, seconds=s)), 1400)
        beat = 1 + 0.4 * np.sin(2 * np.pi * 7 * clock(len(drone) / RATE))
        layers += [(shaped(drone * beat, (0, -18), (0.2, 0), (0.7, -5), (s, -26)), -22, 0), (blast(0.7, rng, 130, 49, 0.5), -24, ring),
                   (gong(hz(43), left, 1.6, rng, 0.08, 2800, 60), -25, ring)]
    return finish(narrow_lows(shelf(stack(s, *layers, wide=True), 1500, 4.5)), -21, 0.001, 0.4, ease=6, ceiling=0.7)


BLOW = 0.45  # the blow of `wrath`: the game shakes the whole site at this moment


def thunder(seconds, rng, claps=((0, 0),)):
    """Thunder, stereo: claps of (time, dB), each made of hundreds of cracks from near to far, and a long uneven rumble under them."""
    out = np.zeros((count(seconds), 2))
    for at, gain in claps:
        left = seconds - at
        near = tear(min(left, 1.3), rng, line(min(left, 1.3), (0, 1500), (0.08, 700), (0.5, 160), (1.3, 0)), line(min(left, 1.3), (0, 1500), (0.25, 480), (1.3, 130)), 2.4, 1.0,
                    lambda t: rng.uniform(-1, 1), 3.0)
        put(out, shaped(near, (0, 0), (0.15, -5), (1.3, -30)), at, db(gain))
    roll = np.stack([low(noise(seconds, rng, -6), 170, 3) for _ in range(2)], axis=1) * flutter(seconds, rng, 5, 0.65)[:, None]
    roll = shaped(roll, (0, -8), (0.25, 0), (seconds * 0.5, -7), (seconds, -36))
    return stack(seconds, (out, -20, 0), (roll, -22, 0), wide=True)


def wrath(take):
    """The sun god answers. Light, breath and voices are sucked together, there is an instant of nothing, and then the sky falls."""
    rng, s, n = dice(1500 + take), 3.0, count(BLOW)
    after = s - BLOW
    # what gathers
    cymbal = play([(0, 60, 112, 3.0)], SWELL, seconds=3.2)
    top = int(np.argmax(np.convolve(np.abs(cymbal).max(axis=1), np.ones(960) / 960, "same")))
    cymbal = low(cymbal[max(top - n, 0):top], 5000)
    cymbal = np.pad(cymbal, ((n - len(cymbal), 0), (0, 0)))
    sparks = tear(BLOW, rng, line(BLOW, (0, 60), (0.3, 500), (BLOW, 2600)), line(BLOW, (0, 500), (BLOW, 2400)), 1.6, 0.8, lambda t: rng.uniform(-1, 1) * (1 - t / BLOW))
    inhale = widen(moving(noise(BLOW, rng, -3), 0.6, (0, 180), (BLOW, 2200)), rng, 0.8)
    voices = breathed(AAH, (50, 57, 62, 69, 74), BLOW, (0, 0), (BLOW, 0))
    hum = drive(np.sin(2 * np.pi * np.cumsum(line(BLOW, (0, 55), (BLOW, 110))) / RATE), 2.0)
    drawn = gathered(BLOW, rng, (62, 69, 74, 79, 81, 86))
    rises = shaped(stack(BLOW, (cymbal, -23, 0), (sparks, -23, 0), (inhale, -22, 0), (voices, -21.5, 0), (hum, -28, 0), (drawn, -20, 0), wide=True), (0, -20), (0.2, -9), (BLOW, 0))
    rises[-count(0.035):] *= np.cos(np.linspace(0, np.pi / 2, count(0.035)))[:, None] ** 2
    # what falls
    crack = widen(tear(0.09, rng, 6500, line(0.09, (0, 3400), (0.09, 800)), 2.4, 0.8) * np.exp(-clock(0.09) / 0.03), rng, 0.6)
    crack[:count(0.012)] += both(band(noise(0.012, rng), 150, 5000) * np.linspace(1, 0, count(0.012)) ** 2)[:count(0.012)] * np.abs(crack).max() * 0.5
    drums = play([(0, 38, 127, 1.5), (0, 45, 120, 1.5)], TAIKO, seconds=after) + play([(0, 38, 127, 2)], TIMPANI, seconds=after) + play([(0, 60, 127, 2)], 116, bank=8, seconds=after)
    drums = early(drums, 0.02)
    chord, swell = (38, 45, 50, 57, 62), ((0, -5), (0.12, -8), (0.65, 0), (1.15, -4), (after, -40))
    low_brass = play([(0, p, 122, 1.35) for p in chord[:3]], TROMBONE, seconds=after) + play([(0, p, 118, 1.35) for p in (26, 38)], TUBA, seconds=after)
    high_brass = play([(0, p, 120, 1.35) for p in chord[2:]], HORN, seconds=after) + 0.6 * play([(0, p, 118, 1.3) for p in chord[2:]], BRASS, seconds=after)
    choir = play([(0, p, 120, 1.4) for p in (50, 57, 62, 69, 74)], AAH, seconds=after)
    falls = stack(after, (crack, -11.5, 0), (blast(after, rng, 190, 41, 1.5), -11.5, 0), (drums, -14, 0), (rip(1.3, rng, 1900, 300, 1100, 0.3), -17, 0),
                  (thunder(after, rng, ((0, 0), (0.17, -4), (0.42, -3), (0.8, -7), (1.25, -10))), -16, 0.01), (gong(hz(38), after, 3.5, rng, 0.3, 2400, 110), -21, 0),
                  (shaped(low(low_brass, 3200), *swell), -18.5, 0.02), (shaped(low(high_brass, 4500), *swell), -18.5, 0.02), (shaped(choir, *swell), -17.5, 0.02),
                  (recording("cymbal/crash1", after, 2500), -21, 0), (recording(DEEP[0], after, 28, 900), -15, 0),
                  (crown(after, rng, (50, 57, 62, 69, 74, 81, 86), 0.011, 130, 0.08), -16, 0.004),
                  (chips(1.8, rng, 26, 300, 1300), -30, 0.35, -0.5), (chips(1.8, rng, 26, 300, 1300), -30, 0.3, 0.5), wide=True)
    falls = ring_in(falls, room(2.4, rng, bright=5200), 0.28)[:count(after)]
    x = np.zeros((count(s), 2))
    put(x, rises, 0, db(-21 - loudness(rises)))
    put(x, falls, BLOW, db(-12 - loudness(falls)))
    return finish(narrow_lows(drive(shelf(x, 1600, 2.5), 1.25)), -12, 0.004, 0.9, ease=5)


def bolt(take):
    """One ray strikes one tile: a whip of light, a short deep hit, a string of gold that rings with it, sizzling and a few chips."""
    rng, s = dice(1520 + take), 0.6
    pitch = (50, 57, 62, 52, 55, 60, 64, 57, 62)[take]
    whip = tear(0.05, rng, 3600, line(0.05, (0, 2600), (0.05, 900)), 2.0, 0.8) * np.exp(-clock(0.05) / 0.014)
    sizzle = shaped(tear(s, rng, line(s, (0, 900), (0.1, 380), (s, 0)), line(s, (0, 1900), (s, 1100)), 1.6, 0.8), (0, 0), (0.12, -6), (s, -30))
    hit = blast(0.45, rng, 170 + 10 * (take % 3), 58 + 2 * (take % 4), 0.3)
    stone = knock(rng.uniform(210, 330), 0.2, rng, 0.1, 0.0008)
    x = stack(s, (hit, -18.5, 0), (whip, -18, 0), (stone, -22, 0.001), (sizzle, -22, 0.002), (chips(0.5, rng, 9), -28, 0.06), (bowl(hz(pitch), s, 0.8, rng, 1.8, 0.0004), -24, 0),
              (santur(hz(pitch + 12), s, 0.6, rng, 1.3), -22, 0), (ting(hz(pitch + 24), s, 0.5, rng, 1.5), -22, 0.001),
              (gleam(s, rng, line(s, (0, 500), (0.15, 200), (s, 0))), -31, 0))
    return finish(drive(shelf(x, 1700, 3) * db(-20 - loudness(x)) * 1.5, 1.0), -19, 0.0003, 0.2, ease=5)


# ---- short pieces of music ----

# The one tune of the game's victories, as (eighth, length in eighths, pitch): three steps up, a turn, a run, and home.
TUNE = ((0, 2, 62), (2, 1, 67), (3, 3, 69), (6, 2, 72), (8, 1, 69), (9, 1, 72), (10, 1, 74), (11, 1, 76), (12, 6, 74))


def pace(*points):
    """A clock for music: turns a count of eighths into seconds, through (eighth, second) points."""
    beats, seconds = zip(*points)
    return lambda beat: float(np.interp(beat, beats, seconds))


def melody(when, rng, up=0, velocity=92, legato=0.94, notes=TUNE, loose=0.007):
    """The notes of a tune as a person plays them: heavier on the strong beats, never quite on the grid."""
    out = []
    for beat, length, pitch in notes:
        begins, weight = when(beat), 9 if beat % 6 == 0 else 5 if beat % 3 == 0 else -3
        out.append((max(0, begins + rng.normal(0, loose)), pitch + up, velocity + weight + rng.normal(0, 3), (when(beat + length) - begins) * legato))
    return out


def dying(begins, ends, loud):
    """A held note let go slowly: the volume pedal sinks from `loud` to nothing."""
    return [(begins + (ends - begins) * k / 30, 11, loud * (1 - k / 30) ** 0.9) for k in range(31)]


def chords(when, rng, written, velocity=84, spread=0.01, legato=0.97):
    """Held chords, written as (eighth, length, pitches)."""
    return [(max(0, when(b) + rng.uniform(0, spread)), p, velocity + rng.normal(0, 3), (when(b + n) - when(b)) * legato) for b, n, pitches in written for p in pitches]


def players(notes, program, seconds, side=0.0, width=1.0, dark=20000, controls=(), font=GENERAL, bank=0):
    """Somebody's part, placed on the stage."""
    x = play(notes, program, bank, font, seconds, controls=controls)
    mid, apart = x.mean(axis=1), (x[:, 0] - x[:, 1]) / 2 * width
    x = pan(mid, side) + np.stack([apart, -apart], axis=1)
    return x if dark > 19000 else low(x, dark, 1)


def drummer(when, rng, hits, seconds, deep=110, side=0.1):
    """A frame drum and a big drum behind it. Hits are (eighth, kind, strength): D is the deep middle, t the rim, k the other hand, B the big drum."""
    out = np.zeros((count(seconds), 2))
    for beat, kind, force in hits:
        at = max(0, when(beat) + rng.normal(0, 0.005)) if beat else 0.0
        if kind == "D":
            put(out, pan(skin(deep * rng.uniform(0.98, 1.02), 0.7, 0.45, rng, 0.35, 0.003), side), at, force)
        elif kind == "B":
            put(out, pan(skin(55, 1.2, 0.8, rng, 0.2, 0.005) + 0.5 * skin(deep, 1.2, 0.4, rng, 0.3), -side), at, force)
        else:
            rim = skin(deep * (3.1 if kind == "t" else 3.6), 0.2, 0.12, rng, 0.9, 0.001)
            put(out, pan(rim, side + (0.12 if kind == "t" else -0.12)), at, force * 0.42)
    return out


def jingles(when, rng, hits, seconds):
    """The small brass plates of a tambourine, far back."""
    notes = [(max(0, when(b) + rng.normal(0, 0.006)), 54, v, 0.1) for b, v in hits]
    return low(play(notes, 0, seconds=seconds, drums=True), 6500)


def run_up(at, rng, pitches, seconds, over=0.5, first=58, last=82):
    """A harp run, quick at first and lingering at the top."""
    k = len(pitches)
    return [(at + over * (i / k) ** 1.25 + rng.normal(0, 0.003), p, first + (last - first) * i / k + rng.normal(0, 3), 1.6) for i, p in enumerate(pitches)]


def stage(seconds, hall, *parts, wet=0.3):
    """All parts together in one hall. A part is (sound, loudness, how far back from 0 to 1)."""
    near, far = np.zeros((count(seconds), 2)), np.zeros((count(seconds), 2))
    for x, lufs, back in parts:
        x = both(at_level(x, lufs))[:count(seconds)]
        near[:len(x)] += x * (1 - 0.45 * back)
        far[:len(x)] += x * (0.4 + 0.8 * back)
    echo = np.stack([signal.fftconvolve(high(far[:, c], 150), hall[:, c])[:len(far)] for c in range(2)], axis=1)
    return near + echo * wet


@lru_cache(maxsize=None)
def big_hall():
    """The hall that all short pieces are played in: stone, warm, a little over two seconds."""
    return room(2.3, dice(77), wide=0.75, bright=4600, dark=0.5, early=10)


def grip(x, ratio=1.5, most=5):
    """Holds a piece together: slow loud waves come down, quiet passages come up by `most` dB at the most, and the tail keeps dying."""
    power = signal.sosfiltfilt(signal.butter(1, 2.2 / (RATE / 2), output="sos"), (high(x, 90) ** 2).mean(axis=1))
    under = 10 * np.log10(np.maximum(power, 1e-12) / power.max())
    lift = np.minimum(-under * (1 - 1 / ratio), most) * np.clip((under + 40) / 20, 0, 1)
    return x * db(lift - most)[:, None]


def master(x, lufs, begin=0.0005, end=0.8, push=1.0):
    """Weight to the middle, a gentle grip on the loud moments, and the level of the catalogue."""
    x = grip(narrow_lows(shelf(x, 1800, 2.5)))
    return finish(drive(x * db(lufs - loudness(x)) * push, push), lufs, begin, end, ease=2)


def level_start(take):
    """A small call in the morning: the first three notes of the tune on a reed flute, and a harp that answers."""
    rng, s = dice(1600), 2.8
    when = pace((0, 0.12), (3, 0.76), (12, 2.68))
    call = ((0, 2, 62), (2, 1, 67), (3, 5, 69))
    breath = [(0, 11, 70), (when(3), 11, 84), (when(4), 11, 112), (when(6), 11, 96), (when(8), 11, 40)]
    flute = players(melody(when, rng, 12, 84, 1.0, call), SHAKUHACHI, s, 0.2, dark=3500, controls=breath)
    reed = players(melody(when, rng, 0, 70, 0.98, call), REED, s, 0.05, dark=2200, controls=breath)
    air = pan(shaped(band(noise(s, rng, -2), 700, 2600), (0, -50), (0.1, -50), (0.2, 0), (0.3, -9), (when(3), -4), (when(5), -8), (when(8), -40), (s, -60)), 0.2)
    harp = [(0.0, 50, 66, 2), (0.012, 57, 62, 2), (0.026, 62, 60, 2)]
    harp += [(when(b), p, v, 1.5) for b, p, v in ((4, 57, 56), (5, 62, 62), (6, 64, 66), (7, 69, 70), (8, 74, 74), (9.2, 81, 58))]
    drum = drummer(when, rng, [(0, "D", 0.7), (3, "D", 0.5), (5, "t", 0.3), (6, "D", 0.35)], s)
    warm = shaped(players([(0.1, p, 60, 1.7) for p in (50, 57, 62)], STRINGS, s, dark=1500), (0, -20), (0.8, 0), (s, -20))
    x = stage(s, big_hall(), (flute, -21, 0.35), (reed, -26, 0.4), (air, -40, 0.3), (players(harp, HARP, s, -0.3, dark=5000), -22, 0.25), (drum, -30, 0.4), (warm, -31, 0.6), wet=0.34)
    return master(x, -23, end=0.6)


HOME = (50, 57, 62, 66, 69)  # D with the bright third, kept for arrivals


def level_clear(take):
    """The tune, short and proud: harp and flute (or a reed) in front, horns below, a frame drum, and a small choir that opens on the last chord."""
    rng, s, e = dice(1620 + take), 4.5, 0.2
    when = pace((0, 0.0), (9, 9 * e), (12, 12 * e + 0.05), (24, 24 * e + 0.1))
    arrives = when(12)
    under = ((0, 6, (50, 57)), (6, 3, (53, 57, 60)), (9, 3, (48, 55, 64)), (12, 7.5, HOME))
    bass = ((0, 3, (38,)), (3, 3, (38, 45)), (6, 3, (41,)), (9, 3, (36, 43)), (12, 7.5, (38, 45, 50)))
    grows = [(0, 11, 64), (when(6), 11, 78), (when(11), 11, 112), (arrives, 11, 120)] + dying(when(13.5), when(19.5), 116)
    harp = melody(when, rng, 0, 98, 1.6) + melody(when, rng, 12, 84, 1.6)
    harp += [(arrives + 0.012 * i, p, 96, 2) for i, p in enumerate((38, 50, 57, 62, 66, 69))] + run_up(when(13), rng, (69, 74, 76, 78, 81, 86), s, 0.42, 60, 76)
    lead = players(melody(when, rng, 12, 88, 0.97), FLUTE, s, 0.25, dark=6000) if take == 0 else players(melody(when, rng, 0, 92, 0.97), OBOE, s, 0.25, dark=5000)
    high_flute = players(melody(when, rng, 12, 74, 0.97, TUNE[3:]), FLUTE, s, 0.4, dark=4000)
    horns = players(melody(when, rng, 0, 104, 0.95), HORN, s, -0.35, dark=3600, controls=[(0, 11, 96), (when(9), 11, 104), (arrives, 11, 124)] + dying(when(13.5), when(18), 118))
    low_horns = players(melody(when, rng, -12, 100, 0.95), TROMBONE, s, 0.3, dark=1800, controls=[(0, 11, 100), (arrives, 11, 118)] + dying(when(13.5), when(18), 112))
    brass = players(chords(when, rng, bass, 100), TROMBONE, s, 0.15, dark=1500, controls=grows)
    tuba = players(chords(when, rng, [(b, n, p[:1]) for b, n, p in bass], 104), TUBA, s, 0, controls=grows)
    choir = players(chords(when, rng, [(b, n, [q + 12 if q < 57 else q for q in p] + ([74] if b == 12 else [])) for b, n, p in under[1:]], 92), AAH, s, width=0.9, dark=4200,
                    controls=grows)
    strings = players(chords(when, rng, under, 78), STRINGS, s, width=0.8, dark=2600, controls=grows)
    beat = [(0, "D", 1), (2, "t", 0.6), (3, "D", 0.75), (4, "k", 0.35), (5, "t", 0.6), (6, "D", 1), (8, "t", 0.65), (9, "D", 0.8), (10, "t", 0.7), (11, "t", 0.9), (12, "B", 1.3),
            (15, "D", 0.35), (17, "t", 0.2)]
    plates = jingles(when, rng, [(0, 50), (3, 44), (5, 40), (6, 54), (9, 48), (10, 46), (11, 58), (12, 74)], s)
    bronze = pan(gong(hz(50), s - arrives, 2.6, rng, 0.12, 2400, 70), -0.2)
    parts = [(players(harp, HARP, s, -0.2, dark=5000), -17, 0.15), (lead, -19.5, 0.25), (horns, -19, 0.45), (low_horns, -24, 0.45), (brass, -23.5, 0.5), (tuba, -24, 0.4),
             (choir, -21.5, 0.6), (strings, -26, 0.6), (drummer(when, rng, beat, s), -20, 0.3), (plates, -36, 0.5), (put(np.zeros((count(s), 2)), bronze, arrives), -27, 0.5)]
    if take == 1:
        parts += [(players(melody(when, rng, 12, 86, 1.4), DULCIMER, s, -0.45, dark=3600), -25, 0.3), (high_flute, -24, 0.4)]
    return master(stage(s, big_hall(), *parts, wet=0.3), -16, end=0.8, push=1.15)


def capstone(take):
    """The golden tip is set: gold meets stone, a gong wakes, and a choir holds a fourth that melts into the bright third while sparks go up."""
    rng, s, melts = dice(1640), 3.8, 1.15
    held = [(0.03, p, 92, melts) for p in (50, 57, 62, 67, 69)]
    opens = [(melts, p, 104, 2.2) for p in (50, 57, 62, 66, 69, 74)]
    grows = [(0, 11, 60), (0.5, 11, 88), (melts, 11, 108), (melts + 0.45, 11, 124)] + dying(melts + 0.6, s - 0.4, 122)
    choir = players(held + opens, AAH, s, width=1.0, dark=4500, controls=grows)
    deep_voices = players([(0.03, p, 90, 3.2) for p in (38, 45, 50)], OOH, s, dark=1500, controls=grows)
    horns = players([(0.03, p, 96, melts) for p in (50, 57)] + [(melts, p, 104, 2.1) for p in (50, 57, 62)], HORN, s, -0.3, dark=3000, controls=grows)
    seat = stack(0.6, (knock(236, 0.4, rng, 0.16, 0.0008), -20, 0), (blast(0.6, rng, 130, 52, 0.45), -19, 0), (knock(640, 0.2, rng, 0.07, 0.0004), -25, 0.002),
                 (chips(0.5, rng, 7), -34, 0.05))
    bells = [(0.02, 62, 88, 2), (0.42, 67, 84, 2), (0.62, 69, 92, 2), (melts, 74, 104, 2), (melts + 0.012, 62, 80, 2), (melts + 0.02, 66, 84, 2)]
    ringing = np.zeros((count(s), 2))
    for i, (at, p, v, _) in enumerate(bells):
        put(ringing, pan(bowl(hz(p), min(2.4, s - at), 2.6, rng, 1.0, 0.0006), -0.3 + 0.12 * i), at, v / 100)
    harp = players(bells + run_up(melts + 0.05, rng, (69, 74, 76, 78, 81, 86), s, 0.5, 60, 72), HARP, s, 0.25, dark=4800)
    sparks = glitter(s, rng, line(s, (0, 60), (0.4, 14), (melts, 40), (melts + 0.3, 90), (s - 0.6, 6), (s, 0)), (74, 78, 81, 86, 88, 90), 0.12, 1.0)
    x = stage(s, big_hall(), (both(seat), -20, 0.2), (pan(gong(hz(38), s, 4.0, rng, 0.4, 2600, 120), -0.1), -18.5, 0.3), (pan(gong(hz(50), s, 3.0, rng, 0.2, 3000, 70), 0.2), -24, 0.3),
              (choir, -18, 0.5), (deep_voices, -25, 0.5), (horns, -22, 0.5), (ringing, -23, 0.35), (harp, -22, 0.25), (sparks, -26, 0.4),
              (gleam(s, rng, line(s, (0, 120), (0.3, 30), (melts, 60), (melts + 0.25, 380), (s - 0.8, 40), (s, 0)), 1.0), -35, 0.4), wet=0.32)
    return master(x, -17, end=1.1, push=1.1)


def last_tile(take):
    """The board is clear: a wave of blue light runs over it from left to right, and at its end everything holds its breath."""
    rng, s = dice(1660), 2.8
    t = clock(s)
    path = np.interp(t, (0, 1.2, s), (-0.8, 0.8, 0.0))
    a = (path + 1) * np.pi / 4
    follow = np.stack([np.cos(a), np.sin(a)], axis=1)
    wave = shaped(moving(noise(s, rng, -3), 0.5, (0, 260), (0.55, 1500), (1.2, 900), (s, 300)), (0, -14), (0.5, 0), (1.2, -9), (2.0, -30), (s, -50))
    under = shaped(low(noise(s, rng, -6), 260), (0, -10), (0.4, 0), (1.3, -14), (s, -46))
    run = (62, 64, 67, 69, 72, 74, 76, 79, 81, 84, 86)
    harp, crystal = np.zeros((count(s), 2)), np.zeros((count(s), 2))
    for i, x in enumerate(strokes(HARP, tuple((p, 74 - i) for i, p in enumerate(run)), top=80)):
        at, side = 1.05 * (i / 10) ** 0.85, -0.75 + 0.15 * i
        put(harp, pan(low(x, 3800, 1), side), at)
        put(crystal, pan(glass(hz(run[i]), min(1.8, s - at), 1.8, rng, 0.8), side), at + 0.03)
        put(crystal, pan(ting(hz(run[i] + 12 if run[i] < 86 else run[i]), min(1.0, s - at), 0.8, rng, 1.2), -side), at, 0.8)
    voices = shaped(players([(0.0, p, 90, 2.7) for p in (50, 57, 62, 69, 76)], OOH, s, width=1.0) + 0.6 * players([(0.0, p, 90, 2.7) for p in (62, 69, 76)], SPACE, s), (0, -16),
                    (1.0, 0), (1.7, -5), (s, -34))
    ground = drive(thump(s, 80, 73.4, 0.1, 2.6, 0.02), 1.5)
    first = crown(1.4, rng, (62, 69, 74), 0.014, 50, 0.1)  # at once, over the last stone
    x = stage(s, big_hall(), (wave[:, None] * follow, -22, 0.3), (under[:, None] * follow, -27, 0.2), (harp, -21, 0.3), (crystal, -23.5, 0.4), (voices, -20.5, 0.55),
              (both(ground), -27, 0),
              (pan(bowl(hz(50), s, 2.6, rng, 1.0, 0.003), 0), -27, 0.3), (glitter(s, rng, line(s, (0, 20), (0.9, 90), (1.8, 14), (s, 0)), (74, 76, 81, 86, 88), 0.1, 1.0), -30, 0.4),
              (gleam(s, rng, line(s, (0, 60), (0.9, 420), (1.9, 60), (s, 0)), 1.0), -33, 0.4), (first, -21, 0.1),
              (put(np.zeros((count(s), 2)), crown(s - 1.05, rng, (74, 81, 86), 0.02, 80, 0.12), 1.05), -21, 0.4),
              wet=0.36)
    return master(shelf(x, 1500, 4), -16, end=0.9)


def wonder_done(take):
    """The wonder stands. Drums call, horns bring the tune, then everybody takes it up; the last chord waits on a fourth, opens, and the ground answers."""
    rng, s, e = dice(1680), 9.8, 0.215
    first, again = 0.68, 0.68 + 12 * e
    one = pace((0, first), (12, again), (18, again + 6 * e))
    two = pace((0, again), (9, again + 9 * e), (12, again + 12 * e + 0.16), (15, again + 15 * e + 0.32), (18, again + 18 * e + 0.5), (30, again + 30 * e + 0.6))
    arrives, opens, last = two(12), two(15), two(18)
    head, tail = TUNE[:-1], ((12, 14, 74),)
    grand = head + tail
    grows = [(0, 11, 98), (first, 11, 98), (one(9), 11, 106), (again, 11, 106), (two(6), 11, 110), (two(11), 11, 120), (arrives, 11, 112), (opens, 11, 127),
             (last, 11, 126)] + dying(last + 0.5, s - 0.2, 124)
    under_one = ((0, 6, (50, 57)), (6, 3, (53, 57, 60)), (9, 3, (48, 55, 64)))
    under_two = ((0, 3, (50, 57, 62)), (3, 3, (50, 57, 64)), (6, 3, (53, 58, 62)), (9, 3, (55, 60, 64)), (12, 3, (50, 57, 62, 67, 69)), (15, 12, (50, 57, 62, 66, 69)))
    bass_one, bass_two = ((0, 6, (38,)), (6, 3, (41,)), (9, 3, (36,))), ((0, 3, (38,)), (3, 3, (38,)), (6, 3, (34,)), (9, 3, (36,)), (12, 3, (38,)), (15, 12, (38,)))
    horns = players(melody(one, rng, 0, 104, 0.95, head) + melody(two, rng, 0, 112, 0.95, grand), HORN, s, -0.35, dark=3800, controls=grows)
    low_horns = players(melody(one, rng, -12, 104, 0.95, head) + melody(two, rng, -12, 110, 0.95, grand), TROMBONE, s, 0.3, dark=2000, controls=grows)
    bright_brass = players(melody(two, rng, 0, 108, 0.93, grand), BRASS, s, 0.1, dark=4000, controls=grows)
    flutes = players(melody(two, rng, 12, 96, 0.97, grand), FLUTE, s, 0.3, dark=6000) + 0.7 * players(melody(two, rng, 0, 96, 0.97, grand), OBOE, s, 0.15, dark=3800)
    harp = melody(one, rng, 0, 88, 1.6, head) + melody(two, rng, 0, 100, 1.6, grand) + melody(two, rng, 12, 92, 1.6, grand)
    harp += run_up(two(12) + 0.05, rng, (50, 57, 62, 67, 69, 74), s, 0.4) + run_up(opens, rng, (62, 66, 69, 74, 78, 81, 86), s, 0.5)
    harp += [(last + 0.01 * i, p, 100, 2) for i, p in enumerate((38, 50, 57, 62, 66, 69, 74))]
    choir_tune = players(melody(two, rng, 0, 104, 0.98, grand), AAH, s, width=0.8, dark=4500, controls=grows)
    choir = players(chords(one, rng, under_one, 76) + chords(two, rng, under_two, 98), AAH, s, width=1.0, dark=3600, controls=grows)
    low_brass = players(chords(one, rng, bass_one, 98) + chords(two, rng, [(b, n, (p[0], p[0] + 7)) for b, n, p in bass_two], 108), TROMBONE, s, 0.15, dark=1600, controls=grows)
    tuba = players(chords(one, rng, bass_one, 96) + chords(two, rng, bass_two, 112), TUBA, s, 0, controls=grows)
    strings = players(chords(one, rng, under_one, 70) + chords(two, rng, under_two, 92), STRINGS, s, width=0.9, dark=3000, controls=grows)
    shimmer = players([(again, 74, 80, two(6) - again), (two(6), 77, 80, two(9) - two(6)), (two(9), 76, 86, two(12) - two(9)), (arrives, 74, 90, s - 0.3 - arrives),
                       (arrives, 81, 84, s - 0.3 - arrives)], TREMOLO, s, width=1.0, dark=3200, controls=grows)
    even = pace((-3, first - 3 * e), (0, first))
    drums = drummer(even, rng, [(-3, "B", 0.9), (-2, "t", 0.6), (-1.5, "k", 0.5), (-1, "D", 0.8), (-0.5, "t", 0.7)], s)
    figure = [(0, "B", 1), (1, "k", 0.3), (2, "t", 0.6), (3, "D", 0.8), (4, "t", 0.55), (5, "k", 0.5), (6, "B", 0.9), (7, "k", 0.3), (8, "t", 0.65), (9, "D", 0.9), (10, "t", 0.7),
              (10.5, "k", 0.6), (11, "t", 0.9), (11.5, "k", 0.7)]
    drums += drummer(one, rng, figure, s)
    second = figure + [(3, "B", 0.5), (9, "B", 0.7), (12, "B", 1.2), (13, "t", 0.4), (14, "t", 0.5), (14.5, "k", 0.5), (15, "B", 1.2),
                       (16, "t", 0.5), (16.5, "k", 0.5), (17, "t", 0.7), (17.5, "k", 0.8), (18, "B", 1.7)]
    drums += 1.25 * drummer(two, rng, second, s)
    kettle = [(two(b), p, v, 0.4) for b, p, v in ((0, 38, 92), (6, 41, 88), (9, 36, 92), (12, 38, 108), (15, 38, 104), (18, 38, 122))]
    kettle += [(two(16.5) + i * 0.052, 38, 58 + 5 * i, 0.2) for i in range(int((last - two(16.5)) / 0.052))]
    plates = jingles(one, rng, [(b, 40 + 10 * (b % 3 == 0)) for b in range(12)], s) + jingles(two, rng, [(b, 52 + 12 * (b % 3 == 0)) for b in range(18)] + [(18, 84)], s)
    bronze = put(put(np.zeros(count(s)), gong(hz(38), 3.2, 4, rng, 0.3, 2600, 110), arrives, 0.7), gong(hz(38), s - last, 4.5, rng, 0.35, 2800, 130), last)
    ground = put(put(np.zeros(count(s)), blast(1.0, rng, 120, 50, 0.7), arrives, 0.6), blast(1.4, rng, 130, 45, 1.0), last)
    sparks = np.zeros((count(s), 2))
    put(sparks, glitter(s - opens, rng, line(s - opens, (0, 100), (1.2, 40), (s - opens, 0)), (74, 78, 81, 86, 88, 90), 0.13, 1.0), opens)
    put(sparks, gleam(s - arrives, rng, line(s - arrives, (0, 160), (1.0, 90), (last - arrives, 420), (s - arrives - 0.5, 40), (s - arrives, 0)), 1.0) * 0.12, arrives)
    parts = [(horns, -18, 0.4), (low_horns, -21, 0.4), (bright_brass, -21.5, 0.45), (flutes, -22, 0.35), (players(harp, HARP, s, -0.25, dark=5000), -20.5, 0.2),
             (choir_tune, -20.5, 0.5), (choir, -20, 0.6), (low_brass, -21.5, 0.45), (tuba, -22, 0.4), (strings, -24, 0.6), (shimmer, -27, 0.6), (drums, -18.5, 0.3),
             (players(kettle, TIMPANI, s, -0.15), -23, 0.4),
             (plates, -35, 0.5), (pan(bronze, -0.1), -22.5, 0.4), (both(ground), -21, 0.1), (sparks, -28, 0.4)]
    return master(stage(s, big_hall(), *parts, wet=0.32), -14, end=1.0, push=1.35)


def ram(notes, bends, breath, seconds, rng, rough=0.16):
    """A ram's horn: sampled brass and reed pressed through a narrow, rough tube. It slides into its notes."""
    controls = [(t, "bend", b) for t, b in bends] + [(t, 11, v) for t, v in breath]
    tube = sum(share * play(notes, program, seconds=seconds, controls=controls).mean(axis=1) for program, share in ((TROMBONE, 0.8), (SHAWM, 0.3), (HORN, 0.4)))
    tube = at_level(tube, -16) * flutter(seconds, rng, 38, rough)
    return low(bell(bell(drive(tube, 2.6), 760, 5, 0.8), 1900, -3, 0.8), 3000, 2)


def glide(*points):
    """Fine steps between (time, value) points, for bends and breath."""
    t, v = zip(*points)
    return [(float(a), float(np.interp(a, t, v))) for a in np.arange(t[0], t[-1] + 0.001, 0.012)]


def warning(take):
    """A ram's horn from the scaffold: a short low note, a leap of a fifth that swells and sags; another horn far off rubs against it."""
    rng, s = dice(1700), 2.8
    bends = glide((0, -1.2), (0.07, 0), (0.25, 0), (0.26, -2), (0.40, 0), (1.35, 0.1), (1.62, -1.7), (1.8, -2))
    breath = glide((0, 90), (0.08, 112), (0.24, 96), (0.3, 92), (0.5, 104), (1.1, 127), (1.35, 118), (1.6, 60), (1.8, 0), (2.0, 0))
    near = ram([(0.0, 50, 104, 0.24), (0.26, 57, 112, 1.42)], bends, breath, s, rng)
    far = ram([(0.92, 55, 100, 0.95)], glide((0.9, -1.8), (1.05, 0), (1.6, 0), (1.9, -1.8)), glide((0.9, 60), (1.3, 120), (1.6, 100), (1.9, 0), (2.1, 0)), s, rng, 0.12)
    drums = np.zeros(count(s))
    for at, force in ((0, 0.8), (0.26, 1.0), (0.92, 0.55), (1.14, 0.7)):
        put(drums, skin(73.4, 0.9, 0.6, rng, 0.25, 0.005), at, force)
    wind = widen(shaped(band(noise(s, rng, -4), 200, 900) * flutter(s, rng, 3, 0.4), (0, -12), (0.8, 0), (s, -30)), rng, 0.6)
    x = stage(s, room(1.9, dice(78), wide=0.75, bright=2800, dark=0.4, first=0.03), (pan(near, -0.25), -19, 0.35), (pan(low(far, 1400), 0.55), -26, 1.0),
              (pan(drums, 0.1), -24, 0.3), (wind, -40, 0.5), wet=0.42)
    return master(x, -20, end=0.8)


def walkout(take):
    """The workers strike. The tune comes down the stairs it went up, the drums lose heart and stop, somebody drops his tools, and the ground closes the matter."""
    rng, s = dice(1720), 4.3
    when = pace((0, 0.0), (3, 0.62), (6, 1.32), (9, 2.2), (10, 2.62))
    down, hit = ((0, 1, 64), (1, 1, 62), (2, 1, 60), (3, 3, 57), (6, 2, 53), (8, 1, 52), (9, 1, 50)), 2.98
    sag = glide((0, 0), (when(5), 0), (when(5.9), -1.3), (when(6), 0), (when(9) + 0.08, 0), (when(10), -2.0), (when(10) + 0.2, -2.0))
    calm = [(t, 11, v) for t, v in glide((0, 122), (when(3), 118), (when(5.8), 78), (when(6), 104), (when(8), 92), (when(9), 96), (when(10), 40), (when(10) + 0.2, 0),
                                         (when(10) + 0.4, 0))]
    bends = [(t, "bend", b) for t, b in sag]
    horns = players(melody(when, rng, 0, 108, 0.97, down), HORN, s, -0.3, dark=2600, controls=bends + calm)
    trombones = players(melody(when, rng, 0, 104, 0.97, down), TROMBONE, s, 0.3, dark=2200, controls=bends + calm)
    lower = players(melody(when, rng, -12, 104, 0.97, down), TROMBONE, s, 0.15, dark=1500, controls=bends + calm)
    floor = players(chords(when, rng, ((0, 3, (45, 52)), (3, 3, (43, 50)), (6, 2, (41, 48)), (8, 1, (40, 47)), (9, 1, (38, 45))), 88), STRINGS, s, width=0.8, dark=1500, controls=calm)
    beat = [(0, "B", 1), (1, "t", 0.5), (2, "D", 0.7), (3, "B", 0.9), (4, "t", 0.45), (5, "D", 0.55), (6, "D", 0.7), (7.3, "t", 0.35), (8.5, "D", 0.4)]
    tools = np.zeros(count(s))
    for at, f, g in ((2.36, 520, 1), (2.47, 610, 0.6), (2.545, 560, 0.4), (2.59, 640, 0.25), (2.62, 600, 0.15)):
        put(tools, knock(f, 0.2, rng, 0.07, 0.0006) + 0.5 * knock(f * 0.41, 0.2, rng, 0.08, 0.001), at, g)
    end = np.zeros((count(s), 2))
    left = s - hit
    boom = stack(left, (blast(left, rng, 120, 44, 1.0), -18, 0), (skin(55, left, 1.0, rng, 0.25, 0.005), -18, 0), (gong(hz(38), left, 2.6, rng, 0.25, 900, 60), -24, 0),
                 (skin(110, left, 0.4, rng, 0.4), -26, 0.004))
    put(end, both(boom), hit)
    put(end, players([(0, p, 112, 0.32) for p in (26, 38, 45)], TROMBONE, left, dark=900) + players([(0, 38, 112, 0.35)], TUBA, left), hit, 0.35)
    x = stage(s, big_hall(), (horns, -18.5, 0.4), (trombones, -20.5, 0.4), (lower, -22, 0.4), (floor, -25, 0.6), (drummer(when, rng, beat, s), -21, 0.3),
              (pan(tools, 0.35), -31, 0.4), (end, -15.5, 0.35), wet=0.33)
    return master(x, -16, end=0.9, push=1.15)


# ---- light, looks and buttons ----

def hint(take):
    """A soft glint: two touches of gold and glass, a fourth apart, with a little light around them."""
    rng, s = dice(1740 + take), 1.0
    a, b = [(74, 79), (76, 81)][take]
    x = stack(s, (glass(hz(a), s, 1.1, rng, 1.6, 0.003), -25, 0), (low(santur(hz(a), s, 0.7, rng, 0.8), 6000, 1), -27, 0), (ting(hz(a + 12), s, 0.7, rng, 1.2), -24, 0),
              (glass(hz(b), s, 1.0, rng, 1.4, 0.003), -25, 0.11), (low(santur(hz(b), s, 0.7, rng, 0.8), 6000, 1), -26.5, 0.11), (ting(hz(b + 12), s, 0.7, rng, 1.2), -23, 0.11),
              (gleam(s, rng, line(s, (0, 40), (0.15, 160), (0.6, 30), (s, 0))), -38, 0),
              (shaped(moving(noise(s, rng, -2), 0.4, (0, 900), (0.2, 2000), (s, 1200)), (0, -20), (0.14, 0), (s, -30)), -33, 0))
    return finish(x, -30, 0.004, 0.35, ease=4)


def ui_press(take):
    """A button of carved stone and gold gives way under a finger: skin, stone, and a short breath of metal."""
    rng, s = dice(1800 + take), 0.13
    f = rng.uniform(300, 360)
    gold = bowl(hz([74, 76, 74, 72][take]), s, 0.16, rng, 1.0, 0.001)
    return finish(low(stack(s, (knock(f, s, rng, 0.09, 0.0006), -20, 0), (thump(s, 175, 105, 0.012, 0.08), -26, 0), (gold, -28, 0.006),
                            (knock(f * 2.4, s, rng, 0.04, 0.0005), -27, 0.011)), 5500), -31, end=0.04, ease=4)


def ui_back(take):
    """The same button comes back up: lighter, higher, sooner over."""
    rng, s = dice(1810 + take), 0.11
    f = rng.uniform(430, 500)
    gold = bowl(hz([69, 72, 67][take]), s, 0.12, rng, 1.0, 0.001)
    return finish(low(stack(s, (knock(f, s, rng, 0.065, 0.0006), -21, 0), (thump(s, 130, 190, 0.02, 0.06), -29, 0), (knock(f * 1.5, s, rng, 0.05, 0.0006), -25, 0.017),
                            (gold, -29, 0.017)), 5000), -32, end=0.04, ease=4)


def ui_hover(take):
    """A fingertip on warm stone."""
    rng, s = dice(1820 + take), 0.06
    brush = band(noise(s, rng), 350, 1600) * np.exp(-clock(s) / 0.009) * np.minimum(1, clock(s) / 0.0015)
    return finish(low(stack(s, (high(brush, 300), -23, 0), (knock(rng.uniform(560, 700), s, rng, 0.04, 0.0008), -21, 0)), 3000), -44, 0.001, 0.02, ease=4)


def scrape(seconds, rng, begin, end):
    """Polished stone drawn over stone: a dry hiss full of tiny catches."""
    catches = tear(seconds, rng, line(seconds, (0, 1500), (seconds, 900)), line(seconds, (0, begin), (seconds, end)), 1.5, 0.6, cycles=1.8)
    hiss = band(moving(noise(seconds, rng, -2), 0.6, (0, begin * 1.2), (seconds, end * 1.2)), 200, 3500)
    return (at_level(catches, -20) + at_level(hiss, -24)) * flutter(seconds, rng, 22, 0.35)


def ui_open(take):
    """A stone panel slides in and comes to rest."""
    rng, s, rests = dice(1830 + take), 0.44, 0.25 + 0.02 * take
    way = shaped(scrape(rests, rng, 520, 900), (0, -7), (0.06, -2), (rests * 0.75, 0), (rests, -14))
    stop = stack(0.18, (knock(rng.uniform(215, 245), 0.18, rng, 0.08, 0.0012), -20, 0), (thump(0.18, 150, 92, 0.015, 0.11), -23, 0),
                 (bowl(hz(69 + 5 * take), 0.18, 0.3, rng, 1.0), -31, 0.004))
    return finish(low(stack(s, (knock(420, 0.08, rng, 0.03, 0.0012), -28, 0), (way, -23, 0), (stop, -21, rests - 0.012)), 4200), -31, end=0.12, ease=4)


def ui_close(take):
    """The panel slides away and shuts, a little lower."""
    rng, s, rests = dice(1840 + take), 0.38, 0.19 + 0.02 * take
    way = shaped(scrape(rests, rng, 880, 460), (0, -4), (0.04, 0), (rests * 0.7, -2), (rests, -12))
    stop = stack(0.17, (knock(rng.uniform(165, 190), 0.17, rng, 0.09, 0.0016), -20, 0), (thump(0.17, 130, 78, 0.015, 0.12), -22, 0), (knock(480, 0.1, rng, 0.03, 0.001), -30, 0.018))
    return finish(low(stack(s, (knock(360, 0.08, rng, 0.03, 0.0012), -27, 0), (way, -23, 0), (stop, -21, rests - 0.012)), 3800), -31, end=0.12, ease=4)


def switch(take, up):
    """A golden switch on stone: two small touches, the second higher when it goes on and lower when it goes off."""
    rng, s = dice((1850 if up else 1860) + take), 0.2
    a, b = (69, 74) if up else (74, 69)
    f = 380 if up else 470
    gap = 0.042 + rng.uniform(0, 0.008)
    first = stack(0.1, (knock(f * rng.uniform(0.97, 1.03), 0.1, rng, 0.05, 0.0006), -21, 0), (bowl(hz(a), 0.1, 0.14, rng, 1.2), -26, 0.001))
    second = stack(0.15, (knock(f * (1.3 if up else 0.72), 0.15, rng, 0.07, 0.0006), -20, 0), (bowl(hz(b), 0.15, 0.26, rng, 1.3, 0.0008), -24, 0.001),
                   (thump(0.15, 160, 100, 0.012, 0.07), -29, 0))
    return finish(low(stack(s, (first, -24, 0), (second, -20, gap)), 5500), -31, end=0.06, ease=4)


def ui_tick(take):
    """A clay bead moves on by one on its string."""
    rng, s = dice(1870 + take), 0.05
    f = rng.uniform(820, 980)
    return finish(low(stack(s, (knock(f, s, rng, 0.035, 0.0005), -20, 0), (knock(f * 0.55, s, rng, 0.03, 0.001), -25, 0.001)), 4500), -36, end=0.02, ease=4)


# ---- what is made, and by whom ----

def everything():
    """Name, takes and the function that makes one take."""
    table = {f"match_{i}": (TAKES[i], lambda take, i=i: match(i, take)) for i in range(11)}
    table |= {"pop_sun": (4, pop_sun), "pop_eye": (4, pop_eye), "pop_scarab": (4, pop_scarab), "pop_ankh": (4, pop_ankh), "pop_lotus": (4, pop_lotus), "pop_moon": (4, pop_moon)}
    table |= {"flourish": (3, flourish), "born": (3, born), "born_star": (2, born_star), "beam": (4, beam), "star": (2, star), "arc": (8, arc)}
    table |= {f"gem_{i + 1}": (2, lambda take, i=i: gem(i, take)) for i in range(4)}
    table |= {"wrath": (1, wrath), "bolt": (9, bolt), "last_tile": (1, last_tile), "hint": (2, hint)}
    table |= {"level_start": (1, level_start), "level_clear": (2, level_clear), "capstone": (1, capstone), "wonder_done": (1, wonder_done), "warning": (1, warning),
              "walkout": (1, walkout)}
    table |= {"ui_press": (4, ui_press), "ui_back": (3, ui_back), "ui_hover": (4, ui_hover), "ui_open": (2, ui_open), "ui_close": (2, ui_close)}
    table |= {"ui_on": (2, lambda take: switch(take, True)), "ui_off": (2, lambda take: switch(take, False)), "ui_tick": (4, ui_tick)}
    return table


def make(name):
    """Makes all takes of one sound and stores them."""
    takes, maker = everything()[name]
    sounds = [maker(k) for k in range(takes)]
    kit.save(name, sounds)
    return name, [kit.measure(x) for x in sounds]


if __name__ == "__main__":
    names = sys.argv[1:] or list(everything())
    with Pool(2) as pool:
        for name, numbers in pool.imap(make, names, chunksize=1):
            m = numbers[0]
            print(f"{name:14} {len(numbers)} takes  {m['seconds']:.2f} s  {m['lufs']:6.1f} LUFS  peak {max(n['peak'] for n in numbers):.2f}  centre {m['centre_hz']} Hz")
