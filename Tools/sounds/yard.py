"""Voices and air: the workers' crowd, one man lifting, and the places around the building site that lie under the music.

`python3 yard.py` makes everything, `python3 yard.py cheer sea` only those. A crowd is always made of single men: each has his own throat, pitch,
place and timing. The loops are made on a ring: whatever runs over the end goes on at the beginning, so there is no seam to hide.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass

import numpy as np
from scipy import ndimage, signal

import kit
from kit import RATE, band, clock, count, decay, dice, fade, high, low, noise, pan

HOP, FRAME, SIZE = 256, 1024, 2048
BINS = np.fft.rfftfreq(SIZE, 1 / RATE)


# ---- tools ----

def mould(x, shape, hop=HOP):
    """Sends `x` through a filter that never stands still: one row of `shape` (a gain for each of BINS) for every `hop` samples. Goes round at the end."""
    frame = hop * FRAME // HOP
    size = 2 * (SIZE // 2) if frame <= FRAME else 2 * frame
    window = signal.windows.hann(frame, sym=False) / 2
    n, rows = len(x), len(shape)
    turned = np.concatenate([x[-frame:], x, x[:frame]])
    out = np.zeros(n + 2 * (size + frame))
    grid = np.fft.rfftfreq(size, 1 / RATE)
    for at in range(0, rows, 256):
        part = shape[at:at + 256]
        if size != SIZE:
            part = np.stack([np.interp(grid, BINS, np.abs(row)) for row in part])
        starts = np.arange(at, at + len(part)) * hop
        grains = turned[(starts + frame // 2)[:, None] + np.arange(frame)] * window
        grains = np.fft.irfft(np.fft.rfft(grains, size, axis=1) * part, size, axis=1)
        for s, g in zip(starts, grains):
            out[s:s + size] += g
    early, out = out[:frame // 2], out[frame // 2:]
    ring = out[:n].copy()
    ring[-len(early):] += early[-n:]
    rest = out[n:n + size + frame]
    for k in range(0, len(rest), n):
        ring[:len(rest[k:k + n])] += rest[k:k + n]
    return ring


def drift(n, rng, slow, seconds):
    """A smooth random curve of `n` points over `seconds` that ends where it began. It changes about every `slow` seconds; its usual size is 1."""
    s = np.zeros(n // 2 + 1, complex)
    top = min(max(int(seconds / slow), 2), n // 2)
    s[1:top + 1] = rng.standard_normal(top) + 1j * rng.standard_normal(top)
    x = np.fft.irfft(s, n)
    return x / x.std()


def even(seconds):
    """About so many seconds, but a whole number of the steps in which `mould` works on long sounds, so that they close to a ring."""
    return round(seconds * RATE / 1024) * 1024 / RATE


def drop(into, x, at, gain=1.0):
    """Adds `x` to a ring: what runs over the end goes on at the beginning."""
    k = int(round(at * RATE)) % len(into)
    while len(x):
        n = min(len(x), len(into) - k)
        into[k:k + n] += x[:n] * gain
        x, k = x[n:], 0
    return into


def round_noise(seconds, rng, slope=0.0, lo=None, hi=None):
    """Noise that runs into its own beginning, if wanted only from `lo` to `hi` Hz with soft edges."""
    n = count(seconds)
    f = np.maximum(np.fft.rfftfreq(n, 1 / RATE), 20)
    s = np.fft.rfft(rng.standard_normal(n)) * (f / 1000) ** (slope / 6.0206)
    if lo:
        s *= 1 / np.sqrt(1 + (lo / f) ** 4)
    if hi:
        s *= 1 / np.sqrt(1 + (f / hi) ** 4)
    x = np.fft.irfft(s, n)
    return x / x.std()


def ring_round(x, space, wet=0.3):
    """`x` (stereo, a ring) heard in `space`, still a ring."""
    n = len(x)
    s = np.fft.rfft(x, axis=0) * np.fft.rfft(space[:n], n, axis=0)
    return x * (1 - wet * 0.5) + np.fft.irfft(s, n, axis=0) * wet


def aside(x, side, late=0.0004):
    """Pans, and lets the farther ear hear it a moment later."""
    out = pan(x, side * 0.8)
    k = int(abs(side) * late * RATE)
    if k:
        c = 0 if side > 0 else 1
        out[:, c] = np.concatenate([np.zeros(k), out[:-k, c]])
    return out


# ---- a man's voice ----

# The first five resonances of a man's throat for each vowel, and how loud it leaves the mouth. "m" is a closed mouth.
VOWELS = {
    "a": (730, 1120, 2450, 3400, 4400, 1.0), "A": (660, 1650, 2420, 3450, 4400, 1.0), "e": (510, 1800, 2480, 3450, 4400, 0.9),
    "i": (290, 2150, 2850, 3500, 4400, 0.6), "o": (520, 880, 2400, 3300, 4300, 0.9), "u": (320, 820, 2250, 3200, 4300, 0.65),
    "@": (500, 1400, 2400, 3350, 4400, 0.85), "m": (260, 1050, 2150, 3100, 4200, 0.3),
}


@dataclass
class Man:
    pitch: float   # Hz when he talks
    size: float    # resonances, 1 is an ordinary man, less is a longer throat
    side: float    # -1 left, 1 right
    far: float     # 0 near, 1 far
    rough: float   # how hoarse
    airy: float    # breath in the voice
    late: float    # his own delay in seconds


def crew(n, rng, late=0.12):
    """So many men, all different, spread from left to right."""
    sides = rng.permutation(np.linspace(-0.95, 0.95, n))
    return [Man(rng.uniform(95, 175), rng.uniform(0.9, 1.12), s, rng.uniform(0, 1), rng.uniform(0.1, 1), rng.uniform(0.02, 0.09), rng.uniform(0, late))
            for s in sides]


def pulses(pitch, rng, push, rough):
    """Air that the vocal cords let through, for a pitch in Hz at every sample. No two openings are quite alike."""
    n = len(pitch)
    turns = np.cumsum(pitch) / RATE + rng.uniform()
    whole = turns.astype(int)
    x = turns - whole
    cycles = whole[-1] + 2
    wobble = rng.standard_normal(cycles)
    size = 1 + 0.07 * wobble + rough * 0.16 * np.where(np.arange(cycles) % 2, 1, -1) * np.clip(ndimage.gaussian_filter1d(rng.standard_normal(cycles), 4) * 3, 0, 1.5)
    opening = np.clip(0.72 - 0.26 * push + 0.03 * rng.standard_normal(cycles), 0.35, 0.85)[whole]
    back = 0.045 - 0.036 * push
    y = x / opening
    return np.where(x < opening, 2 * y - 3 * y ** 2, -np.exp(-(x - opening) / back)) * size[whole][:n], np.where(x < opening, 1.0, 0.35)


def speak(marks, man, rng, push=0.5):
    """One man says something. `marks` are (seconds, vowel, semitones above his talking pitch, loudness 0 to 1, breath 0 to 1); all glide from one to the next.
    `push` is how hard he presses: 0 mumbles, 1 shouts."""
    at = np.array([m[0] for m in marks]) + 0.03
    seconds = at[-1] + 0.07
    n = count(seconds)
    rows = n // HOP + 1
    t = np.arange(rows) * HOP / RATE

    def curve(values, soft):
        return ndimage.gaussian_filter1d(np.interp(t, at, values, left=values[0], right=values[-1]), soft * RATE / HOP, mode="nearest")

    semis = curve([m[2] for m in marks], 0.022) + 0.22 * drift(rows, rng, 0.16, seconds) + 0.05 * drift(rows, rng, 0.05, seconds)
    loud = curve([m[3] if 0 < i < len(marks) - 1 else 0 for i, m in enumerate(marks)], 0.009) * (1 + 0.08 * drift(rows, rng, 0.09, seconds))
    breath = np.clip(curve([m[4] for m in marks], 0.012), 0, 1)
    throat = np.array([VOWELS[m[1]] for m in marks])
    ladder = [curve(throat[:, k], 0.024) * man.size * (1 + 0.012 * drift(rows, rng, 0.14, seconds)) for k in range(5)]
    ladder[0] = np.maximum(ladder[0] * (1 + 0.14 * push), man.pitch * 2 ** (semis / 12) * 1.02)
    mouth = curve(throat[:, 5], 0.018)

    f = BINS[None, :]
    shape = np.exp(0.0498 * (np.minimum(BINS / man.size, 4600) / 500) ** 2) * np.ones((rows, 1), complex)   # what the resonances above the fifth add
    for k, wide in enumerate((90, 110, 150, 210, 300)):
        c = ladder[k][:, None]
        shape *= c ** 2 / (c ** 2 - f ** 2 + 1j * f * wide * (1 + 0.5 * push))
    shape *= (loud * mouth)[:, None]
    dull = 1 / (1 + 1j * f / (600 + 5200 * push * np.clip(loud, 0.2, 1))[:, None]) * (1 + push * (f / 1500) ** 2 / (1 + (f / 1500) ** 2))

    fine = np.arange(n) / HOP
    pitch = man.pitch * 2 ** (np.interp(fine, np.arange(rows), semis) / 12)
    pitch *= 1 + 0.011 * low(rng.standard_normal(n), 130, 1) * np.sqrt(RATE / 130 / np.pi)
    voice, gate = pulses(np.clip(pitch, 50, 700), rng, push, man.rough * push)
    air = high(rng.standard_normal(n), 350, 1) * gate
    b = np.interp(fine, np.arange(rows), breath)
    return mould(voice * (1 - b), shape * dull) + mould(air * (man.airy + b) * 0.16, shape / (1 + 1j * f / 3500))


# ---- what they call ----

def hey(rng, top, long):
    """hey!"""
    return [(0, "e", top - 5, 0.3, 1), (0.05, "e", top - 3, 0.6, 0.6), (0.1, "e", top, 1, 0.05), (0.1 + long * 0.45, "e", top - 0.8, 0.95, 0.05),
            (0.1 + long * 0.8, "i", top - 4, 0.55, 0.12), (0.1 + long, "i", top - 8, 0, 0.5)]


def yaha(rng, top, long):
    """ya-ha!"""
    return [(0, "i", top - 6, 0.2, 0.1), (0.06, "i", top - 5, 0.6, 0.05), (0.14, "a", top - 4, 0.85, 0.05), (0.21, "a", top - 4.5, 0.6, 0.2), (0.26, "a", top - 4, 0.4, 0.9),
            (0.32, "a", top - 0.5, 0.95, 0.1), (0.38, "a", top, 1, 0.05), (0.32 + long * 0.6, "a", top - 2, 0.8, 0.08), (0.32 + long, "@", top - 8, 0, 0.5)]


def yeah(rng, top, long):
    """yeah!"""
    return [(0, "i", top - 5, 0.2, 0.2), (0.05, "i", top - 3, 0.6, 0.05), (0.13, "A", top, 1, 0.04), (0.13 + long * 0.5, "A", top - 1.5, 0.95, 0.05),
            (0.13 + long * 0.8, "@", top - 5, 0.6, 0.1), (0.13 + long, "@", top - 9, 0, 0.5)]


def aah(rng, top, long):
    """A long open shout."""
    return [(0, "@", top - 5, 0.2, 0.7), (0.07, "a", top - 2, 0.75, 0.15), (0.2, "a", top, 1, 0.05), (0.1 + long * 0.6, "a", top - 1, 0.85, 0.08), (0.1 + long, "o", top - 7, 0, 0.4)]


def whoop(rng, top, long):
    """woo-hoo, up into the head voice."""
    return [(0, "u", top - 3, 0.3, 0.3), (0.08, "u", top, 0.8, 0.1), (0.08 + long * 0.4, "u", top + rng.uniform(4, 7), 1, 0.08), (0.08 + long * 0.7, "o", top + 3, 0.8, 0.1),
            (0.08 + long, "u", top - 3, 0, 0.3)]


def shout(kind, man, rng, highest=300, long=None, push=0.9):
    """One call of a happy or angry man, as high as his voice allows."""
    top = 12 * np.log2(min(rng.uniform(0.8, 1) * highest, man.pitch * rng.uniform(1.65, 2.1)) / man.pitch)
    return speak(kind(rng, top, long or rng.uniform(0.35, 0.75)), man, rng, push if kind is not whoop else 0.35)


def mumble(syllables, rng, open_=0.3, pace=0.2, start=0.0):
    """Talk without words: syllables that begin with a closed mouth, a breath or nothing, and slowly sink in pitch."""
    marks, t, tune = [(0, "m", start, 0, 0.1)], 0.04, start + rng.uniform(0, 2)
    for i in range(syllables):
        long = pace * rng.uniform(0.6, 1.5) * (1.5 if i == syllables - 1 else 1)
        vowel = rng.choice(list("aAeo@") if rng.uniform() < open_ else list("@@uoo"))
        accent = rng.choice([0, 0, 1]) * rng.uniform(1.5, 4)
        begin = rng.choice(["m", "h", "stop", "none"], p=[0.4, 0.15, 0.25, 0.2])
        if begin == "m":
            marks.append((t, "m", tune, 0.7, 0.05))
        elif begin == "h":
            marks.append((t, vowel, tune, 0.35, 0.8))
        elif begin == "stop":
            marks += [(t - 0.012, "m", tune, 0.05, 0.2), (t + 0.018, "@", tune, 0.08, 0.6)]
        marks.append((t + long * 0.4, vowel, tune + accent, rng.uniform(0.7, 1), 0.05))
        marks.append((t + long * 0.8, vowel, tune + accent * 0.4, rng.uniform(0.5, 0.8), 0.08))
        t += long
        tune -= rng.uniform(0.1, 0.9)
    marks.append((t + 0.08, "@", tune - 2, 0, 0.4))
    return marks


# ---- hands, feet and staffs ----

def clap(rng, hands):
    """Two hands; `hands` is the pitch of the hollow between them."""
    x = noise(0.07, rng) * decay(0.07, rng.uniform(0.03, 0.055), 0.0008)
    x = band(x, hands * 0.6, hands * 1.7, 1) + 0.5 * low(x, 500)
    return fade(x + 0.5 * np.roll(x, count(rng.uniform(0.002, 0.006))), 0.0005, 0.02)


def clapping(seconds, people, rng, begin, end):
    """People who clap, each in his own time, from about `begin` to about `end`. Stereo."""
    out = np.zeros((count(seconds), 2))
    for _ in range(people):
        side, hands, step, gain = rng.uniform(-1, 1), rng.uniform(650, 1500), rng.uniform(0.19, 0.29), rng.uniform(0.3, 1)
        mine = [clap(rng, hands * rng.uniform(0.95, 1.05)) for _ in range(4)]
        t, stop = begin + rng.uniform(0, 0.5), end - abs(rng.normal(0, 0.8))
        while t < stop:
            kit.put(out, aside(mine[rng.integers(4)], side), t, gain * rng.uniform(0.6, 1) * min(1, (stop - t) / 0.8 + 0.25))
            t += step * rng.normal(1, 0.07)
    return out


def staff(rng, weight=1.0):
    """The end of a wooden staff, or a heel, on sandy ground."""
    f = rng.uniform(150, 260)
    wood = kit.blow(kit.modal(f * np.array([1, 2.3, 3.9, 5.6]), [1, 0.5, 0.25, 0.1], [0.09, 0.06, 0.04, 0.03], 0.25, rng), 0.0025)
    ground = kit.modal([rng.uniform(62, 95)], [1.6 * weight], [0.16], 0.25)
    grit = band(noise(0.25, rng), 300, 1800, 1) * decay(0.25, 0.07, 0.003) * 0.25
    return fade(wood * 0.6 + kit.blow(ground, 0.004) + grit, 0.002, 0.05)


# ---- crowds ----

def stand(stage, x, man, at, gain=1.0, dull=6500, ring=False):
    """Puts a man's voice where he stands: farther is duller and softer."""
    x = aside(low(x, dull * (1 - 0.6 * man.far), 1), man.side)
    (drop if ring else kit.put)(stage, x, at, gain * (1 - 0.55 * man.far))


def soften(x, cut=-4):
    """Takes the edge off where many voices together would hurt."""
    return high(kit.bell(x, 3100, cut, 0.8), 70)


def outside(x, seconds, seed, wet=0.45, t60=0.7):
    """Walls, blocks and sand some way around, then the end of the take."""
    x = kit.ring_in(x, kit.room(t60, dice(seed), bright=3500, early=9, first=0.017), wet)[:count(seconds)]
    return fade(x, 0.004, 0.25)


def cheer():
    """A dozen glad workers. Every take has another mixture of calls."""
    plans = [((hey, hey, yeah), 1.6, 3), ((yaha, yaha, hey), 1.9, 0), ((yeah, aah, hey, whoop), 2.0, 5), ((hey, aah), 1.45, 0), ((yaha, yeah, whoop, aah), 2.15, 6),
             ((hey, yaha, whoop), 1.75, 4), ((aah, yeah, hey), 1.5, 0), ((whoop, hey, yaha, yeah), 2.2, 7)]
    takes = []
    for i, (calls, seconds, hands) in enumerate(plans):
        rng = dice(100 + i)
        stage = np.zeros((count(seconds + 0.5), 2))
        men = crew(13, rng, 0.25)
        for k, man in enumerate(men):
            kind = calls[0] if k < 6 else calls[rng.integers(len(calls))]
            x = shout(kind, man, rng, long=rng.uniform(0.35, 0.6))
            stand(stage, x, man, man.late, rng.uniform(0.6, 1))
            again = man.late + len(x) / RATE + rng.uniform(0.02, 0.2)
            if k % 3 == 0 and again + 0.5 < seconds - 0.2:
                stand(stage, shout(calls[-1], man, rng, 260, 0.35, 0.7), man, again, 0.5)
        stage = stage / np.abs(stage).max()
        if hands:
            stage += clapping(seconds + 0.5, hands, rng, 0.3, seconds - 0.25) * 0.3
        takes.append(kit.level(outside(soften(stage), seconds, 150 + i), -27))
    kit.save("cheer", takes)


def cheer_big():
    """The whole site: a first shout together, a roar that rolls on, hands."""
    takes = []
    for i, seconds in enumerate((5.0, 5.6, 5.3)):
        rng = dice(200 + i)
        stage = np.zeros((count(seconds + 0.5), 2))
        for man in crew(20, rng, 0.25):
            t, first = man.late, True
            while t < seconds - 1.5 - rng.uniform(0, 1.2):
                kind = [hey, yaha, yeah][i] if first else [hey, yaha, yeah, aah, aah, whoop][rng.integers(6)]
                tired = 1 - 0.55 * t / seconds
                x = shout(kind, man, rng, 330 if first else 290, rng.uniform(0.45, 0.75) if first else rng.uniform(0.4, 1.0), 0.95 * (0.6 + 0.4 * tired))
                stand(stage, x, man, t, rng.uniform(0.6, 1) * tired)
                t += len(x) / RATE + rng.exponential(0.25)
                first = False
        stage /= np.abs(stage).max()
        t = np.arange(len(stage)) / RATE
        swell = np.interp(t, [0, 0.15, 0.7, seconds * 0.55, seconds], [0, 0.4, 1, 0.8, 0])[:, None]
        sung = [(rng.uniform(0, 0.4) + k * 0.5, rng.uniform(50, 62), 80, 0.9) for k in range(int(seconds * 2) - 2) for _ in range(3)]
        bends = [(k * 0.05, "bend", float(np.clip(1.6 * np.sin(k * 0.21 + i) + rng.normal(0, 0.3), -2, 2))) for k in range(int(seconds * 20))]
        choir = kit.play(sung, 52, font=kit.FLUID, seconds=seconds + 0.5, controls=bends)
        stage += choir / np.abs(choir).max() * swell * 0.16
        hands = clapping(seconds + 0.5, 16, rng, 0.45, seconds - 0.4)
        many = kit.play([(0, 58 + 3 * i, 100, seconds)], 126, font=kit.FLUID, seconds=seconds + 0.5)
        stage += hands * 0.22 + low(many / np.abs(many).max(), 2600, 1) * swell * 0.22
        takes.append(kit.level(outside(soften(stage, -6), seconds, 250 + i, 0.5, 0.9), -20))
    kit.save("cheer_big", takes)


def gasp():
    """Several men draw breath at once; every other take ends in a small oh."""
    takes = []
    for i, seconds in enumerate((0.62, 0.8, 0.55, 0.88, 0.66, 0.84, 0.58)):
        rng = dice(300 + i)
        x = np.zeros(count(seconds + 0.3))
        for man in crew(8, rng, 0.09):
            long, vowel = rng.uniform(0.24, 0.36), rng.choice(["@", "a", "A"])
            marks = [(0, "u", 2, 0, 0.95), (long * 0.35, "@", 4, 0.35, 0.93), (long * 0.85, vowel, 8, 1, rng.uniform(0.86, 0.95)), (long, vowel, 9, 0.35, 0.97), (long + 0.04, vowel, 9, 0, 1)]
            kit.put(x, low(speak(marks, man, rng, 0.25), 3000, 1), man.late, rng.uniform(0.5, 1))
            if i % 2 and man.side > 0.2:
                oh = [(0, "o", 5, 0, 0.7), (0.05, "o", 6, 0.7, 0.3), (0.13, "o", 4, 0.6, 0.25), (0.26, "u", 0, 0, 0.6)]
                kit.put(x, low(speak(oh, man, rng, 0.15), 2200, 1), man.late + long + 0.05, 0.22)
        x = kit.ring_in(x, kit.room(0.35, dice(350 + i), 3500), 0.3).mean(axis=1)[:count(seconds)]
        takes.append(kit.level(fade(soften(x, -4), 0.01, 0.15), -33))
    kit.save("gasp", takes)


def grumble():
    """They mutter into their beards, and somebody groans."""
    takes = []
    for i, seconds in enumerate((1.5, 1.9, 1.35, 2.15, 1.75, 1.6, 2.05, 1.45)):
        rng = dice(400 + i)
        stage = np.zeros((count(seconds + 0.5), 2))
        men = crew(11, rng, 0.45)
        for k, man in enumerate(men):
            man.pitch *= 0.88
            if k < 2:
                top, long = rng.uniform(2, 5), rng.uniform(0.5, 0.8)
                marks = [(0, "m", top - 1, 0, 0.2), (0.08, "m", top, 0.6, 0.1), (0.2, ["o", "@"][k], top + 1, 0.9, 0.12), (long * 0.7, "u", top - 3, 0.7, 0.15), (long, "m", top - 6, 0, 0.5)]
            else:
                room_for = (seconds - man.late - 0.35) / 0.21
                marks = mumble(int(np.clip(rng.uniform(0.6, 1) * room_for, 2, 8)), rng, 0.25, 0.2, rng.uniform(-1, 2))
            stand(stage, speak(marks, man, rng, rng.uniform(0.25, 0.5)), man, man.late * (0.4 if k < 2 else 1), rng.uniform(0.5, 1), 4200)
        takes.append(kit.level(outside(kit.shelf(soften(stage), 150, -4, above=False), seconds, 450 + i, 0.35, 0.5), -31))
    kit.save("grumble", takes)


def protest():
    """The crowd on strike: hey, ya-ho, with fists and staffs on the ground, none of them quite together."""
    rng, bars, beat = dice(500), 6, 0.61
    seconds = bars * 4 * beat
    voices, sticks = np.zeros((count(seconds), 2)), np.zeros((count(seconds), 2))
    beats = np.arange(bars * 4) * beat + 0.022 * drift(bars * 4, rng, 4 * beat, seconds)
    for man in crew(15, rng, 0.07):
        lag, keen = rng.normal(0.01, 0.03), rng.uniform(0.7, 0.98)
        for bar in range(bars):
            if rng.uniform() < keen:
                top = 12 * np.log2(rng.uniform(0.85, 1) * min(290, man.pitch * 1.9) / man.pitch) - (1.5 if bar % 2 else 0)
                x = speak(hey(rng, top, rng.uniform(0.28, 0.42)), man, rng, 0.85)
                stand(voices, x, man, beats[bar * 4] + lag + rng.normal(0, 0.028) - 0.07, rng.uniform(0.8, 1.3), ring=True)
                long = rng.uniform(0.35, 0.6)
                yaho = [(0, "i", top - 5, 0.2, 0.1), (0.05, "i", top - 4, 0.6, 0.05), (0.14, "a", top - 2, 0.9, 0.05), (beat - 0.14, "a", top - 3.5, 0.55, 0.12), (beat - 0.05, "o", top - 3, 0.25, 0.95),
                        (beat + 0.03, "o", top - 1, 1, 0.08), (beat + long * 0.5, "o", top - 2, 0.9, 0.06), (beat + long, "u", top - 7, 0, 0.5)]
                stand(voices, speak(yaho, man, rng, 0.85), man, beats[bar * 4 + 1] + lag + rng.normal(0, 0.028) - 0.05, rng.uniform(0.6, 1), ring=True)
            elif rng.uniform() < 0.9:
                x = shout([yeah, aah, hey][rng.integers(3)], man, rng, 270)
                stand(voices, x, man, beats[bar * 4] + rng.uniform(0.3, 1.9), 0.55, ring=True)
        for k, t in enumerate(beats):
            if rng.uniform() < [0.95, 0.55, 0.9, 0.75][k % 4]:
                hit = aside(low(staff(rng, rng.uniform(0.6, 1.3)), 2200, 1), man.side)
                drop(sticks, hit, t + lag * 0.7 + rng.normal(0, 0.02), [1, 0.5, 0.8, 0.65][k % 4] * rng.uniform(0.5, 1) * (1 - 0.4 * man.far))
    for k in range(26):
        man = crew(1, rng)[0]
        man.side, man.far = rng.uniform(-1, 1), 1
        stand(voices, speak(mumble(6, rng, 0.6, 0.19, 4), man, rng, 0.6), man, rng.uniform(0, seconds), 1.6, 4000, True)
    x = voices / voices.std() + 0.75 * sticks / sticks.std()
    x = ring_round(np.concatenate([x, x]), kit.room(0.8, dice(550), 3500, early=9, first=0.017), 0.45)
    kit.save_loop("protest", kit.level(soften(x)[len(voices):], -24))


def effort():
    """One man and a heavy block: hup, a grunt with a shut mouth, or breath let go."""
    takes = []
    for i in range(14):
        rng = dice(600 + i)
        man = crew(1, rng)[0]
        man.pitch, long, top = [104, 128, 96, 142, 118, 88, 134, 110, 122, 92, 138, 100, 114, 126][i], rng.uniform(0.13, 0.22), rng.uniform(2, 5)
        if i % 3 == 0:
            marks = [(0, "@", top - 3, 0.2, 1), (0.045, "@", top - 1, 0.7, 0.7), (0.085, "@", top, 1, 0.12), (0.17, "@", top - 1, 0.8, 0.12), (0.2, "u", top - 2, 0.03, 0.5), (0.24, "@", top - 2, 0.18, 1), (0.31, "@", 0, 0, 1)]
        elif i % 3 == 1:
            marks = [(0, "m", top - 2, 0, 0.2), (0.03, "@", top, 0.9, 0.1), (long * 0.6, "m", top + 1, 0.9, 0.15), (long, "m", top - 2, 0.3, 0.5), (long + 0.09, "@", top - 4, 0.12, 1), (long + 0.16, "@", 0, 0, 1)]
        else:
            marks = [(0, "@", top, 0, 0.6), (0.03, "a", top, 0.7, 0.45), (0.1, "@", top - 1, 1, 0.55), (long, "@", top - 5, 0.4, 0.85), (long + 0.12, "u", 0, 0, 1)]
        x = low(speak(marks, man, rng, 0.45), 2600, 1)
        takes.append(kit.level(fade(soften(x, -4), 0.003, 0.05), -38))
    kit.save("effort", takes)


# ---- air ----

def wind(seconds, rng, homes, floor=0.35, bright=0.0, gust=9.0, storm=0.24):
    """Air that moves: a few broad resonances that wander about their `homes` (Hz), and gusts that reach one ear after the other. Stereo."""
    hop, n = 1024, count(seconds)
    rows = n // hop
    f, both = BINS[None, :], round_noise(seconds, rng, -3)
    swell = np.exp(storm * drift(rows, rng, gust, seconds) + 0.1 * drift(rows, rng, 2.2, seconds))
    walks = [drift(rows, rng, 5.0, seconds) for _ in homes]
    out = []
    for c in range(2):
        s = np.roll(swell, c * int(0.35 * RATE / hop))
        shape = floor / (1 + (f / 260) ** 2)
        for home, walk in zip(homes, walks):
            centre = home * 2 ** (0.32 * walk + 0.12 * drift(rows, rng, 3.0, seconds) + 0.35 * np.log2(s))[:, None]
            strength = np.exp(0.4 * drift(rows, rng, 4.0, seconds))[:, None]
            shape = shape + strength * (300 / home) ** 0.5 / (1 + ((f - centre) / (centre * 0.3)) ** 2) ** 1.0
        shape = shape * s[:, None] + bright * s[:, None] ** 2 * (f / 5000) / (1 + (f / 6000) ** 4)
        x = 0.65 * both + 0.76 * round_noise(seconds, rng, -3)
        out.append(mould(x, shape, hop))
    out = np.stack(out, axis=1)
    return high(np.concatenate([out, out]), 45)[len(out):] / out.std()


def far_away(x, seed, t60=1.6, bright=2200):
    """Mono far off in open country: hardly any straight sound, a dark long answer. Stereo."""
    return fade(kit.ring_in(low(x, bright, 1), kit.room(t60, dice(seed), bright, early=5, first=0.03), 1.0), 0.005, 0.3)


def coo(rng, notes):
    """A bird with a hollow voice. `notes` are (seconds, length, Hz at the start, Hz at the end)."""
    out = np.zeros(count(notes[-1][0] + notes[-1][1] + 0.05))
    for at, long, f0, f1 in notes:
        n = count(long)
        u = np.linspace(0, 1, n)
        f = f0 + (f1 - f0) * u + 14 * np.sin(np.pi * u) + 3 * ndimage.gaussian_filter1d(rng.standard_normal(n), 400) * 20
        p = 2 * np.pi * np.cumsum(f) / RATE
        shape = np.sin(np.pi * u ** 0.7) ** 1.3
        x = (np.sin(p) + 0.12 * np.sin(2 * p) + 0.05 * np.sin(3 * p) + 0.1 * band(rng.standard_normal(n), f0 * 0.8, f0 * 1.3)) * shape
        kit.put(out, x, at, rng.uniform(0.75, 1))
    return out


def hoopoe(rng):
    """oop-oop-oop"""
    f, step = rng.uniform(500, 545), rng.uniform(0.2, 0.23)
    return coo(rng, [(k * step * rng.uniform(0.98, 1.02), 0.13, f, f * 0.97) for k in range(int(rng.integers(3, 5)))])


def dove(rng):
    """The laughing dove of the Nile: five soft notes that rise and fall."""
    f = rng.uniform(560, 620)
    return coo(rng, [(0, 0.12, f * 0.92, f * 0.95), (0.2, 0.11, f, f), (0.36, 0.13, f * 1.1, f * 1.06), (0.56, 0.12, f, f * 0.96), (0.76, 0.2, f * 0.92, f * 0.86)])


def air_day():
    """Warm wind over sand; three times a bird, so far away that it may be missed."""
    rng, seconds = dice(700), even(36)
    x = wind(seconds, rng, (170, 330, 610, 1050), bright=0.05)
    x = x / x.std()
    for at, bird, side, gain in ((6.3, hoopoe, -0.6, 0.55), (17.9, dove, 0.7, 0.4), (20.4, dove, 0.7, 0.28), (29.2, hoopoe, -0.3, 0.32)):
        b = far_away(bird(rng), 710 + int(at))
        drop(x, b * np.array([1 - side * 0.4, 1 + side * 0.4]), at, gain * 5 / np.abs(b).max())
    kit.save_loop("air_day", kit.level(x, -40), rate="96k")


def cricket(seconds, rng, f):
    """One cricket for a whole ring: chirps of three to five soft pulses, with rests."""
    out, t = np.zeros(count(seconds)), rng.uniform(0, 0.5)
    rate, step, per = rng.uniform(21, 28), rng.uniform(0.42, 0.75), int(rng.integers(3, 6))
    rests = drift(200, rng, 5.0, seconds)
    while t < seconds:
        awake = np.clip(rests[int(t / seconds * 200) % 200] + 0.4, 0, 1)
        if awake > 0.05:
            for k in range(per):
                u = clock(0.8 / rate)
                pulse = np.sin(2 * np.pi * f * u * (1 - 0.35 * u) + rng.uniform(0, 6)) * np.sin(np.pi * u / u[-1]) ** 2
                drop(out, pulse, t + k / rate * rng.normal(1, 0.01), awake * (0.55 + 0.45 * k / per) * rng.uniform(0.8, 1))
        t += step * rng.normal(1, 0.06)
    return out


def frog(rng, f=430):
    """A low, wet croak: quick pulses in a throat."""
    long, rate = rng.uniform(0.28, 0.42), rng.uniform(34, 42)
    out, answer = np.zeros(count(long + 0.15)), kit.modal([f, f * 2.1, f * 3.3], [1, 0.5, 0.12], [0.045, 0.03, 0.02], 0.08)
    for k in range(int(long * rate)):
        u = k / (long * rate)
        kit.put(out, kit.blow(answer, 0.0012), k / rate + rng.normal(0, 0.0008), np.sin(np.pi * (0.1 + 0.85 * u)) * rng.uniform(0.8, 1))
    return out


def air_night():
    """Cool, nearly still air, some crickets out of step, and a frog at the water."""
    rng, seconds = dice(800), even(36)
    x = wind(seconds, rng, (130, 260, 480), 0.6, 0.02, 12, 0.14)
    x = x / x.std()
    song = np.zeros_like(x)
    for side, f in zip(rng.permutation(np.linspace(-1, 1, 7)), np.linspace(2600, 3350, 7)):
        song += aside(cricket(len(x) / RATE, rng, f * rng.uniform(0.98, 1.02)), side) * rng.uniform(0.3, 1)
    song = ring_round(song, kit.room(1.1, dice(820), 4500, early=6, first=0.02), 0.8)
    x += 0.32 * low(song, 3200, 1) / song.std()
    for at, f, side, gain in ((4.1, 430, 0.5, 0.5), (5.0, 430, 0.5, 0.4), (15.7, 360, -0.7, 0.6), (24.9, 430, 0.5, 0.35), (26.2, 360, -0.7, 0.65), (27.0, 360, -0.7, 0.45)):
        b = far_away(frog(rng, f), 830 + int(at), 0.9, 1800)
        drop(x, b * np.array([1 - side * 0.5, 1 + side * 0.5]), at, gain * 5 / np.abs(b).max())
    kit.save_loop("air_night", kit.level(x, -40), rate="96k")


def bubbles(seconds, rng, busy, per_second=30, lo=300, hi=1500):
    """Air caught under water: hundreds of small round notes that rise as they come up. `busy` (a ring) says how many and how loud. Stereo."""
    out = np.zeros((count(seconds), 2))
    weight = np.maximum(busy, 0.02)
    places = rng.choice(len(busy), int(per_second * seconds), p=weight / weight.sum())
    for k in places:
        f = lo * (hi / lo) ** rng.beta(1.3, 1.6)
        long = rng.uniform(0.6, 1.6) * 28 / f + 0.012
        t = clock(long)
        x = np.sin(2 * np.pi * f * t * (1 + rng.uniform(0.1, 0.9) * t / long * 0.35)) * np.minimum(1, t / 0.003) * 10 ** (-2.6 * t / long)
        side = np.clip(rng.normal(0, 0.55), -1, 1)
        drop(out, aside(fade(x, 0, 0.004), side), (k + rng.uniform()) / len(busy) * seconds, rng.lognormal(0, 0.7) * (300 / f) ** 0.4 * weight[k] ** 0.5)
    return out


def river():
    """Small waves lap at the reeds, one after the other, and the water between them talks to itself."""
    rng, seconds = dice(900), even(28)
    hop, rows = 1024, count(seconds) // 1024
    f, t = BINS[None, :], np.arange(rows) * hop / RATE
    laps, at = np.zeros(rows), 0.4
    while at < seconds - 0.8:
        since = (t - at) % seconds
        laps = np.maximum(laps, rng.uniform(0.45, 1) * np.minimum(1, since / rng.uniform(0.2, 0.4)) * np.exp(-since / rng.uniform(0.4, 0.8)))
        at += rng.uniform(1.0, 2.7)
    out, both = [], round_noise(seconds, rng, -4)
    for c in range(2):
        mine = np.roll(laps, c * 6)
        edge = (260 + 650 * mine * np.exp(0.2 * drift(rows, rng, 1.5, seconds)))[:, None]
        shape = (0.35 + 0.1 * drift(rows, rng, 6, seconds)[:, None] + mine[:, None]) / (1 + (f / edge) ** 2) * (f / (f + 90))
        x = 0.6 * both + 0.8 * round_noise(seconds, rng, -4)
        reeds = np.exp(0.5 * drift(rows, rng, 3.5, seconds))[:, None] * 0.05 / (1 + ((f - 1700) / 700) ** 2)
        out.append(mould(x, shape + reeds, hop))
    x = np.stack(out, axis=1)
    x = x / x.std()
    water = bubbles(len(x) / RATE, rng, 0.12 + laps, 34)
    x += 0.75 * water / water.std()
    kit.save_loop("river", kit.level(ring_round(x, kit.room(0.5, dice(950), 3500), 0.25), -41), rate="96k")


def sea():
    """Slow waves come into a harbour: each swells, breaks softly along the quay and draws back; a hull nudges its fenders."""
    rng, seconds = dice(1000), even(38)
    hop, rows = 1024, count(seconds) // 1024
    f, t = BINS[None, :], np.arange(rows) * hop / RATE
    waves, laps, breaks = np.zeros((2, rows)), np.zeros(rows), []
    for at, size, across in ((2.0, 0.8, 1), (9.3, 1.0, -1), (15.1, 0.6, 1), (22.6, 0.95, 1), (31.4, 0.75, -1)):
        for c in range(2):
            since = (t - at - (0.45 * across * (1 if c else -1)) + 3.2) % seconds - 3.2
            waves[c] += size * np.where(since < 0, np.exp(-(since / 1.5) ** 2), np.exp(-since / 2.2))
        since = (t - at) % seconds
        laps += size * np.minimum(1, since / 0.6) * np.exp(-since / 1.8)
        breaks.append((at, size))
    both, out = round_noise(seconds, rng, -3), []
    for c in range(2):
        w = waves[c] * np.exp(0.12 * drift(rows, rng, 0.7, seconds))
        edge = (170 + 750 * w ** 1.5)[:, None]
        foam = (w ** 2)[:, None] * 0.12 / (1 + ((f - 1500) / 1100) ** 2)
        shape = (0.4 + w)[:, None] / (1 + (f / edge) ** 2) * (f / (f + 60)) + foam
        x = 0.6 * both + 0.8 * round_noise(seconds, rng, -3)
        out.append(mould(x, shape, hop))
    x = np.stack(out, axis=1)
    x = x / x.std()
    shore = kit.play([(k * 3.1, 48 + k % 5, 70, 4.5) for k in range(13)], 122, font=kit.FLUID, seconds=48)
    shore = low(shore, 1300, 1)
    ring = np.zeros_like(x)
    drop(ring, shore[count(2):count(2) + len(x)] * fade(np.ones(len(x)), 3, 3)[:, None], 0.0)
    x += 0.3 * ring / ring.std() * (0.3 + np.interp(np.arange(len(x)) / RATE, t, waves.mean(axis=0)))[:, None]
    water = bubbles(len(x) / RATE, rng, 0.06 + laps, 22, 260, 1100)
    x += 0.35 * water / water.std()
    for at, size in breaks:
        for k in range(int(rng.integers(1, 3))):
            g = rng.uniform(85, 120)
            hull = kit.blow(kit.modal([g, g * 2.2, g * 3.7], [1, 0.4, 0.15], [0.3, 0.16, 0.08], 0.5, rng), 0.006)
            drop(x, aside(hull, -0.45), at + rng.uniform(1.0, 1.6) + k * rng.uniform(0.7, 1.1), size * rng.uniform(0.25, 0.5))
    kit.save_loop("sea", kit.level(ring_round(x, kit.room(0.9, dice(1050), 3000), 0.25), -39), rate="96k")


def goat(rng):
    """meh-eh-eh, far away."""
    man = Man(rng.uniform(250, 300), 1.25, 0, 0, 0.6, 0.06, 0)
    long = rng.uniform(0.5, 0.75)
    x = speak([(0, "m", 0, 0, 0.1), (0.07, "m", 1, 0.5, 0.05), (0.13, "A", 2, 1, 0.05), (long * 0.7, "A", 1, 0.9, 0.05), (long, "e", -2, 0, 0.2)], man, rng, 0.6)
    t = np.arange(len(x)) / RATE
    return x * (0.6 + 0.4 * np.sin(2 * np.pi * (9 * t - 1.5 * t ** 2)))


def town():
    """A market on the other side of the walls: people talk and call, somebody hammers a pot, a goat has an opinion."""
    rng, seconds = dice(1100), even(34)
    crowd = np.zeros((count(seconds), 2))
    for man in crew(12, rng):
        if rng.uniform() < 0.4:
            man.pitch, man.size = rng.uniform(185, 235), rng.uniform(1.12, 1.2)
        t = rng.uniform(0, 2)
        while t < seconds - 0.5:
            x = speak(mumble(int(rng.integers(3, 9)), rng, 0.6, 0.18, rng.uniform(0, 3)), man, rng, rng.uniform(0.4, 0.75))
            stand(crowd, x, man, t, rng.uniform(0.5, 1), 1900, True)
            t += len(x) / RATE + rng.exponential(1.1)
    for _ in range(5):
        man = crew(1, rng)[0]
        stand(crowd, shout([aah, yaha, hey][rng.integers(3)], man, rng, 250, None, 0.7), man, rng.uniform(0, seconds), 0.7, 1700, True)
    crowd /= crowd.std()
    pot = kit.blow(kit.modal([540, 905, 1370, 1910], [1, 0.6, 0.4, 0.2], [0.13, 0.1, 0.07, 0.05], 0.25), 0.0008)
    for start, blows in ((5.2, 5), (13.8, 4), (25.1, 6)):
        t = start
        for _ in range(blows):
            drop(crowd, aside(pot, 0.55), t, rng.uniform(1.8, 3))
            t += rng.uniform(0.34, 0.46)
    for t, side in ((10.6, -0.7), (29.7, -0.5)):
        g = goat(rng)
        drop(crowd, aside(low(g, 1600), side), t, 3.2 / np.abs(g).max())
    crowd = ring_round(crowd, kit.room(1.5, dice(1150), 1900, early=6, first=0.03), 0.85)
    x = wind(seconds, rng, (150, 290, 520), storm=0.15)
    crowd = low(high(np.concatenate([crowd, crowd]), 130), 1900, 1)[len(crowd):]
    x = 0.6 * x / x.std() + 1.1 * crowd / crowd.std()
    kit.save_loop("town", kit.level(x, -44), rate="96k")


def fire():
    """A bowl of burning oil and wood: the flame flutters, small things crack, seldom a bigger one."""
    rng, seconds = dice(1200), 20
    n = count(seconds)

    def lively(slow, amount):
        return np.interp(np.arange(n) / n * 4000, np.arange(4001), np.append(d := np.exp(amount * drift(4000, rng, slow, seconds)), d[0]))

    flame = round_noise(seconds, rng, -5, 45, 260) * lively(0.11, 0.45) * lively(1.6, 0.35)
    body = round_noise(seconds, rng, -4, 160, 700) * lively(0.09, 0.5) * lively(1.6, 0.4)
    hiss = round_noise(seconds, rng, -3, 900, 2600) * lively(0.8, 0.4)
    out = 0.65 * flame + 0.45 * body + 0.07 * hiss
    cracks = np.zeros(n)
    t, mood = 0.0, np.exp(0.8 * drift(400, rng, 1.2, seconds))
    while t < seconds:
        size = min(rng.pareto(1.25) * 0.05 + 0.02, 1.0)
        long = 0.004 + 0.025 * size
        f = rng.uniform(650, 2300) * (1 - 0.45 * size)
        x = band(noise(long * 2, rng), f * 0.6, f * 1.5, 1) * decay(long * 2, long, 0.0006)
        if size > 0.35:
            x = kit.put(np.pad(x, (0, count(0.06))), kit.modal([rng.uniform(170, 300)], [0.5], [0.05], 0.06), 0)
        drop(cracks, fade(x, 0, 0.002), t, size)
        t += rng.exponential(1 / (16 * mood[int(t / seconds * 400) % 400]))
    out += 15 * low(cracks, 2600, 1)
    kit.save_loop("fire", kit.level(out, -38), rate="80k")


def creak(rng, long, slow, fast):
    """Dry timber under load: it sticks and slips, quicker and slower again, and the beam answers."""
    out, t = np.zeros(count(long + 0.2)), 0.0
    f = rng.uniform(190, 260)
    beam = kit.blow(kit.modal(f * np.array([1, 1.7, 2.9, 4.3, 6.1]), [0.7, 1, 0.8, 0.4, 0.2], [0.06, 0.05, 0.035, 0.025, 0.018], 0.1, rng), 0.0009)
    while t < long:
        u = t / long
        kit.put(out, beam, t, np.sin(np.pi * u) ** 0.8 * rng.uniform(0.45, 1))
        t += rng.normal(1, 0.09) / (slow + (fast - slow) * np.sin(np.pi * u ** 0.8))
    return out


def wheel():
    """Men walk inside the tread wheel of the crane: a step, the axle complains, the rope rubs over its drum. No two steps are alike."""
    rng, seconds = dice(1300), 11
    n = count(seconds)
    out = 0.05 * round_noise(seconds, rng, -5, 50, 500) * (1 + 0.3 * drift(n, rng, 1.5, seconds))
    steps = np.cumsum([0.5, 1.15, 1.32, 1.08, 1.41, 1.2, 1.29, 1.12, 1.24])
    for k, at in enumerate(steps):
        f = rng.uniform(105, 150)
        knock = kit.blow(kit.modal(f * np.array([1, 1.9, 3.1, 4.7]), [1, 0.6, 0.35, 0.12], [0.16, 0.1, 0.06, 0.04], 0.3, rng), 0.003)
        drop(out, knock, at, rng.uniform(0.5, 0.9))
        drop(out, knock, at + rng.uniform(0.09, 0.17), rng.uniform(0.12, 0.3))
        if k not in (2, 6):
            drop(out, creak(rng, rng.uniform(0.4, 0.85), rng.uniform(26, 38), rng.uniform(60, 105)), at + rng.uniform(0.1, 0.35), rng.uniform(0.2, 0.4))
        long = rng.uniform(0.6, 1.0)
        rub = band(noise(long, rng), 350, 1500) * np.sin(np.pi * np.linspace(0, 1, count(long))) ** 1.5
        rub *= 0.5 + 0.5 * np.clip(ndimage.gaussian_filter1d(rng.standard_normal(len(rub)), 0.006 * RATE) * 25, -1, 1)
        drop(out, rub, at + rng.uniform(0.2, 0.5), rng.uniform(0.05, 0.1))
    small = kit.room(0.3, dice(1350), 3000).mean(axis=1)
    out = ring_round(out[:, None], small[:, None], 0.3)[:, 0]
    kit.save_loop("wheel", kit.level(out, -38), rate="80k")


ALL = [protest, town, cheer_big, cheer, sea, river, air_night, air_day, grumble, fire, wheel, gasp, effort]

if __name__ == "__main__":
    wanted = [f for f in ALL if f.__name__ in sys.argv[1:]] or ALL
    with ProcessPoolExecutor(2) as workers:
        for job in [workers.submit(f) for f in wanted]:
            job.result()
