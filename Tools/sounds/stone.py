"""Stone and yard work: everything that breaks, falls, slides, is chiselled, carried or stepped on.

    python3 stone.py            makes all of them
    python3 stone.py break land makes only these

The idea: real stone never makes one noise. It makes hundreds of tiny blows at irregular times, and every piece answers with
its own short, dull, inharmonic ring. So everything here is built from single pieces of stone (`piece`), showers of them
(`shower`), surfaces that rub (`rub`), and the ground that takes the blow (`ground`).
"""
import sys
import zlib
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache

import numpy as np
from scipy import signal

import kit
from kit import RATE, band, clock, count, db, dice, drive, fade, high, low, put

RECORDINGS = kit.HERE / "recordings"


# ---- pieces ----

def piece(hz, rng, contact=0.0003, ring=1.0, modes=14, grit=0.5, tight=0.62):
    """One piece of stone is struck. `hz` is its lowest mode: 200 is a block, 800 a fist, 3000 a chip.
    `contact` is how long the blow lasts, `ring` stretches the ringing, `grit` is the crushed surface at the point of contact."""
    f = hz * np.arange(1, modes + 1) ** tight * rng.uniform(0.9, 1.12, modes)
    f = f[f < 17000]
    t60 = ring * 0.08 * (f / 500) ** -0.73 * rng.uniform(0.7, 1.35, len(f))
    gain = rng.uniform(0.25, 1, len(f)) * rng.choice([-1, 1], len(f)) / (1 + (2 * f * contact) ** 2)
    n = count(min(t60.max() * 1.15, 0.5))
    t = np.arange(n) / RATE
    out = (gain[:, None] * np.sin(2 * np.pi * f[:, None] * t) * 10 ** (-3 * t / t60[:, None])).sum(axis=0)
    if grit:
        k = min(n, count(0.012 + contact * 6))
        burst = rng.standard_normal(k) * 10 ** (-3 * t[:k] / (0.005 + contact * 5))
        out[:k] += low(burst, min(0.6 / contact, 15000), 1) * grit * np.abs(gain).sum() * 0.35
    k = max(count(contact * 0.7), 2)
    out[:k] *= np.sin(np.linspace(0, np.pi / 2, k)) ** 2
    return fade(out, 0, 0.002)


def ground(hz, t60, rng, contact=0.0015, knock=1.0):
    """The ground takes a blow: a short push of packed earth, half tone and half noise so that it is never a drum, with a knock above it that small speakers can carry."""
    n = count(t60 * 1.2)
    t = np.arange(n) / RATE
    ratios = np.array([1, 1.37, 1.9, 2.6, 3.5, 4.7]) * rng.uniform(0.92, 1.08, 6)
    gains = np.array([1, 0.75, 0.6 * knock, 0.55 * knock, 0.4 * knock, 0.25 * knock]) * rng.uniform(0.7, 1.2, 6)
    turn = hz * (t + 0.0016 * (1 - np.exp(-t / 0.012)))
    out = sum(g * np.sin(2 * np.pi * r * turn) * 10 ** (-3 * t / (t60 / r ** 0.6)) for r, g in zip(ratios, gains))
    soil = low(rng.standard_normal(n), hz * 3.2, 2)
    out += soil / np.abs(soil).max() * 1.5 * 10 ** (-3 * t / (t60 * 0.6))
    k = count(contact)
    out[:k] *= np.sin(np.linspace(0, np.pi / 2, k)) ** 2
    return fade(out, 0, 0.01)


def heavy_tail(rng, n, power=2.0, most=12.0):
    """Many small numbers and a few big ones, as pieces and blows are in nature."""
    return np.minimum(rng.random(n) ** (-1 / power), most)


def dying(rng, n, whole, crowd=0.02, power=1.25):
    """`n` irregular moments within `whole` seconds, crowded at first, then rarer and rarer, as in every real collapse (Omori's law of aftershocks)."""
    u = np.sort(rng.random(n))
    q = 1 - power
    return crowd * ((1 - u * (1 - (1 + whole / crowd) ** q)) ** (1 / q) - 1)


def shower(rate, lo, hi, rng, contact=0.00015, ring=0.6, kinds=18, power=2.0):
    """Very many tiny blows: `rate` says for every sample how many fall in a second. Their pieces have lowest modes from `lo` to `hi`."""
    n = len(rate)
    hits = (rng.random(n) < rate / RATE) * heavy_tail(rng, n, power) * rng.choice([-1, 1], n)
    which = rng.integers(0, kinds, n)
    out = np.zeros(n)
    for k in range(kinds):
        hz = lo * (hi / lo) ** ((k + rng.random()) / kinds)
        own = piece(hz, rng, contact * rng.uniform(0.7, 1.5), ring, modes=6, grit=0.8) * (lo / hz) ** 0.35
        out += signal.oaconvolve(hits * (which == k), own)[:n]
    return out


def wander(n, hz, rng, depth=0.5):
    """An uneven hand: a curve around 1 that changes about `hz` times a second."""
    k = max(int(n / RATE * hz) + 4, 5)
    knots = rng.normal(0, 1, k)
    return np.exp(depth * np.interp(np.linspace(0, k - 2, n), np.arange(k), knots))


def rub(speed, rng, lo=350, hi=1800, rate=5000, rough=38, contact=0.0005):
    """Two rough faces rub on each other: grains catch and let go, more of them and harder the faster it goes. `speed` is a curve from 0 to 1."""
    n = len(speed)
    speed = np.clip(speed, 0, None)
    push = speed ** 1.4 * wander(n, rough, rng, 0.45) * wander(n, 9, rng, 0.25)
    return shower(rate * (0.15 + speed), lo, hi, rng, contact, ring=0.35, power=2.6) * push


def bounce(hz, rng, height=0.09, times=3, contact=0.0003, ring=1.0, keep=0.42):
    """A piece lands and hops: every hop is shorter and softer, and it lands on another corner."""
    gain, at, out = 1.0, 0.0, []
    for i in range(times):
        out.append((at, gain, piece(hz * rng.uniform(0.88, 1.15), rng, contact * (1 + 0.25 * i), ring, modes=10, grit=0.6)))
        at += height * rng.uniform(0.75, 1.25)
        height *= keep * rng.uniform(0.75, 1.25)
        gain *= keep * rng.uniform(0.8, 1.35)
    x = np.zeros(count(at + 0.2))
    for a, g, p in out:
        put(x, p, a, g)
    return x


# ---- real stone ----
# Public domain recordings in `recordings/` lie inside the sounds as layers. Without them everything still works, only a little poorer.

@lru_cache(None)
def tape(name):
    """All recordings whose file name begins with `name`: mono, from the moment of the blow on, equally loud."""
    out = []
    for path in sorted(p for p in RECORDINGS.rglob(f"{name}*") if p.suffix in (".ogg", ".wav", ".flac", ".mp3")):
        x = kit.load(path).mean(axis=1)
        a = np.abs(x)
        x = x[max(np.nonzero(a > a.max() * 0.05)[0][0] - 24, 0):]
        out.append(high(x, 30) * db(-20 - kit.loudness(x)))
    return out


def real(name, rng, speed=1.0, keep=None, skip=0.0):
    """One of these recordings, played slower to be a bigger stone or faster to be a smaller one, and cut off softly after `keep` seconds."""
    some = tape(name)
    if not some:
        return None
    x = some[rng.integers(len(some))]
    x = x[count(skip):] if skip else x
    if keep:
        x = x[:count(keep * speed)]
    x = signal.resample(np.pad(x, (0, 256)), max(int((len(x) + 256) / speed), 64))
    return fade(x, 0.001 if skip else 0.0002, len(x) / RATE * 0.5)


def real_bits(name, rng, pieces=9, first=0.05, last=0.7, slow=1.1, fast=2.2, keep=0.09):
    """Recorded stones as falling pieces: small, short, each at another speed, thinning out."""
    if not tape(name):
        return None
    x = np.zeros(count(last + 0.4))
    for a in dying(rng, pieces, last - first, 0.12, 1.3):
        put(x, real(name, rng, slow * (fast / slow) ** rng.random(), keep * rng.uniform(0.6, 1.4)), first + a, rng.lognormal(0, 0.4) * (1 + a / 0.15) ** -0.9)
    return x


# ---- putting a sound together ----

def stack(seconds, *layers):
    """Adds layers of (samples, begin, dB): each is first brought to the same loudness, so the dB really say how much of it is heard."""
    out = np.zeros(count(seconds))
    for x, at, gain in layers:
        if x is not None:
            put(out, x, at, db(gain - 20 - kit.loudness(x)))
    return out


def yard(x, rng, wet=0.35, size=1.0, dull=3800):
    """A few near stones and the paving throw the sound back within 5 to 50 ms."""
    echo = np.zeros(count(0.075 * size))
    for i in range(22):
        put(echo, np.ones(1), rng.uniform(0.004, 0.06) * size, rng.choice([-1, 1]) * rng.uniform(0.3, 1))
    echo *= np.exp(-np.arange(len(echo)) / RATE / (0.018 * size))
    echo = low(echo, dull, 1)
    echo /= np.sqrt((echo ** 2).sum())
    out = np.pad(x, (0, len(echo) - 1))
    return out + signal.oaconvolve(x, echo) * wet


def finish(x, lufs, rng, seconds=None, glue=1.0, wet=0.3, floor=-64, size=1.0, end=0.05):
    """The last touch for every take: glue, near walls, no rumble below hearing, begins at once, ends in silence, right level."""
    x = x / np.abs(x).max()
    if glue:
        x = drive(x * glue, 1.0)
    x = high(yard(x, rng, wet, size) if wet else x, 32, 2)
    a = np.abs(x)
    begin = max(np.nonzero(a > a.max() * 0.03)[0][0] - count(0.0006), 0)
    e = np.convolve(x ** 2, np.ones(480) / 480, "same")
    last = np.nonzero(e > e.max() * 10 ** (floor / 10))[0][-1]
    x = x[begin:min(last + count(0.01), begin + count(seconds) if seconds else len(x))]
    return kit.level(fade(x, 0.0004, min(end, len(x) / RATE / 3)), lufs)


# ---- the breaking ----

def snap(rng, hz=420, cracks=6, within=0.012, contact=0.00008, ring=0.5):
    """A crack runs through a slab: a handful of fractures within a few thousandths of a second, each of them sharp and dry."""
    at = np.concatenate([[0], np.sort(rng.uniform(0.0008, within, cracks - 1))])
    x = np.zeros(count(within + 0.25))
    for i, a in enumerate(at):
        g = 1.25 if i == 0 else rng.uniform(0.25, 0.65) * (1 - 0.5 * a / within)
        put(x, piece(hz * rng.uniform(0.8, 1.9), rng, contact * rng.uniform(0.8, 1.8), ring, modes=20, grit=2.2), a, g)
    return x


def crunch(rng, pieces=300, whole=0.7, crowd=0.03, lo=260, hi=5200, power=1.0, contact=0.00018, ring=0.5):
    """The body falls apart: hundreds of pieces, few big and many small, crowded at first and then thinning out."""
    x = np.zeros(count(whole + 0.3))
    for a in dying(rng, pieces, whole, crowd, 1.6):
        hz = lo * min(heavy_tail(rng, 1, power, 99)[0], hi / lo * rng.uniform(0.3, 1)) * rng.uniform(0.85, 1.2)
        g = (lo / hz) ** 0.35 * min(rng.lognormal(0, 0.5), 1.6) * (1 + a / crowd) ** -0.75 * (1 - a / whole) ** 0.7 * min(1, 0.45 + a / 0.02)
        put(x, piece(hz, rng, contact * (lo * 4 / hz) ** 0.4, ring * rng.uniform(0.6, 1.4), modes=12, grit=1.2, tight=0.55), a, g * rng.choice([-1, 1]))
    return x


def glaze(rng, pieces=34, whole=0.3, lo=1500, hi=5200, ring=1.7):
    """The glaze and its thin plates splinter: small, bright and brittle, never like a glass."""
    x = np.zeros(count(whole + 0.2))
    for a in dying(rng, pieces, whole, 0.03, 1.5):
        hz = np.exp(rng.uniform(np.log(lo), np.log(hi)))
        put(x, piece(hz, rng, 0.00009, ring * rng.uniform(0.6, 1.2), modes=5, grit=0.4, tight=0.9), a + 0.001, rng.lognormal(0, 0.4) * (1 + a / 0.03) ** -0.7)
    return x


def debris(rng, pieces=11, first=0.11, last=0.75, lo=420, hi=2600, ring=0.6):
    """Pieces come down on pieces, the big ones early, and hop."""
    x = np.zeros(count(last + 0.7))
    for a in first + (last - first) * np.sort(rng.beta(1.0, 1.8, pieces)):
        late = (a - first) / (last - first)
        hz = lo * (hi / lo) ** np.clip(rng.uniform(0, 0.75) + 0.3 * late, 0, 1)
        g = (lo / hz) ** 0.3 * np.clip(rng.lognormal(0, 0.3), 0.5, 1.6) * (1 - 0.75 * late)
        put(x, bounce(hz, rng, rng.uniform(0.045, 0.1), rng.integers(2, 5), 0.0002 * (900 / hz) ** 0.3, ring), a, g)
    return x


def trickle(rng, seconds, rate=900, tau=0.22, rise=0.03, lo=1600, hi=5000, contact=0.00016):
    """Grit and dust run out: single grains, more and more of them, then fewer."""
    t = clock(seconds)
    curve = np.minimum(1, t / rise) * np.exp(-t / tau) * wander(len(t), 14, rng, 0.7)
    return shower(rate * curve, lo, hi, rng, contact, ring=0.5, power=1.8) * (0.25 + 0.75 * np.exp(-t / tau))


def chips(rng, seconds=0.2, rate=9000, tau=0.045, lo=2000, hi=8000):
    """What makes a break crisp: thousands of splinters tear off in the first tenth of a second."""
    t = clock(seconds)
    curve = np.minimum(1, t / 0.002) * np.exp(-t / tau) * wander(len(t), 60, rng, 0.8)
    return shower(rate * curve, lo, hi, rng, 0.00005, ring=0.45, power=1.6) * (0.3 + 0.7 * np.exp(-t / tau))


def make_break(rng):
    """A tile of glazed limestone bursts under the hand."""
    x = stack(
        1.6,
        (snap(rng, rng.uniform(380, 520), rng.integers(4, 7)), 0, 2),
        (crunch(rng, 380, rng.uniform(0.6, 0.85), rng.uniform(0.035, 0.055), hi=7500, contact=0.0001), 0.002, 0),
        (chips(rng), 0.001, -6),
        (ground(rng.uniform(66, 84), 0.2, rng), 0.0015, -5),
        (glaze(rng), 0.002, -9),
        (real("impactMining", rng, rng.uniform(0.62, 0.8), 0.35), 0, -2),
        (real("impactMining", rng, rng.uniform(1.0, 1.3), 0.16), rng.uniform(0.008, 0.03), -7),
        (real("impactPlate_light", rng, rng.uniform(0.75, 0.95), 0.12), 0.002, -17),
        (real_bits("impactMining", rng, 10), 0, -10),
        (debris(rng, rng.integers(12, 17), 0.09, rng.uniform(0.7, 0.95)), 0, -8),
        (trickle(rng, 1.3, hi=7500), 0.04, -14),
    )
    return finish(x, -18, rng, 1.4, glue=1.6)


def make_crack(rng):
    """A thick tile takes the first blow: a deep dry crack runs through it, grit trickles, but it holds."""
    late = np.zeros(count(0.45))
    for a in rng.uniform(0.06, 0.4, rng.integers(2, 5)):
        put(late, snap(rng, rng.uniform(500, 900), 2, 0.004), a, rng.uniform(0.25, 0.7) * (1 - a))
    x = stack(
        1.1,
        (snap(rng, rng.uniform(230, 300), rng.integers(6, 9), 0.03, 0.0001, 0.8), 0, 0),
        (crunch(rng, 90, 0.16, 0.02, 300, 5000, contact=0.00012), 0.002, -6),
        (chips(rng, 0.12, 5000, 0.02), 0, -12),
        (ground(rng.uniform(78, 96), 0.17, rng), 0.0015, -8),
        (real("impactMining", rng, rng.uniform(0.5, 0.62), 0.3), 0, -3),
        (late, 0, -17),
        (trickle(rng, 0.8, 500, 0.18, 0.05, 1500, 4200), 0.05, -21),
    )
    return finish(x, -20, rng, 0.9, glue=1.5)


# ---- falling and landing ----

def make_rubble(rng):
    """What is left of several tiles slides down and trickles out. It has no beginning that could be called a blow."""
    n = rng.uniform(1.5, 1.9)
    t = clock(n)
    pour = np.minimum(1, t / 0.09) ** 1.5 * np.exp(-t / 0.42) * wander(len(t), 7, rng, 0.5)
    x = np.zeros(count(n + 0.4))
    a = 0.02
    while a < n:
        p = pour[count(a)] if count(a) < len(pour) else 0
        hz = 330 * heavy_tail(rng, 1, 1.1, 10)[0] * rng.uniform(0.85, 1.2)
        put(x, bounce(hz, rng, rng.uniform(0.03, 0.07), rng.integers(1, 4), 0.0004, 0.6), a, (330 / hz) ** 0.4 * (0.12 + p) * rng.lognormal(0, 0.35))
        a += rng.exponential(1 / (14 + 150 * p))
    x = stack(
        n + 0.4,
        (x, 0, 0),
        (shower(1600 * pour, 900, 4200, rng, 0.0002, 0.5, power=2.2) * (0.4 + pour), 0, -9),
        (real_bits("impactMining", rng, 26, 0.06, 1.4, 0.6, 1.8, 0.12), 0, -4),
        (low(kit.noise(n, rng, -4), 170, 2) * pour ** 1.3 * wander(len(t), 24, rng, 0.6), 0, -12),
    )
    return finish(low(x, 7500, 1), -24, rng, 2.0, glue=1.2)


def make_pebble(rng):
    """One shard of stone or glaze lands on the paving and may hop."""
    hz = rng.uniform(850, 2100)
    x = bounce(hz, rng, rng.uniform(0.03, 0.07), rng.choice([1, 2, 2, 3, 4]), rng.uniform(0.0003, 0.0005), 0.55, 0.45)
    y = stack(0.4, (x, 0, 0), (shower(np.full(count(0.03), 700.0), 1500, 3500, rng, 0.0003, 0.4) * np.linspace(1, 0, count(0.03)), 0.001, -16))
    return finish(low(y, 4200, 1), -33, rng, 0.3, glue=0, wet=0.35)


def block(rng, hz, contact, ring=0.5):
    """A heavy squared stone meets the ground with one face: its own dull knock, cut short by the sand it sits in."""
    return piece(hz, rng, contact, ring, modes=24, grit=1.2, tight=0.6)


def sand(rng, seconds, rate=5000, lo=1100, hi=3800, contact=0.0003):
    """Sand is pressed and squirts aside: a soft crush, no hiss."""
    t = clock(seconds)
    curve = np.sin(np.pi * np.clip(t / seconds, 0, 1) ** 0.45) ** 1.5
    return shower(rate * curve, lo, hi, rng, contact, ring=0.3, power=3) * curve


def make_stone_fall(rng):
    """A block the size of a loaf crate drops on sandy paving: thud, knock, a rock to and fro."""
    second = rng.uniform(0.07, 0.13)
    hz = rng.uniform(170, 240)
    layers = [
        (block(rng, hz, 0.00028), 0, -2),
        (ground(rng.uniform(70, 88), 0.2, rng), 0, -5),
        (real("impactMining", rng, rng.uniform(0.45, 0.55), 0.3), 0, -6),
        (real("impactSoft_heavy", rng, rng.uniform(0.7, 0.85), 0.25), 0, -6),
        (crunch(rng, 60, 0.12, 0.02, 500, 5000, contact=0.00014), 0.001, -7),
        (sand(rng, 0.09, hi=5500, contact=0.0002), 0.001, -11),
        (block(rng, hz * rng.uniform(1.1, 1.35), 0.0005), second, -9),
        (ground(rng.uniform(85, 105), 0.12, rng), second, -15),
        (trickle(rng, 0.4, 260, 0.1), 0.05, -26),
    ]
    a = second
    for i in range(rng.integers(2, 5)):
        a += rng.uniform(0.05, 0.09) * 0.85 ** i
        layers.append((block(rng, hz * rng.uniform(1.3, 2), 0.0009, 0.6), a, -17 - 4 * i))
    return finish(stack(0.9, *layers), -22, rng, 0.7, glue=1.5)


def make_stone_set(rng):
    """A block is lowered on its bed: a short gritty scrape, then it sits."""
    n = rng.uniform(0.26, 0.36)
    t = clock(n)
    speed = np.sin(np.pi * (t / n) ** 0.8) ** 0.7 * np.linspace(0.6, 1, len(t))
    hz = rng.uniform(190, 260)
    x = stack(
        0.9,
        (rub(speed, rng, 300, 1500, 3200), 0, -9),
        (block(rng, hz, 0.0011, 0.5), n - 0.005, 0),
        (real("impactSoft_medium", rng, rng.uniform(0.7, 0.85), 0.2), n - 0.005, -5),
        (real("impactMining", rng, rng.uniform(0.5, 0.6), 0.12), n - 0.005, -10),
        (ground(rng.uniform(80, 98), 0.15, rng), n - 0.005, -4),
        (block(rng, hz * 1.4, 0.0011, 0.5), n + rng.uniform(0.018, 0.035), -9),
        (sand(rng, 0.07), n, -15),
        (trickle(rng, 0.25, 220, 0.07, 0.01, 1300, 3200), n + 0.02, -27),
    )
    return finish(low(x, 6000, 1), -28, rng, 0.7, glue=1.2)


def make_lift(rng):
    """A block is scraped off the ground."""
    n = rng.uniform(0.28, 0.42)
    t = clock(n)
    speed = np.minimum(1, t / 0.03) * (1 - t / n) ** 0.6 * wander(len(t), 11, rng, 0.35)
    x = stack(
        0.7,
        (block(rng, rng.uniform(260, 340), 0.0014, 0.4), 0, -7),
        (rub(np.clip(speed, 0, 1.3), rng, 280, 1500, 3000), 0.002, 0),
        (low(kit.noise(n, rng, -5), 220) * speed, 0, -9),
    )
    return finish(low(x, 5000, 1), -34, rng, 0.5, glue=1.0)


def make_boulder(rng):
    """A huge slab comes down: felt in the chest, the ground answers, grit runs."""
    n = 1.2
    t = clock(n)
    rumble = low(high(kit.noise(n, rng, -4), 38), 150, 2) * np.minimum(1, t / 0.03) * np.exp(-t / 0.22) * wander(len(t), 26, rng, 0.6)
    second = rng.uniform(0.1, 0.17)
    x = stack(
        1.7,
        (block(rng, rng.uniform(95, 125), 0.0005, 0.6), 0, -3),
        (snap(rng, rng.uniform(260, 340), 6, 0.02, 0.00015, 0.7), 0, -6),
        (ground(rng.uniform(47, 56), 0.45, rng, 0.002), 0, -2),
        (real("impactMining", rng, rng.uniform(0.3, 0.38), 0.6), 0, -4),
        (real("impactSoft_heavy", rng, rng.uniform(0.45, 0.55), 0.5), 0, -5),
        (real_bits("impactMining", rng, 8, 0.2, 0.9, 0.7, 1.6), 0, -16),
        (rumble, 0.01, -7),
        (crunch(rng, 240, 0.8, 0.05, 240, 3800), 0.002, -7),
        (block(rng, rng.uniform(130, 170), 0.0008, 0.5), second, -9),
        (ground(rng.uniform(60, 70), 0.3, rng), second, -10),
        (debris(rng, 9, 0.2, 0.9, 350, 1900), 0, -16),
        (trickle(rng, 1.3, 600, 0.3, 0.1), 0.05, -22),
    )
    return finish(x, -17, rng, 1.4, glue=1.9, size=1.4)


def gold(rng, seconds, tones, t60=0.9, attack=0.08):
    """A breath of gold: thin bronze edges that swell softly and fade. `tones` are frequencies of the old five."""
    x = np.zeros(count(seconds))
    for f in tones:
        for ratio, g in ((1, 1), (2.006, 0.35), (3.01, 0.12)):
            for off in (-0.7, 0.6):
                x += g * kit.modal([f * ratio + off], [1], [t60 / ratio ** 0.5], seconds, rng)[:len(x)] / len(tones)
    return x * np.minimum(1, clock(seconds) / attack) ** 1.5


def make_keystone_free(rng):
    """A heavy carved slab grinds loose out of its niche and drops free, with a breath of gold."""
    n = rng.uniform(0.42, 0.6)
    t = clock(n)
    jerks, a = np.full(len(t), 0.1), 0.0
    while a < n:
        long = rng.uniform(0.05, 0.17)
        k = clock(long)
        pull = np.minimum(1, k / 0.006) * (1 - k / long) ** rng.uniform(0.4, 1.1)
        put(jerks, pull, a, rng.uniform(0.35, 0.8) * (0.5 + 0.7 * a / n))
        a += long * rng.uniform(0.6, 1.25)
    x = stack(
        1.9,
        (block(rng, rng.uniform(170, 210), 0.0006, 0.6), 0, -7),
        (rub(jerks, rng, 170, 1300, 2600, 45, 0.0007), 0, -5),
        (low(kit.noise(n, rng, -4), 190) * jerks ** 1.5, 0, -8),
        (block(rng, rng.uniform(120, 150), 0.0006, 0.6), n + 0.05, 0),
        (real("impactMining", rng, rng.uniform(0.38, 0.46), 0.4), n + 0.05, -4),
        (ground(rng.uniform(54, 62), 0.38, rng), n + 0.05, -4),
        (crunch(rng, 110, 0.4, 0.04, 300, 3200), n + 0.052, -9),
        (trickle(rng, 0.8, 400, 0.25), n + 0.08, -23),
        (gold(rng, 1.2, (587.3, 880.0, 1318.5)), n - 0.02, -17),
    )
    return finish(x, -19, rng, 1.6, glue=1.6, size=1.2)


# ---- the yard ----

def make_chisel(rng):
    """A wooden mallet drives a copper chisel into limestone, and a few chips fly."""
    rod = kit.modal(rng.uniform(0.97, 1.03, 4) * np.array([1240, 2130, 3300, 4700]) * rng.uniform(0.94, 1.06), [1, 0.6, 0.25, 0.1], [0.06, 0.04, 0.025, 0.015], 0.09)
    chips = np.zeros(count(0.2))
    for a in rng.uniform(0.02, 0.13, rng.integers(1, 5)):
        put(chips, piece(rng.uniform(1300, 2600), rng, 0.0003, 0.6, 6), a, rng.uniform(0.3, 1) * (1 - 4 * a))
    x = stack(
        0.35,
        (piece(rng.uniform(420, 560), rng, 0.0007, 0.7, 7, 0.5, 0.9), 0, 0),
        (kit.blow(rod, 0.0003), 0, -7),
        (piece(rng.uniform(700, 900), rng, 0.0003, 0.5, 12, 1.5), 0.0008, -4),
        (chips, 0, -17),
        (real("impactMining", rng, rng.uniform(1.0, 1.25), 0.07), 0.0005, -5),
        (real("impactWood_light", rng, rng.uniform(0.85, 1.0), 0.07), 0, -8),
    )
    return finish(low(x, 4500, 1), -34, rng, 0.25, glue=0, wet=0.3)


def click_home(rng, hz, gold_part=-15, contact=0.0008):
    """A tile of stone in its gold frame settles: a soft heavy tock with the slightest touch of metal."""
    frame = kit.blow(kit.modal(rng.uniform(0.98, 1.02, 3) * np.array([1175, 1760, 2640]), [1, 0.5, 0.15], [0.07, 0.05, 0.03], 0.09), 0.0009)
    return stack(
        0.2,
        (piece(hz, rng, contact, 0.6, 8, 0.6, 0.8), 0, 0),
        (ground(hz * 0.42, 0.07, rng, 0.0015, 0.6), 0, -4),
        (frame, 0, gold_part),
        (real("impactGeneric_light", rng, hz / 420 * rng.uniform(0.75, 0.9), 0.06), 0, -7),
    )


def make_slide(rng):
    """Two polished tiles glide past each other and click home. The most frequent sound of all, so it only ever whispers."""
    n = rng.uniform(0.09, 0.12)
    t = clock(n + 0.02)
    speed = np.sin(np.pi * np.clip(t / (n + 0.02), 0, 1) ** 0.5)
    x = stack(
        0.4,
        (click_home(rng, rng.uniform(480, 600)), 0, -14),
        (rub(speed, rng, 420, 2300, 6500, 55, 0.0004), 0, -7),
        (low(kit.noise(n + 0.02, rng, -3), 420) * speed, 0, -10),
        (click_home(rng, rng.uniform(330, 390)), n, 0),
        (click_home(rng, rng.uniform(420, 500)), n + rng.uniform(0.011, 0.02), -7),
    )
    return finish(low(x, 4800, 1), -29, rng, 0.25, glue=0, wet=0.2)


def make_refuse(rng):
    """The same tiles bump into each other and slide back: a dull double knock."""
    a, b = rng.uniform(0.045, 0.06), rng.uniform(0.15, 0.19)
    go, back = clock(a + 0.01), clock(b - a - 0.01)
    x = stack(
        0.5,
        (click_home(rng, rng.uniform(460, 560)), 0, -13),
        (rub(np.sin(np.pi * go / go[-1]) ** 1.1, rng, 380, 1300, 5500, 55, 0.0008), 0, -9),
        (piece(rng.uniform(210, 250), rng, 0.0013, 0.45, 14, 0.9, 0.6), a, 0),
        (ground(rng.uniform(105, 120), 0.1, rng), a, -4),
        (rub(np.sin(np.pi * back / back[-1]) ** 1.1, rng, 340, 1200, 4500, 50, 0.0008), a + 0.01, -11),
        (piece(rng.uniform(170, 205), rng, 0.0015, 0.42, 14, 0.8, 0.6), b, -2),
        (ground(rng.uniform(88, 100), 0.12, rng), b, -6),
    )
    return finish(low(x, 2800, 1), -27, rng, 0.4, glue=1.0, wet=0.2)


def make_land(rng):
    """One tile settles on the one below: a soft heavy tock."""
    hz = rng.uniform(300, 400)
    x = stack(
        0.25,
        (click_home(rng, hz, -20, 0.0011), 0, 0),
        (piece(hz * rng.uniform(1.25, 1.6), rng, 0.001, 0.5, 6, 0.5), rng.uniform(0.012, 0.03), -11),
        (sand(rng, 0.03, 3000, 900, 2200, 0.0005), 0.001, -19),
    )
    return finish(low(x, 2800, 1), -33, rng, 0.15, glue=0, wet=0.2)


def make_shuffle(rng):
    """All sixty-four tiles rattle and slide into new places."""
    n = rng.uniform(1.0, 1.15)
    x, glide = np.zeros(count(n + 0.4)), np.zeros(count(n + 0.4))
    for i in range(90):
        a = n * rng.beta(1.7, 1.9)
        hz = rng.uniform(280, 700)
        put(x, piece(hz, rng, rng.uniform(0.0004, 0.0009), 0.7, 9, 0.7, 0.75), a, rng.lognormal(-0.2, 0.45))
        k = clock(rng.uniform(0.06, 0.14))
        if i % 2:
            put(glide, rub(np.sin(np.pi * k / k[-1]), rng, 380, 1700, 5000, 50, 0.0006), a * 0.92)
    k = np.zeros(len(x))
    for i, a in enumerate(n + np.cumsum(rng.uniform(0.02, 0.05, 4))):
        put(k, click_home(rng, rng.uniform(260, 330)), a - 0.05, 0.8 ** i)
    t = clock(n + 0.4)
    x = stack(n + 0.4, (x, 0, 0), (glide, 0, -7), (k, 0, -9), (low(kit.noise(n + 0.4, rng, -4), 200) * np.sin(np.pi * np.clip(t / n, 0, 1)) ** 1.5, 0, -10))
    return finish(low(x, 6000, 1), -22, rng, 1.4, glue=1.3)


def soft(rng, seconds, hz, attack=0.006):
    """A blow without an edge: a body, a heel, a sack of sand. Mostly low noise, so that it never sings."""
    t = clock(seconds)
    thud = low(rng.standard_normal(len(t)), hz, 3)
    thud = thud / np.abs(thud).max() * 10 ** (-3 * t / seconds)
    put(thud, ground(hz * 0.45, seconds * 0.7, rng, attack, 0.35), 0, 0.22)
    return fade(thud, attack, 0.01)


def cloth(rng, seconds):
    """Linen folds: small soft gusts, never a steady hiss."""
    t = clock(seconds)
    gust = np.clip(wander(len(t), 22, rng, 0.9) - 0.5, 0, 3)
    return band(kit.noise(seconds, rng, -2), 500, 2600, 1) * gust * np.sin(np.pi * t / seconds) ** 0.8


def make_body_fall(rng):
    """Somebody faints: knees, hip and shoulder on sand, and linen that settles."""
    a, b = rng.uniform(0.09, 0.14), rng.uniform(0.2, 0.28)
    x = stack(
        0.9,
        (soft(rng, 0.16, 260), 0, -7),
        (soft(rng, 0.26, 200), a, 0),
        (soft(rng, 0.15, 280), b, -8),
        (cloth(rng, 0.6), 0.01, -13),
        (sand(rng, 0.12, 4000, 1000, 2800, 0.0004), a, -15),
        (sand(rng, 0.08, 4000, 1000, 2800, 0.0004), b, -20),
    )
    return finish(low(x, 4000, 1), -28, rng, 0.7, glue=1.2, wet=0.15)


def make_step(rng):
    """A bare foot or a sandal on sand over stone."""
    n = rng.uniform(0.08, 0.13)
    x = stack(
        0.3,
        (soft(rng, 0.08, rng.uniform(260, 360), 0.003), 0, -1),
        (sand(rng, n, 4500, 900, 2600, 0.0004), 0.002, -4),
        (real("footstep_carpet", rng, rng.uniform(0.9, 1.1), 0.12), 0, -4),
        (real("footstep_concrete", rng, rng.uniform(0.8, 1.0), 0.09), 0, -11),
        (soft(rng, 0.06, rng.uniform(320, 450), 0.005), rng.uniform(0.045, 0.07), -7),
    )
    return finish(low(x, 3200, 1), -41, rng, 0.2, glue=0, wet=0.15)


def make_creak(rng):
    """Rope under load and dry timber: fibres catch and let go, and the beam answers."""
    n = rng.uniform(0.6, 1.2)
    t = clock(n)
    swell = np.sin(np.pi * (t / n) ** rng.uniform(0.6, 1.4)) ** 0.8
    rate = rng.uniform(28, 48) * (1 + rng.uniform(0.3, 0.9) * swell) * wander(len(t), 6, rng, 0.12)
    turns = np.cumsum(rate) / RATE
    k = np.nonzero(np.diff(np.floor(turns)))[0]
    slips = np.zeros(len(t))
    slips[np.clip(k + rng.integers(-90, 90, len(k)), 0, len(t) - 1)] = rng.lognormal(0, 0.45, len(k))
    beam = sum(kit.modal([f * rng.uniform(0.92, 1.08)], [g], [d], 0.12) for f, g, d in ((260, 0.8, 0.07), (430, 1, 0.06), (690, 0.8, 0.045), (1050, 0.45, 0.035), (1620, 0.2, 0.025)))
    x = stack(
        n + 0.2,
        (signal.oaconvolve(slips * swell, kit.blow(beam, 0.0009))[:len(t)], 0, 0),
        (shower(260 * swell, 600, 2400, rng, 0.0005, 0.4) * swell, 0, -12),
    )
    return finish(low(x, 3000, 1), -36, rng, 1.4, glue=1.0, wet=0.25)


SOUNDS = {
    "crack": (12, make_crack), "break": (18, make_break), "rubble": (9, make_rubble), "pebble": (24, make_pebble),
    "stone_fall": (14, make_stone_fall), "stone_set": (12, make_stone_set), "lift": (9, make_lift), "boulder": (8, make_boulder),
    "keystone_free": (6, make_keystone_free), "chisel": (20, make_chisel), "slide": (16, make_slide), "refuse": (8, make_refuse),
    "land": (24, make_land), "shuffle": (4, make_shuffle), "body_fall": (5, make_body_fall), "step": (24, make_step), "creak": (9, make_creak),
}


# ---- all of them ----

def takes(name):
    """All takes of one sound, always the same ones."""
    n, make = SOUNDS[name]
    return [make(dice([zlib.crc32(name.encode()), i])) for i in range(n)]


def make(name):
    kit.save(name, takes(name))
    return name


if __name__ == "__main__":
    wanted = sys.argv[1:] or list(SOUNDS)
    with ProcessPoolExecutor(2) as pool:
        for done in pool.map(make, wanted):
            print(done)
