"""The hall: recorded instruments. Strings, brass and woodwinds that sing whole lines, short strokes, harp and mallets, tabla and great drums.

The recordings are in the public domain and are not part of the repository: `fetch.sh` brings them. They are measured once, so
that every tone is in tune and starts where it is heard to start.
"""
import os
import re
import subprocess
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy import ndimage, signal

from kit import RATE, band, count, db, dice, fade, high, low, noise, pan, put
from music_band import neighbour
from music_desk import awake, cached, midi

SAMPLES = Path(os.environ.get("WONDER_SAMPLES", Path.home() / ".cache/seven-wonders/samples"))
# These name their tones an octave lower than everybody else.
LOWER = {"violins", "celli", "spiccato", "horns", "trombones", "tubas"}
SHORT = {"spiccato", "harp", "glockenspiel", "marimba", "celliPizz", "violinsPizz"}


def read(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "2", "-ar", str(RATE), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, "<f4").reshape(-1, 2).astype(float)


def begin(x, share=0.06):
    """Where it is first heard."""
    a = np.abs(x).max(axis=1)
    return int(np.argmax(a > a.max() * share))


def off_by(x, pitch):
    """How far a recording is away from its name, in semitones, without its octave."""
    y = x.mean(axis=1)[count(0.12):count(1.1)]
    f = np.fft.rfftfreq(1 << 17, 1 / RATE)
    s = np.abs(np.fft.rfft(y * np.hanning(len(y)), 1 << 17))
    cents = np.arange(-60, 61, 1)
    score = [sum(np.interp(440 * 2 ** ((pitch - 69 + c / 100) / 12) * k, f, s) / k ** 0.3 for k in (1, 2, 3, 4, 6, 8)) for c in cents]
    return float(cents[int(np.argmax(ndimage.gaussian_filter1d(score, 3)))]) / 100


@lru_cache(None)
def recordings(kind):
    """All recordings of an instrument: (pitch, strength from 0 to 1, take, sound from its beginning on), equally loud at each strength."""
    out = []
    for path in sorted((SAMPLES / kind).iterdir()):
        found = re.search(r"(?:^|_)([A-G])(#|s)?(-?\d)(?=[_\-.])", path.name.replace("-p.", "_p."))
        if not found:
            continue
        pitch = midi(found[1] + ("#" if found[2] else "") + "4") + 12 * (int(found[3]) - 4) + (12 if kind in LOWER else 0)
        layer = re.search(r"_v(\d)", path.name)
        layer = int(layer[1]) if layer else 1 if path.name.endswith("-p.mp3") else 3
        x = cached(lambda: (lambda y: y[max(begin(y) - 240, 0):])(read(path)), "recording", str(path.relative_to(SAMPLES))).astype(float)
        out.append([pitch, layer, path.name, x])
    top = max(o[1] for o in out)
    tuned = []
    for pitch, layer, name, x in out:
        part = x[:count(0.35)] if kind in SHORT else x[count(0.3):count(1.5)]
        x = x / np.sqrt((part ** 2).mean() + 1e-12) * 0.1
        tuned.append((pitch + off_by(x, pitch), layer / top, name, x))
    return tuned


def nearest(kind, pitch, force, rng):
    """The recording that has to be bent least, soft ones for soft tones."""
    some = recordings(kind)
    gap = min(abs(r[0] - pitch) for r in some)
    near = [r for r in some if abs(r[0] - pitch) < gap + 0.5]
    layers = sorted({r[1] for r in near})
    want = min(layers, key=lambda v: abs(v - np.clip(force * 1.15, 0.2, 1)))
    near = [r for r in near if r[1] == want]
    return near[int(rng.integers(len(near)))]


@lru_cache(512)
def endless(kind, name, seconds):
    """A held tone made as long as needed: its steady middle is laid over itself again and again."""
    x = next(r[3] for r in recordings(kind) if r[2] == name)
    n = count(seconds)
    if n <= len(x) - count(0.35):
        return x[:n]
    a, b, over = count(min(1.0, len(x) / RATE * 0.35)), len(x) - count(0.5), count(0.35)
    b = max(b, a + over * 2)
    b = min(b, len(x))
    loop, out = x[a:b], x[:b].copy()
    up = np.sin(np.linspace(0, np.pi / 2, over))[:, None]
    while len(out) < n:
        out[-over:] = out[-over:] * up[::-1] + loop[:over] * up
        out = np.concatenate([out, loop[over:]])
    return out[:n]


def bent(x, ratio, length):
    """Plays `x` at another speed; `ratio` may be a curve."""
    place = np.cumsum(np.broadcast_to(ratio, length)) - np.broadcast_to(ratio, length)[0]
    place = place[place < len(x) - 3]
    return np.stack([ndimage.map_coordinates(x[:, c], [place], order=3, mode="nearest") for c in range(2)], axis=1)


SECTIONS = {
    # players, how far apart in cents, seconds late at most, breath of an attack, release, width
    "violins": (3, 7, 0.016, 0.07, 0.32, 0.9), "violas": (3, 7, 0.018, 0.08, 0.34, 0.8), "celli": (2, 6, 0.016, 0.07, 0.36, 0.7), "basses": (2, 4, 0.012, 0.05, 0.3, 0.3),
    "horns": (3, 5, 0.014, 0.04, 0.28, 0.6), "trombones": (2, 5, 0.012, 0.03, 0.22, 0.5), "tubas": (1, 0, 0.0, 0.03, 0.22, 0.0), "trumpet": (2, 5, 0.01, 0.03, 0.2, 0.4),
    "flute": (1, 0, 0.0, 0.03, 0.16, 0.0), "oboe": (1, 0, 0.0, 0.03, 0.14, 0.0), "clarinet": (1, 0, 0.0, 0.03, 0.14, 0.0), "bassoon": (1, 0, 0.0, 0.03, 0.14, 0.0),
    "timpaniRoll": (1, 0, 0.0, 0.05, 0.5, 0.0),
}


def sing(kind, notes, hand, seconds, players=None, swell=0.35, bite=1.0, legato=0.06, shake=None):
    """A line or chords on a section: tones that follow each other are tied, long ones swell. `notes` in beats, chords allowed.
    `bite` below 1 softens the attacks, `shake` (Hz, semitones) adds a tremble of the hand to long tones, for a solo player."""
    many, apart, late, soft, release, width = SECTIONS[kind]
    many = players or many

    def make():
        out = np.zeros((count(seconds) + count(2), 2))
        ordered = sorted(notes)
        for who in range(many):
            rng = dice([hand_seed, who, len(kind)])
            tune = 0 if many == 1 else (who / (many - 1) - 0.5) * 2 * apart / 100
            side = 0 if many == 1 else (who / (many - 1) - 0.5) * width
            for n in ordered:
                a, b = starts[n], float(hand.time.at(n.beat + n.length))
                before = min((a - float(hand.time.at(m.beat + m.length)) for m in ordered if m.beat < n.beat and abs(m.pitch - n.pitch) < 13), key=abs, default=9)
                after = any(0 <= starts[m] - b < 0.05 for m in ordered if m.beat > n.beat and abs(m.pitch - n.pitch) < 13)
                tied = abs(before) < 0.05
                a += rng.uniform(0, late) + rng.normal(0, 0.003)
                bites = [(a, n.pitch, max(b - a, 0.05), n.force, tied, after)]
                if "*" in n.mark or "," in n.mark:
                    g = 0.075
                    bites = [(a - g * 0.6, neighbour(n.pitch, 1 if "*" in n.mark else -1), g, n.force * 0.85, tied, True), (a + g * 0.4, n.pitch, max(b - a - g * 0.4, 0.05), n.force, True, after)]
                elif "%" in n.mark:
                    g = 0.085
                    bites = [(a, n.pitch, g, n.force, tied, True), (a + g, neighbour(n.pitch, 1), g, n.force * 0.9, True, True), (a + 2 * g, n.pitch, max(b - a - 2 * g, 0.05), n.force, True, after)]
                for at, pitch, length, force, was, goes in bites:
                    p0, _, name, _ = nearest(kind, pitch, force, rng)
                    ratio = 2 ** ((pitch + tune + rng.normal(0, 0.015) - p0) / 12)
                    skip = count(0.07) if was else 0
                    whole = length + (legato if goes else release)
                    m = count(whole)
                    curve = np.full(m, ratio)
                    if shake and length > 0.5:
                        t = np.arange(m) / RATE
                        curve *= 2 ** (shake[1] / 12 * np.sin(2 * np.pi * shake[0] * t + rng.uniform(0, 6)) * np.clip((t - 0.3) / 0.5, 0, 1))
                    if "/" in n.mark:
                        t = np.arange(m) / RATE
                        curve *= 2 ** (-1.6 / 12 * np.exp(-t / 0.07))
                    x = bent(endless(kind, name, round(whole * ratio * 1.03 + 0.4, 1))[skip:], curve, m)
                    t, m = np.arange(len(x)) / RATE, len(x)
                    rise = legato if was else soft * (1.6 - bite)
                    env = np.sin(np.pi / 2 * np.clip(t / max(rise, 0.004), 0, 1)) ** (1 if was else 1.3)
                    down = legato if goes else release
                    env *= np.cos(np.pi / 2 * np.clip((t - (whole - down)) / down, 0, 1)) ** (1 if goes else 1.8)
                    if length > 0.7:
                        u = np.clip(t / length, 0, 1)
                        env *= 1 - swell + swell * np.sin(np.pi * np.clip(u * 0.9 + 0.12, 0, 1)) ** 0.8 * 1.15
                    put(out, pan(x * env[:, None] if width == 0 else x * env[:, None] * 1.0, side) if x.ndim == 1 else turned(x * env[:, None], side), at, force ** 1.15 / many ** 0.6)
        return out[:count(seconds)]
    hand_seed = int(hand.rng.integers(1 << 30))
    starts = {n: hand.when(n.beat) for n in sorted(notes)}
    return awake(cached(make, "sing", kind, [(tuple(n[:4]), n.mark, round(starts[n], 5)) for n in sorted(notes)], hand_seed, seconds, many, swell, bite, legato, shake, 3))


@lru_cache(None)
def stands(name):
    """Seconds until a recorded violin tone has reached its strength; many begin softly."""
    x = next(r[3] for r in recordings("violins") if r[2] == name)
    e = np.sqrt(np.convolve((x ** 2).mean(axis=1), np.ones(1920) / 1920, "same"))
    return min(float(np.argmax(e > 0.85 * e[count(0.5):count(1.5)].mean()) / RATE), 0.5)


def bowed(notes, hand, seconds, players=3, attack=0.012, bite=0.45, apart=7, width=0.8):
    """Fiddles for quick tunes. `sing` lets a violin tone swell for a sixth of a second, too slow for a dance; here every tone gets its own bow:
    it enters where the recording already stands, with a bite that is strongest on the beat, and leaves a hair of air before the next."""
    seed, played = int(hand.rng.integers(1 << 30)), []
    for n in sorted(notes):
        at, length, f = hand.when(n.beat), float(hand.time.at(n.beat + n.length) - hand.time.at(n.beat)), hand.touch(n.force, 0.05)
        lean = 1.0 if abs(n.beat - round(n.beat)) < 0.01 else 0.45
        if "*" in n.mark or "," in n.mark:
            played += [(at - 0.045, neighbour(n.pitch, 1 if "*" in n.mark else -1), 0.06, f * 0.85, lean), (at + 0.02, n.pitch, length - 0.02, f, 0.5)]
        else:
            played.append((at, n.pitch, length, f, lean))

    def make():
        out = np.zeros((count(seconds) + count(3), 2))
        for who in range(players):
            rng, place = dice([seed, who]), 0 if players == 1 else who / (players - 1) - 0.5
            for at, pitch, length, force, lean in played:
                p0, _, name, _ = nearest("violins", pitch, force, rng)
                ratio, start = 2 ** ((pitch + place * 2 * apart / 100 + rng.normal(0, 0.015) - p0) / 12), stands(name) + rng.uniform(0, 0.05)
                m = count(length + 0.045)
                x = bent(endless("violins", name, np.ceil(((length + 0.1) * ratio + start) * 2 + 0.2) / 2)[count(start):], ratio, m)
                t, whole = np.arange(len(x)) / RATE, len(x) / RATE
                env = np.minimum(t / attack, 1) ** 0.7 * (1 + bite * lean * np.exp(-t / 0.055)) * np.cos(np.pi / 2 * np.clip((t - whole + 0.07) / 0.07, 0, 1))
                if length > 0.6:
                    env *= 0.84 + 0.24 * np.sin(np.pi * np.clip(t / length, 0, 1) ** 1.3)
                x = x * env[:, None]
                hair = band(noise(0.03, rng), 2200, 5200) * np.exp(-np.arange(count(0.03)) / RATE / 0.008)
                x[:len(hair)] += (hair / hair.std() * 0.012 * bite * lean)[:len(x), None]
                put(out, turned(x, place * width), at + rng.uniform(0, 0.007), force ** 1.15 / players ** 0.6)
        return out[:count(seconds)]
    return awake(cached(make, "bowed", [tuple(round(float(v), 5) for v in e) for e in played], seed, seconds, players, attack, bite, apart, width, 1))


def turned(x, side):
    """Moves something stereo to one side without losing the other half."""
    a = (side + 1) * np.pi / 4
    mid, wide = x.mean(axis=1), (x[:, 0] - x[:, 1]) / 2
    return np.stack([(mid + wide) * np.cos(a), (mid - wide) * np.sin(a)], axis=1) * np.sqrt(2)


def strokes(kind, notes, hand, seconds, ring=0.25, spread=0.4, roll=0.02, loose=0.07):
    """Short tones: spiccato celli, plucked strings, harp, glockenspiel, marimba. They ring on for `ring` seconds after their length. Chords are rolled."""
    def make():
        out, rng = np.zeros((count(seconds) + count(4), 2)), dice(seed)
        for at, pitch, length, force in played:
            p0, _, _, x = nearest(kind, pitch, force, rng)
            ratio = 2 ** ((pitch + rng.normal(0, 0.012) - p0) / 12)
            m = min(count(length + ring), int(len(x) / ratio) - 4)
            y = fade(bent(x, ratio, m), 0.0005, min(ring, m / RATE * 0.7))
            dark = 0.25 + 0.75 * force
            y = y * dark + low(y, 1600, 1) * (1 - dark) if force < 0.6 else y
            put(out, turned(y, np.clip((pitch - 62) / 24 * spread, -0.9, 0.9)), at, force ** 1.3)
        return out[:count(seconds)]
    seed, played, now = int(hand.rng.integers(1 << 30)), [], {}
    for n in sorted(notes):
        now.setdefault(round(n.beat, 4), []).append(n)
    for beat, chord in now.items():
        t = hand.when(beat)
        for i, n in enumerate(sorted(chord, key=lambda n: n.pitch)):
            f = hand.touch(n.force, loose)
            if "*" in n.mark or "," in n.mark:
                played.append((max(round(t + i * roll - 0.07, 5), 0), neighbour(n.pitch, 1 if "*" in n.mark else -1), 0.07, f * 0.55))
            played.append((round(t + i * roll, 5), n.pitch, float(hand.time.at(n.beat + n.length) - hand.time.at(n.beat)), f))
    return awake(cached(make, "strokes", kind, played, seed, seconds, ring, spread, 2))


# ---- recorded drums ----

# A letter for each stroke: files to choose from, tone in semitones, how long it may ring, level in dB, low and high cut in Hz.
DRUMS = {
    # tabla, the pair of small Indian drums, deep, singing, dry
    "G": (["tabla/tabla_ghe4", "tabla/tabla_ghe1", "tabla/tabla_ghe8"], 0, 0.7, 0, None, None),
    "g": (["tabla/tabla_ghe7", "tabla/tabla_ghe2", "tabla/tabla_ghe3"], 0, 1.2, 0, None, None),
    "N": (["tabla/tabla_na", "tabla/tabla_na_o", "tabla/tabla_na_s"], 0, 0.6, -3, None, None),
    "U": (["tabla/tabla_tun1", "tabla/tabla_tun2", "tabla/tabla_tun3"], 0, 1.0, -3, None, None),
    "t": (["tabla/tabla_te1", "tabla/tabla_te2", "tabla/tabla_te_ne", "tabla/tabla_te_m"], 0, 0.25, -6, None, None),
    "k": (["tabla/tabla_ke1", "tabla/tabla_ke2", "tabla/tabla_ke3", "tabla/tabla_re"], 0, 0.2, -7, None, None),
    "A": (["tabla/tabla_dhec"], 0, 0.4, -1, None, None),
    # great drums
    "B": (["bassdrum/bdrum_fff_1", "bassdrum/bdrum_fff_2", "bassdrum/bdrum_ff_1"], 0, 1.6, 2, None, 3500),
    "b": (["bassdrum/bdrum_mp_1", "bassdrum/bdrum_mp_2"], 0, 1.2, -1, None, 2500),
    "O": (["kit/drum_tom_lo_hard", "kit/drum_tom_lo_soft"], -7, 0.9, 0, 40, 4500),
    "o": (["kit/drum_tom_mid_hard", "kit/drum_tom_mid_soft"], -7, 0.7, -1, 60, 5000),
    "h": (["kit/drum_tom_hi_hard", "kit/drum_tom_hi_soft"], -6, 0.6, -2, 70, 5500),
    "Z": (["kit/misc_cineboom"], 0, 3.5, 2, 30, 2500),
    # a soft modern kick and a dry stick, very low in the mix, for the groove
    "K": (["kit/drum_heavy_kick", "kit/drum_bass_soft"], 0, 0.3, 0, 35, 5000),
    "X": (["woodblock/hit1", "woodblock/hit2"], -5, 0.3, -6, 200, 5000),
    "c": (["woodblock/claves1", "woodblock/claves2"], -4, 0.3, -8, 300, 6000),
    # metal
    "C": (["cymbal/crash1", "cymbal/crash2"], 0, 4.0, -4, 250, 11000),
    "S": (["cymbal/swell1"], 0, 4.4, -4, 250, 10000),
    "y": (["cymbal/soft1", "cymbal/soft2"], 0, 3.0, -8, 300, 10000),
    "i": (["triangle/hit1", "triangle/hit2"], 0, 2.0, -12, 1500, 12000),
}


@lru_cache(None)
def stroke(letter, which):
    """One recorded stroke, cut, tuned and at its level."""
    files, tone, ring, level, lo, hi = DRUMS[letter]
    path = next(SAMPLES.glob(files[which] + ".*"))
    x = read(path)
    x = x if letter == "S" else x[max(begin(x, 0.1) - 24, 0):]
    if tone:
        x = bent(x, 2 ** (tone / 12), int(len(x) / 2 ** (tone / 12)))
    x = x[:count(ring)]
    x = low(x, hi) if hi else x
    x = high(x, lo) if lo else x
    peak = np.sqrt(np.convolve((x ** 2).mean(axis=1), np.ones(960) / 960, "same").max())
    return fade(x / peak * 0.1 * db(level), 0, min(0.25, ring * 0.5))


def beaten(hits, hand, seconds, sides=None, spread=0.06, damp=True):
    """Plays (beat, letter, force) strokes on the recorded drums of `DRUMS`. Softer strokes are darker; no take comes twice in a row. A new
    deep tabla stroke stops the one before."""
    rng, out, last, tail = hand.rng, np.zeros((count(seconds) + count(5), 2)), {}, {}
    plan = sorted((hand.when(beat), letter, hand.touch(force, spread)) for beat, letter, force in hits)
    for i, (at, letter, force) in enumerate(plan):
        many = len(DRUMS[letter][0])
        which = int(rng.integers(many))
        which = (which + 1) % many if many > 1 and last.get(letter) == which else which
        last[letter] = which
        x = stroke(letter, which)
        if damp and letter in "GgU":
            nexts = [a for a, l, _ in plan[i + 1:i + 14] if l in ("Gg" if letter in "Gg" else "NUA")]
            if nexts and nexts[0] - at < len(x) / RATE:
                x = fade(x[:max(count(nexts[0] - at + 0.02), 200)], 0, min(0.03, (nexts[0] - at) / 2))
        ratio = 2 ** (rng.normal(0, 0.12) / 12)
        x = bent(x, ratio, int(len(x) / ratio) - 4) if letter not in "S" else x
        if force < 0.75 and letter not in "SCy":
            k = force / 0.75
            x = x * k + low(x, 900 + 2500 * k, 1) * (1 - k)
        if letter == "S":  # its height falls on the beat
            at = max(at - np.abs(x).max(axis=1).argmax() / RATE, 0)
        put(out, turned(x, (sides or {}).get(letter, 0.0)), at, force ** 1.25)
    return awake(out[:count(seconds)])


def in_tune(hits, hand, seconds, tones, **how):
    """`beaten` with some drums tuned by a few half tones, {letter: tones}. As it was recorded, the tabla rings on E flat."""
    before = {k: DRUMS[k] for k in tones}
    DRUMS.update({k: (v[0], v[1] + tones[k], *v[2:]) for k, v in before.items()})
    stroke.cache_clear()
    try:
        return beaten(hits, hand, seconds, **how)
    finally:
        DRUMS.update(before)
        stroke.cache_clear()


def boom(at, seconds, hz=48, t60=1.8, drop=0.6):
    """A push of deep air under great moments. `at` are (seconds, force)."""
    out = np.zeros(count(seconds) + count(3))
    t = np.arange(count(t60 * 1.2)) / RATE
    f = hz * (1 + drop * np.exp(-t / 0.05))
    x = np.sin(2 * np.pi * np.cumsum(f) / RATE) * 10 ** (-3 * t / t60) * np.minimum(1, t / 0.004)
    for a, force in at:
        put(out, x, a, force * 0.3)
    return np.stack([out, out], axis=1)[:count(seconds)]


def riser(spans, seconds, seed=9):
    """Air that gathers towards a new part: (from, to, force) in seconds."""
    out, rng = np.zeros((count(seconds) + count(1), 2)), dice(seed)
    for a, b, force in spans:
        n = count(b - a)
        u = np.linspace(0, 1, n)
        for side in (-0.7, 0.7):
            x = noise(b - a, rng, -3)[:n]
            parts = [band(x, lo, lo * 2.2) * np.clip(1 - abs(u * 4 - i) / 1.4, 0, 1) for i, lo in enumerate((350, 700, 1400, 2600, 4200))]
            put(out, pan(fade(sum(parts) * u ** 2.2, 0, 0.03), side), a, force)
    return out[:count(seconds)]


# ---- grooves ----

LOUD = {"G": 0.8, "g": 0.75, "N": 0.7, "U": 0.7, "A": 0.8, "t": 0.45, "k": 0.4, "B": 0.85, "b": 0.6, "O": 0.75, "o": 0.7, "h": 0.65, "K": 0.7, "X": 0.5, "c": 0.45, "C": 0.7, "S": 0.7, "y": 0.5, "i": 0.5, "Z": 0.8,
        "D": 0.85, "T": 0.72, "S'": 0.7, "R": 0.5, "H": 0.5}


def groove(book, first, last, time, rng, fills=(), every=4, step=0.25, lean=0.12, level=1.0, build=0.0):
    """Plays patterns of one bar from bar `first` to `last`. Letters are strokes of `DRUMS`, a dot is a rest, ' behind a letter makes it strong and , soft.
    Patterns come in the order of the list, over and over, so a groove has a shape one can nod to; every `every`th bar is a fill.
    Strokes on the beat are leant on. `build` lets it grow by so much from the first bar to the last."""
    out = []
    for b in range(first, last + 1):
        i = b - first
        text = fills[(i // every) % len(fills)] if fills and i % every == every - 1 else book[i % len(book)]
        beat, grow = time.bar(b), 1 + build * (i / max(last - first, 1) - 0.5)
        for m in re.finditer(r"([A-Za-z.])([',]?)", text.replace(" ", "").replace("|", "")):
            if m[1] != ".":
                on = abs(beat - round(beat)) < 0.01
                f = LOUD.get(m[1], 0.6) * (1.25 if m[2] == "'" else 0.65 if m[2] == "," else 1) * (1 + lean if on else 1 - lean * 0.5)
                out.append((beat, m[1], float(np.clip(f * level * grow * rng.uniform(0.93, 1.07), 0.05, 1))))
            beat += step
    return out
