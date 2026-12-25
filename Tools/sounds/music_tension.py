"""Tension: patience runs out. A loop without tune or chord that can lie over every piece: a heart, one low tone on D that will not keep still,
dry fingers on a skin that come and go in waves, and air that seems to rise for ever. It is built on a circle, so it has no seam."""
import numpy as np
from scipy import signal

from kit import RATE, band, clock, count, db, dice, high, low, noise, pan, room
from music_desk import integrated, limit, round_off
from music_drums import hit

SECONDS = 24.0


def around(into, x, at, gain=1.0):
    """Adds `x` on the circle: what runs over the end goes on at the beginning."""
    k = (int(round(at * RATE)) + np.arange(len(x))) % len(into)
    np.add.at(into, k, x * gain)


def turning(rng, most, slow=1):
    """A slow curve between 0 and 1 that comes back to where it began."""
    t = clock(SECONDS) / SECONDS * 2 * np.pi
    x = sum(np.sin(k * t + rng.uniform(0, 2 * np.pi)) / k ** 0.5 for k in range(slow, most + 1))
    return (x - x.min()) / (x.max() - x.min())


def hum(rng):
    """D, very low, whose overtones swell and sink, with a second string beside it that beats against it. Every wave closes on itself."""
    t, out = clock(SECONDS), np.zeros((count(SECONDS), 2))
    for f, g in ((36.7, 0.5), (73.4, 1.0), (74.2, 0.55), (146.8, 0.32), (147.7, 0.2), (220.2, 0.15), (293.7, 0.08), (440.5, 0.05), (587.4, 0.03)):
        f = round(f * SECONDS) / SECONDS
        x = np.sin(2 * np.pi * f * t + 0.35 * np.sin(2 * np.pi * 3 / SECONDS * t) + rng.uniform(0, 6))
        out += pan(x * g * (0.25 + 0.75 * turning(rng, 6, 2)), rng.uniform(-0.9, 0.9) if f > 100 else 0)
    return out


def heart(rng):
    """Two soft blows, long and short, a little faster and slower as breath goes."""
    out, at, n = np.zeros((count(SECONDS), 2)), 0.0, 25
    gaps = 1 + 0.045 * np.sin(np.linspace(0, 4 * np.pi, n, endpoint=False)) + rng.normal(0, 0.008, n)
    gaps *= SECONDS / gaps.sum()
    for i, gap in enumerate(gaps):
        around(out, pan(hit("B", 7 if i % 4 else 8, int(rng.integers(6))), 0), at)
        around(out, pan(hit("D", 5, int(rng.integers(6))), 0.05), at + 0.265 * gap + rng.normal(0, 0.006), 0.55)
        at += gap
    return out


def fingers(rng):
    """Dry ticks that crowd together and thin out three times in a round, wandering from side to side."""
    out, at = np.zeros((count(SECONDS), 2)), 0.0
    while at < SECONDS - 0.05:
        wave = 0.5 - 0.5 * np.cos(2 * np.pi * 3 * at / SECONDS)
        f = (0.3 + 0.5 * wave) * rng.uniform(0.65, 1.15)
        around(out, pan(hit("F" if rng.random() < 0.78 else "K", int(np.clip(round(f * 9), 1, 7)), int(rng.integers(6))), 0.55 * np.sin(2 * np.pi * at / SECONDS * 2) + rng.normal(0, 0.1)), at)
        at += 1 / (3.6 + 4.2 * wave) * rng.choice([1, 1, 1, 2]) * rng.uniform(0.94, 1.06)
    return out


def rise(rng):
    """Three breaths of air, each climbing two octaves, each begun before the last is gone."""
    out, span, hop = np.zeros((count(SECONDS), 2)), 12.0, 960
    for i in range(4):
        n = count(span)
        for side in (-0.6, 0.6):
            x, y = noise(span, rng), np.zeros(n)
            window = signal.windows.hann(2 * hop, sym=False)
            for k in range(0, n - 2 * hop, hop):
                u = k / n
                f = 260 * 4 ** u
                y[k:k + 2 * hop] += band(x[k:k + 2 * hop], f * 0.8, f * 1.25, 1) * window * np.sin(np.pi * u) ** 2
            around(out, pan(y, side), i * SECONDS / 4)
    return out


def make():
    """All four on their circle, in a small dark room that is a circle, too."""
    rng = dice(24)
    out, wet = np.zeros((count(SECONDS), 2)), np.zeros((count(SECONDS), 2))
    for x, lufs, share in ((hum(rng), -32, 0.1), (heart(rng), -26.5, 0.12), (fingers(rng), -30, 0.22), (rise(rng), -32.5, 0.3)):
        x = round_off(x * db(lufs - integrated(np.concatenate([x, x]))), db(lufs + 18))
        out += x
        wet += x * share
    space = high(room(1.3, dice(5), bright=3500), 120)
    space = np.pad(space, ((0, len(out) - len(space)), (0, 0)))
    out += np.fft.irfft(np.fft.rfft(wet, axis=0) * np.fft.rfft(space, axis=0), len(out), axis=0)
    twice = np.concatenate([out, out, out])
    twice = limit(low(high(twice, 30), 9000, 1), -4)
    n = len(out)
    return twice[n:2 * n] * db(-25 - integrated(twice[n:]))
