"""The hand drums, shakers, claps and gongs of the music, all made from skins, wood, metal and grains that are struck here.

A rhythm is a text with one letter for each step: capital letters are strong, small ones soft, a dot is a rest.
"""
from functools import lru_cache

import numpy as np
from scipy import signal

from kit import RATE, band, blow, clock, count, db, dice, fade, loudness, low, modal, noise, pan, put

from music_desk import awake

SKIN = np.array([1.0, 1.593, 2.136, 2.296, 2.653, 2.917, 3.156, 3.5, 3.6, 4.06, 4.6, 5.13])


def skin(f, gains, t60s, seconds, force, sink=0.05, contact=0.002, rng=None):
    """A stretched skin: its modes ring together, a little higher at the start of a strong stroke."""
    t = clock(seconds)
    bend = t + sink * force * 0.03 * (1 - np.exp(-t / 0.03))
    x = sum(g * np.sin(2 * np.pi * f * r * bend + (0 if rng is None else rng.uniform(-0.3, 0.3))) * 10 ** (-3 * t / d) for r, g, d in zip(SKIN, gains, t60s))
    return blow(x, contact)


def flick(seconds, lo, hi, fast, rng):
    """The noise of fingers, hands or sticks touching."""
    t, x = clock(seconds), band(noise(seconds, rng), lo, hi)
    return x / x.std() * np.minimum(1, t / 0.0006) * np.exp(-t / fast)


def frame_dum(force, rng, f=73.4):
    """The thumb in the open skin of a large frame drum, tuned to D."""
    f = f * rng.uniform(0.99, 1.01)
    x = skin(f, [1, 0.5, 0.36, 0.42, 0.3, 0.24, 0.2, 0.17, 0.15, 0.1, 0.08, 0.06], [0.95, 0.42, 0.3, 0.32, 0.22, 0.18, 0.15, 0.12, 0.11, 0.1, 0.08, 0.07], 1.1, force, 0.09, 0.0045 - 0.002 * force, rng)
    put(x, flick(0.06, 220, 1700, 0.011, rng), 0, 0.42 * force)
    buzz = band(noise(0.5, rng), 380, 1500) * np.abs(np.sin(2 * np.pi * f * clock(0.5))) ** 6 * np.exp(-clock(0.5) / 0.11)
    return put(x, buzz, 0.004, 0.22 * force)


def frame_tek(force, rng, f=73.4):
    """A ring finger near the rim."""
    g = np.array([0.1, 0.5, 0.8, 0.5, 1, 0.9, 0.8, 0.6, 0.6, 0.5, 0.45, 0.4]) * rng.uniform(0.6, 1.3, 12)
    x = skin(f * 1.5 * rng.uniform(0.98, 1.03), g / 3, np.array([0.2, 0.2, 0.18, 0.17, 0.15, 0.14, 0.13, 0.12, 0.11, 0.1, 0.09, 0.08]), 0.32, force, 0.03, 0.0009, rng)
    x += modal(np.array([540, 820, 1240, 1710]) * rng.uniform(0.97, 1.03), [0.16, 0.12, 0.07, 0.03], [0.07, 0.055, 0.04, 0.03], 0.32)
    return put(x, flick(0.04, 1200, 5200, 0.0045, rng), 0, 0.3 * (0.4 + force))


def frame_ka(force, rng):
    """The other hand, lighter and higher."""
    return frame_tek(force * 0.8, rng, 88) * 0.8


def frame_slap(force, rng):
    """A flat hand that stops the skin."""
    x = skin(110, np.array([0.6, 0.7, 0.8, 0.5, 0.7, 0.5, 0.4, 0.3, 0.3, 0.2, 0.2, 0.1]) / 2.5, np.full(12, 0.07), 0.25, force, 0.06, 0.0012, rng)
    return put(x, flick(0.06, 700, 3600, 0.009, rng), 0, 0.55)


def goblet_dum(force, rng):
    """The open bass stroke of a clay goblet drum: the skin, and the air in the neck."""
    f = 98 * rng.uniform(0.99, 1.012)
    x = skin(f, [1, 0.55, 0.36, 0.42, 0.26, 0.2, 0.15, 0.13, 0.1, 0.08, 0.05, 0.04], np.array([0.5, 0.26, 0.18, 0.2, 0.14, 0.12, 0.1, 0.09, 0.08, 0.07, 0.06, 0.05]), 0.7, force, 0.13, 0.0024, rng)
    x += modal([f * 0.74, f * 1.94], [0.3, 0.14], [0.35, 0.16], 0.7)
    return put(x, flick(0.04, 350, 2600, 0.007, rng), 0, 0.45 * force)


def goblet_tek(force, rng):
    """Fingertips on the rim of the goblet drum: a short bright ring of clay."""
    f = np.array([392, 618, 871, 1130, 1492, 1960, 2540, 3180]) * rng.uniform(0.985, 1.015)
    x = blow(modal(f, np.array([0.45, 0.6, 1, 0.7, 0.42, 0.24, 0.12, 0.05]) * rng.uniform(0.6, 1.3, 8) / 2.4, [0.13, 0.15, 0.16, 0.12, 0.09, 0.07, 0.05, 0.04], 0.24), 0.0005)
    return put(x, flick(0.03, 1500, 6000, 0.0035, rng), 0, 0.26 * (0.4 + force))


def goblet_ka(force, rng):
    """The left hand's answer to it."""
    return signal.resample(goblet_tek(force * 0.8, rng), int(count(0.24) * 0.91)) * 0.75


def pot(force, rng):
    """A clay pot whose mouth is half closed: a round tone that slides up."""
    t = clock(0.5)
    f = 88 + 52 * (1 - np.exp(-t / 0.07)) * rng.uniform(0.85, 1.1)
    x = np.sin(2 * np.pi * np.cumsum(f) / RATE) * 10 ** (-3 * t / 0.42) * np.minimum(1, t / 0.004)
    x += 0.18 * np.sin(4.1 * np.pi * np.cumsum(f) / RATE) * 10 ** (-3 * t / 0.2)
    return put(x, flick(0.03, 500, 1900, 0.006, rng), 0, 0.22 * force)


def big(force, rng, f=55):
    """A great barrel drum, struck with a soft beater, far below the others."""
    x = skin(f, [1, 0.6, 0.4, 0.45, 0.3, 0.24, 0.18, 0.15, 0.13, 0.1, 0.07, 0.05], np.array([1.7, 0.9, 0.6, 0.6, 0.42, 0.36, 0.3, 0.26, 0.24, 0.2, 0.16, 0.14]), 2.0, force, 0.1, 0.0065 - 0.003 * force, rng)
    return put(x, flick(0.12, 160, 1100, 0.02, rng), 0, 0.3 * force)


def shake(force, rng, length=0.1, centre=5200):
    """Seeds in a gourd, thrown once: they gather, hit the wall, and trickle."""
    t = clock(length + 0.06)
    env = np.minimum(1, t / (length * 0.42)) ** 2.2 * np.exp(-np.maximum(t - length * 0.42, 0) / (length * 0.24))
    seeds = rng.standard_normal(len(t)) * (rng.random(len(t)) < 0.02 + 0.10 * env)
    x = band(seeds, centre * 0.62, centre * 1.45, 1) + 0.5 * band(seeds, 900, 1500, 1) * env
    return fade(x * env * 1.6, 0, 0.03)


def rattle(force, rng):
    """A sistrum: thin bronze discs slide on their rods."""
    n = 26
    x = np.zeros(count(0.34))
    times = np.sort(rng.gamma(2.0, 0.016, n))
    for t in times[times < 0.2]:
        f = rng.uniform(3300, 8200) * np.array([1, 1.47, 2.09])
        put(x, modal(f, [1, 0.6, 0.3], rng.uniform(0.03, 0.11, 3), 0.12, rng), t, rng.uniform(0.2, 1) * np.exp(-t / 0.07))
    return low(x, 9000, 1) * 0.16


def jingle(force, rng):
    """One shiver of the small cymbals of a tambourine."""
    x = np.zeros(count(0.4))
    for _ in range(5):
        f = rng.uniform(4200, 6400) * np.array([1, 1.34, 1.81, 2.23])
        for t in rng.uniform(0, 0.02) + np.cumsum(rng.uniform(0.008, 0.02, 3)):
            put(x, modal(f, [1, 0.7, 0.5, 0.3], rng.uniform(0.1, 0.24, 4), 0.32, rng), t - 0.01, rng.uniform(0.3, 1) * np.exp(-t / 0.03))
    return low(x, 9500, 1) * 0.09


def clap(force, rng, people=5):
    """Some people clap together, never quite: cupped hands, each pair with its own hollow. Stereo."""
    out = np.zeros((count(0.3), 2))
    for i in range(people):
        x, f = np.zeros(count(0.12)), rng.uniform(780, 1500)
        for j in range(rng.integers(1, 3)):
            put(x, flick(0.1, f * 0.6, f * 1.8, rng.uniform(0.006, 0.013), rng), j * rng.uniform(0.004, 0.009))
        put(out, pan(x, rng.uniform(-0.9, 0.9)), 0.012 + rng.normal(0, 0.007) + 0.01, rng.uniform(0.5, 1) * 0.4)
    return out


def finger(force, rng):
    """One dry fingertip on a skin."""
    x = skin(190 * rng.uniform(0.9, 1.15), np.array([0.3, 0.6, 0.8, 0.5, 0.8, 0.5, 0.5, 0.3, 0.3, 0.2, 0.2, 0.1]) / 2.5, np.full(12, 0.045), 0.12, force, 0.02, 0.0008, rng)
    return put(x, flick(0.02, 1100, 4200, 0.0025, rng), 0, 0.3)


def wood(force, rng, f=620):
    """Two hard sticks of wood."""
    f = f * rng.uniform(0.985, 1.015)
    return blow(modal([f, f * 2.41, f * 3.9], [1, 0.3, 0.1], [0.1, 0.05, 0.03], 0.16), 0.0006) * 0.6


def gong(force, rng, f=73.4, seconds=8.0):
    """A wide bronze gong, touched softly: the deep tone first, the shimmer blooms after it and is gone sooner."""
    t, x = clock(seconds), np.zeros(count(seconds))
    for i in range(64):
        r = 1 + i * 0.41 + rng.uniform(-0.12, 0.12)
        g, d, late = (1 + i) ** -0.6 * rng.uniform(0.4, 1.2), seconds * 1.1 / (1 + 0.13 * i), 0.02 + 0.012 * i
        x += g * np.sin(2 * np.pi * f * r * t + rng.uniform(0, 6)) * 10 ** (-3 * t / d) * (1 - np.exp(-t / late))
    return fade(x * 0.4, 0.004, 1.5)


KIT = {"D": frame_dum, "T": frame_tek, "K": frame_ka, "S": frame_slap, "O": goblet_dum, "N": goblet_tek, "M": goblet_ka, "P": pot, "B": big, "H": shake,
       "R": rattle, "J": jingle, "C": clap, "F": finger, "W": wood, "G": gong}


LOUD = {"D": -17, "T": -20, "K": -23, "S": -20, "O": -17, "N": -20, "M": -23, "P": -18, "B": -15, "H": -26, "R": -26, "J": -27, "C": -22, "F": -26, "W": -23, "G": -18}


@lru_cache(None)
def even(letter):
    """What brings a full stroke of this kind to its loudness in the kit."""
    return db(LOUD[letter] - np.mean([loudness(KIT[letter](1.0, dice([ord(letter), i]))) for i in range(4)]))


@lru_cache(2048)
def hit(letter, strength, take):
    """One stroke out of six different ones for each of nine strengths; softer is darker."""
    x = KIT[letter](strength / 9, dice([ord(letter), strength, take])) * even(letter)
    x = low(x, 1400 + 9000 * (strength / 9) ** 1.2, 1) if letter in "DTKSONMBCW" else x
    return x * (strength / 9) ** 1.35


def drum(strokes, hand, seconds, sides=None, spread=0.05):
    """Plays (beat, letter, force) strokes, never the same take twice in a row. `sides` tells where each letter sits. Stereo."""
    out, last = np.zeros((count(seconds), 2)), {}
    for beat, letter, force in sorted(strokes):
        take = (last.get(letter, 0) + int(hand.rng.integers(1, 6))) % 6
        last[letter] = take
        f = hand.touch(force, 0.09)
        x = hit(letter, int(np.clip(round(f * 9), 1, 9)), take)
        side = (sides or {}).get(letter, 0) + hand.rng.normal(0, spread)
        early = 0.04 if letter == "H" else 0.012 if letter in "RJ" else 0
        put(out, x if x.ndim == 2 else pan(x, side), max(hand.when(beat) - early, 0), hand.rng.uniform(0.92, 1.05))
    return awake(out)


def rhythm(text, start, step=0.25, strong=0.85, soft=0.42):
    """Text to strokes: 'D..t D.t.' One letter for each step; spaces are only for the eye."""
    return [(start + i * step, c.upper(), strong if c.isupper() else soft) for i, c in enumerate(text.replace(" ", "")) if c != "."]


def bars(patterns, first, last, time, rng, step=0.25, fills=(), every=4, ghosts=None, chance=0.2, arc=0.12, strong=0.85, soft=0.42):
    """Fills bars `first` to `last` with patterns in a changing order; each `every`th bar is a fill. In rests, `ghosts` (letters) appear softly by chance."""
    out, before = [], None
    for n in range(first, last + 1):
        if fills and (n - first + 1) % every == 0:
            text = fills[int(rng.integers(len(fills)))]
        else:
            choice = [p for p in patterns if p != before] or list(patterns)
            text = patterns[0] if before is None or (before != patterns[0] and rng.random() < 0.45) else choice[int(rng.integers(len(choice)))]
        before, text = text, text.replace(" ", "")
        rise = 1 + arc * np.sin(np.pi * ((n - first) % 8) / 8) - arc / 2
        out += [(b, c, f * rise) for b, c, f in rhythm(text, time.bar(n), step, strong, soft)]
        if ghosts:
            for i, c in enumerate(text):
                if c == "." and rng.random() < chance * (0.5 if i % 2 == 0 else 1):
                    out.append((time.bar(n) + i * step, ghosts[int(rng.integers(len(ghosts)))].upper(), rng.uniform(0.14, 0.26)))
    return out


def pause(strokes, time, *spans):
    """Takes the drums away from (bar, beat) to the end of that bar: a held breath before something new."""
    return [k for k in strokes if not any(time.bar(b) + x - 0.01 <= k[0] < time.bar(b + 1) - 0.01 for b, x in spans)]
