"""The band: plucked strings, flutes, reeds and voices, pads and drones. The drums are in `music_drums.py`.

Every instrument takes notes in beats and gives back the whole part as sound. Solo voices are one unbroken line that slides, breathes and
trembles, made here and blended with a sampled instrument that follows the same line. Plucks are modelled strings blended with sampled ones.
"""
from functools import lru_cache

import numpy as np
from scipy import signal

from kit import FLUID, GENERAL, RATE, band, count, db, dice, fade, low, modal, noise, pan, play, put
from music_desk import awake, cached, integrated, midi

SLOW = RATE // 4


def hertz(pitch):
    return 440 * 2 ** ((np.asarray(pitch, dtype=float) - 69) / 12)


def level_to(x, lufs):
    return x * db(lufs - integrated(x)) if np.abs(x).max() > 0 else x


def blend(*layers):
    """Adds (sound, dB) layers after bringing each to the same loudness."""
    n = max(len(x) for x, _ in layers)
    out = np.zeros((n, 2))
    for x, gain in layers:
        x = x if x.ndim == 2 else np.stack([x, x], axis=1)
        out[:len(x)] += level_to(x, -26 + gain)
    return out


# ---- plucked and struck strings ----

# Struck or plucked at a seventh of their length, strings have no seventh overtone; it would rub against the C and G of the game.
STRINGS = {
    "oud": dict(ring=3.6, lose=3000, hollow=230, pick=1 / 7, course=2, apart=2.0, bright=3300, stiff=3e-5, body=(92, 128, 176, 232, 305, 398, 520, 690, 910, 1250), wood=1.0, click=0.10),
    "lyre": dict(ring=4.4, lose=2600, hollow=230, pick=2 / 7, course=1, apart=0, bright=2500, stiff=2e-5, body=(150, 215, 290, 380, 505, 660, 880, 1200), wood=0.7, click=0.05),
    "santur": dict(ring=4.6, lose=3600, hollow=330, pick=1 / 7, course=3, apart=2.6, bright=3000, stiff=1.2e-4, body=(130, 190, 270, 360, 470, 640, 850, 1150, 1600), wood=0.5, click=0.09),
    "bass": dict(ring=4.0, lose=1200, hollow=60, pick=1 / 7, course=1, apart=0, bright=900, stiff=4e-5, body=(62, 95, 140, 205, 300), wood=0.6, click=0.03),
}


@lru_cache(None)
def body(kind):
    """The answer of the wooden box under the strings."""
    s, rng = STRINGS[kind], dice(len(kind) * 7 + ord(kind[0]))
    f = np.array(s["body"]) * rng.uniform(0.98, 1.02, len(s["body"]))
    h = modal(f, (f / f[0]) ** -0.35 * rng.choice([-1, 1], len(f)) * rng.uniform(0.6, 1, len(f)), 0.16 * (f / f[0]) ** -0.55, 0.25)
    h = h / np.sqrt((h ** 2).sum()) * s["wood"]
    h[0] += 1
    return h


@lru_cache(4096)
def string(kind, pitch, strength, take, seconds):
    """One stroke on a course of strings: its overtones, quick at first and then slow to die, the box, and the touch of the plectrum."""
    s, rng = STRINGS[kind], dice([int(pitch * 10), strength, take, len(kind)])
    force = strength / 8
    f0, t = float(hertz(pitch)), np.arange(count(seconds)) / RATE
    ring = s["ring"] * (147 / f0) ** 0.4
    out = np.zeros(len(t))
    bend = t + 0.004 * force * 0.035 * (1 - np.exp(-t / 0.035))
    where = s["pick"] * rng.uniform(0.96, 1.04)
    for c in range(s["course"]):
        f = f0 * 2 ** ((c - (s["course"] - 1) / 2) * s["apart"] * rng.uniform(0.6, 1.4) / 1200)
        late = c * rng.uniform(0.0006, 0.002)
        for k in range(1, 60):
            fk = k * f * np.sqrt(1 + s["stiff"] * k * k)
            if fk > 9000:
                break
            a = abs(np.sin(np.pi * k * where)) / k ** 0.8 / (1 + (s["hollow"] / fk) ** 2) * np.exp(-fk / (s["bright"] * (0.55 + 1.1 * force))) * rng.uniform(0.8, 1.2)
            if a < 8e-4:
                continue
            t60 = ring / (1 + fk / s["lose"] + (fk / 3 / s["lose"]) ** 2)
            m = min(len(t), count(t60 * 1.05 + 0.02))
            u = np.maximum(t[:m] - late, 0)
            out[:m] += a * np.sin(2 * np.pi * fk * np.maximum(bend[:m] - late, 0)) * (0.62 * 10 ** (-3 * u / t60 / 0.45) + 0.38 * 10 ** (-3 * u / t60))
    out /= np.sqrt((out[:count(0.25)] ** 2).mean())
    tick = band(noise(0.012, rng), 700, 3600) * np.exp(-np.arange(count(0.012)) / RATE / 0.0022)
    put(out, tick / tick.std(), 0, s["click"] * (0.4 + force) * 2.5)
    out = signal.fftconvolve(out, body(kind))[:len(t)]
    return fade(out / np.sqrt((out[:count(0.25)] ** 2).mean()) * force ** 1.25 * 0.1, 0, 0.08)


def struck(events, kind, seconds, spread=0.25, damp=None):
    """A part for modelled strings. `events` are (seconds, pitch, force, length); each pitch has its own place from left to right. `damp` stops tones that long after their end."""
    def make():
        out, turn = np.zeros((count(seconds), 2)), {}
        for at, pitch, force, length in events:
            take = turn[pitch] = turn.get(pitch, -1) + 1
            ring = min(STRINGS[kind]["ring"] * (147 / float(hertz(pitch))) ** 0.4 * 1.1, 4.0)
            x = string(kind, pitch, int(np.clip(round(force * 8), 1, 9)), take % 4, round(ring, 2))
            if damp is not None and length + damp < ring:
                x = fade(x[:count(length + damp)], 0, min(damp, length + damp))
            put(out, pan(x, np.clip((pitch - 62) / 18 * spread, -1, 1)), at)
        return out
    return awake(cached(make, "struck", [tuple(round(float(v), 5) for v in e) for e in events], kind, sorted(STRINGS[kind].items()), seconds, spread, damp))


def sampled(events, program, seconds, font=GENERAL, bank=0, controls=(), cents=0, curve=0.8, hold=0.0):
    """A part on a sampled instrument, kept on disk. `cents` puts a programme right that is out of tune. A tone ends before it is struck again."""
    later, ends = {}, []
    for at, p, f, length in sorted(events, reverse=True):
        ends.append((at, p, f, max(min(length + hold, later.get(p, 1e9) - at - 0.002), 0.02)))
        later[p] = at
    notes = [(round(at, 5), int(p), int(np.clip(127 * f ** curve, 8, 122)), round(length, 4)) for at, p, f, length in reversed(ends)]
    moves = [(round(t, 4), w, round(v + (cents / 100 if w == "bend" else 0), 4)) for t, w, v in controls]
    if cents and not moves:
        moves = [(0.0, "bend", cents / 100)]
    x = cached(lambda: play(notes, program, bank, font, seconds, controls=moves), notes, program, bank, font, seconds, moves)
    return awake(x)


def picked(notes, hand, roll=0.022, grace=0.075, spread=0.07):
    """Notes in beats to strokes in seconds: chords are rolled upwards, ornaments become small strokes of their own."""
    out, now = [], {}
    for n in sorted(notes):
        now.setdefault(round(n.beat, 4), []).append(n)
    for beat, chord in now.items():
        t = hand.when(beat)
        step = roll * hand.rng.uniform(0.7, 1.4)
        for i, n in enumerate(sorted(chord, key=lambda n: n.pitch)):
            f = hand.touch(n.force, spread)
            length = float(hand.time.at(n.beat + n.length) - hand.time.at(n.beat))
            at = t + i * step
            if "*" in n.mark or "," in n.mark:
                out.append((max(at - grace, 0), neighbour(n.pitch, 1 if "*" in n.mark else -1), f * 0.55, grace))
            if "%" in n.mark:
                for j, p in enumerate((n.pitch, neighbour(n.pitch, 1))):
                    out.append((max(at - grace * (2 - j), 0), p, f * 0.6, grace))
            if "~" in n.mark:
                gap = 0.105
                k = int(length / gap)
                out += [(at + j * gap * hand.rng.uniform(0.94, 1.06), n.pitch, f * (0.45 + 0.4 * np.sin(np.pi * (j + 1) / (k + 1))), gap) for j in range(1, k)]
            out.append((at, n.pitch, f, length))
    return sorted(out)


def neighbour(pitch, way):
    """The next tone of the dorian mode on D above or below."""
    p = pitch + way
    while p % 12 not in (2, 4, 5, 7, 9, 11, 0):
        p += way
    return p


def oud(notes, hand, seconds, **how):
    """A short-necked lute: double strings and plectrum over a sampled nylon string, with a little sampled shamisen for the bite."""
    e = picked(notes, hand, **how)
    return blend((struck(e, "oud", seconds, 0.2, 0.5), 0), (low(sampled(e, 24, seconds, FLUID, hold=0.3), 7000), -2), (low(sampled(e, 106, seconds, FLUID, hold=0.2), 3500), -12))


def lyre(notes, hand, seconds, **how):
    """Gut strings on a wooden box, with a sampled harp and nylon string."""
    e = picked(notes, hand, **how)
    return blend((struck(e, "lyre", seconds, 0.35), 0), (sampled(e, 46, seconds, FLUID, hold=0.8), -3), (low(sampled(e, 24, seconds, FLUID, hold=0.5), 6000), -5))


def harp(notes, hand, seconds, **how):
    """A large harp: mostly sampled, strings ring on."""
    e = picked(notes, hand, **how)
    return blend((sampled(e, 46, seconds, FLUID, hold=1.6), 0), (struck(e, "lyre", seconds, 0.6), -7), (low(sampled(e, 107, seconds, FLUID, hold=0.6), 3800), -13))


def santur(notes, hand, seconds, **how):
    """A hammered dulcimer with three strings to a tone."""
    e = picked(notes, hand, **how)
    return blend((struck(e, "santur", seconds, 0.6), 0), (low(sampled(e, 15, seconds, FLUID, hold=1.0), 4500), -4))


def mallets(notes, hand, seconds, wood=0.0, **how):
    """Marimba and kalimba in one; `wood` is how much of the kalimba, in dB."""
    e = picked(notes, hand, **how)
    return blend((sampled(e, 12, seconds, FLUID, hold=0.3), 0), (low(sampled(e, 108, seconds, FLUID, hold=0.3), 2600), -8 + wood))


def guitar(notes, hand, seconds, **how):
    """A nylon guitar over a modelled gut string."""
    e = picked(notes, hand, **how)
    return blend((low(sampled(e, 24, seconds, FLUID, hold=0.35), 4200), 0), (struck(e, "lyre", seconds, 0.2, 0.5), -5))


def bass(notes, hand, seconds, slide=()):
    """A round, half singing bass: sampled fretless with a modelled thick string. Slides into tones marked with /."""
    e = [(hand.when(n.beat), n.pitch, hand.touch(n.force, 0.05), float(hand.time.at(n.beat + n.length) - hand.time.at(n.beat)) * 0.94) for n in sorted(notes)]
    moves = [(0.0, "bend", 0.0)]
    for (at, *_), n in zip(e, sorted(notes)):
        if "/" in n.mark:
            moves += [(at - 0.002, "bend", -2.0)] + [(at + 0.02 + 0.012 * i, "bend", -2 + 2 * np.sin(np.pi / 2 * i / 9) ** 2) for i in range(1, 10)]
    x = blend((low(sampled(e, 35, seconds, controls=moves), 1500), 0), (struck([(a, p, f, d) for a, p, f, d in e], "bass", seconds, 0, 0.12), -3))
    return np.tanh(x * 2.2) / 2.2


# ---- one unbroken line: flutes, reeds, voices ----


def lines(notes, hand, scoop=0.5, trem=(5.0, 0.16), glide=0.045, breath=0.35):
    """Turns a tune into lines that are blown in one breath: (start, pitch curve, strength curve, [(on, off, pitch, force)]).
    Ornaments become short tones of their own, long tones start to tremble late, and tones after a rest begin a little below."""
    rng, flat = hand.rng, []
    for n in sorted(notes):
        t, end = hand.when(n.beat), float(hand.time.at(n.beat + n.length))
        g = 0.085 * rng.uniform(0.85, 1.2)
        if "%" in n.mark:
            flat += [[t - g * 0.4, n.pitch, n.force * 0.9, ""], [t + g * 0.7, neighbour(n.pitch, 1), n.force * 0.85, ""], [t + g * 1.7, n.pitch, n.force, ""]]
        elif "*" in n.mark or "," in n.mark:
            flat += [[t - g * 0.8, neighbour(n.pitch, 1 if "*" in n.mark else -1), n.force * 0.8, ""], [t + g * 0.2, n.pitch, n.force, n.mark]]
        else:
            flat.append([t, n.pitch, n.force, n.mark])
        if "~" in n.mark:
            u, up = t + max(0.45 * (end - t), 0.3), True
            while u < end - 0.28:
                flat.append([u, neighbour(n.pitch, 1) if up else n.pitch, n.force * 0.85, ""])
                u, up = u + 0.095 * rng.uniform(0.9, 1.1), not up
            flat.append([u, n.pitch, n.force * 0.9, ""])
        flat[-1].append(end)
    groups, now = [], []
    for i, f in enumerate(flat):
        end = f[4] if len(f) > 4 else flat[i + 1][0]
        if now and f[0] - now[-1][4] > 0.09:
            groups, now = groups + [now], []
        now.append([f[0], f[1], f[2], f[3], end])
    return [draw(g, rng, scoop, trem, glide, breath) for g in groups + [now] if g]


def draw(tones, rng, scoop, trem, glide, breath):
    """One breath: the curves of pitch and strength through all its tones."""
    start, stop = tones[0][0] - 0.03, tones[-1][4] + 0.02
    release = 0.16
    t = np.arange(start, stop + release, 0.001)
    pitch, force = np.full(len(t), float(tones[0][1])), np.zeros(len(t))
    for i, (on, p, f, mark, end) in enumerate(tones):
        off = tones[i + 1][0] if i + 1 < len(tones) else stop
        length = off - on
        if i:
            d = 0.15 if "/" in mark else min(glide, length * 0.6)
            u = np.clip((t - on + d * 0.6) / d, 0, 1)
            pitch += (p - tones[i - 1][1]) * (u * u * (3 - 2 * u))
        else:
            pitch -= scoop * rng.uniform(0.5, 1.2) * (2.2 if "/" in mark else 1) * np.exp(-np.maximum(t - on, 0) / 0.045)
        here = (t >= on - (0.03 if not i else 0)) & (t < off + (release if i + 1 == len(tones) else 0))
        v = np.clip((t[here] - on) / max(length, 0.05), 0, 1)
        shape = 0.82 + 0.18 * np.sin(np.pi * np.clip(v * 1.25, 0, 1)) if length > 0.45 else np.full(here.sum(), 0.92)
        if length > 1.0:
            shape = shape * (1 - 0.3 * np.clip((v - 0.55) / 0.45, 0, 1) ** 1.5)
        dip = 0.55 if i and tones[i - 1][1] == p else 0.2 if i else 0.0
        shape = shape * (1 - dip * np.exp(-np.abs(t[here] - on) / 0.022))
        force[here] = f * shape
        if length > 0.55:
            late = 0.28 + 0.1 * rng.random()
            grow = np.clip((t[here] - on - late) / 0.7, 0, 1) * np.clip((off - t[here]) / 0.15, 0, 1)
            rate = trem[0] * rng.uniform(0.93, 1.07) * (1 + 0.05 * v)
            wave = np.sin(2 * np.pi * np.cumsum(rate) * 0.001 + rng.uniform(0, 6))
            pitch[here] += trem[1] * grow * wave
            force[here] *= 1 + 0.09 * grow * wave
    wander = np.interp(t, np.arange(start, stop + 1, 0.23), rng.normal(0, 0.035, len(np.arange(start, stop + 1, 0.23))))
    pitch += wander
    pitch -= 0.35 * np.clip((t - stop) / release, 0, 1)
    edge = np.clip((t - start) / 0.05, 0, 1) * np.clip((stop + release - t) / (release + 0.05), 0, 1)
    k = signal.windows.hann(27)
    force = np.convolve(np.pad(force * edge ** 1.5, 13, mode="edge"), k / k.sum(), "valid")
    return start, pitch, force, [(on, end if i + 1 == len(tones) else tones[i + 1][0], p, f) for i, (on, p, f, _, end) in enumerate(tones)]


def formants(f, peaks):
    """How strongly a throat or a pipe carries each frequency."""
    return sum(g / (1 + ((f - c) / w) ** 2) for c, w, g in peaks)


VOICES = {
    "ney": dict(tones=10, fall=lambda k, f, e: np.array([1, 0.42, 0.36, 0.15, 0.11, 0.05, 0.035, 0.02, 0.012, 0.008])[k - 1] * e ** (0.35 * (k - 1)), air=0.10, hiss=0.06, wet=(500, 5200)),
    "flute": dict(tones=8, fall=lambda k, f, e: np.array([1, 0.3, 0.12, 0.05, 0.03, 0.015, 0.008, 0.004])[k - 1] * e ** (0.3 * (k - 1)), air=0.05, hiss=0.03, wet=(600, 5200)),
    "duduk": dict(tones=18, fall=lambda k, f, e: k ** -0.75 * formants(f, [(430, 260, 1.0), (980, 330, 0.5), (1750, 420, 0.13), (2900, 600, 0.03)]) * (0.62 if k % 2 == 0 else 1) * e ** (0.09 * (k - 1)), air=0.03, hiss=0.012, wet=(400, 2600)),
    "aulos": dict(tones=20, fall=lambda k, f, e: k ** -0.55 * formants(f, [(620, 330, 1.0), (1250, 380, 0.45), (2300, 500, 0.08)]) * e ** (0.08 * (k - 1)), air=0.03, hiss=0.01, wet=(500, 2600)),
    "ooh": dict(tones=16, fall=lambda k, f, e: k ** -1.0 * formants(f, [(360, 130, 1.0), (760, 150, 0.35), (2500, 300, 0.02)]), air=0.05, hiss=0.012, wet=(300, 2400)),
    "aah": dict(tones=20, fall=lambda k, f, e: k ** -0.9 * formants(f, [(600, 160, 1.0), (1020, 170, 0.5), (2450, 300, 0.06)]), air=0.05, hiss=0.012, wet=(300, 3000)),
}


def blown(curves, kind, seconds, rng):
    """The line as sound: overtones that follow its strength, each with a little noise around it, and the air beside them. Mono."""
    v, out = VOICES[kind], np.zeros(count(seconds))
    for start, pitch, force, _ in curves:
        n = count(len(pitch) / 1000)
        u = np.arange(n) / RATE * 1000
        f = hertz(np.interp(u, np.arange(len(pitch)), pitch))
        e = np.interp(u, np.arange(len(force)), force)
        turn = 2 * np.pi * np.cumsum(f) / RATE
        x, soft = np.zeros(n), np.clip(e, 0, 1.2)
        for k in range(1, v["tones"] + 1):
            a = v["fall"](k, k * f, np.maximum(soft, 1e-3))
            shake = low(rng.standard_normal(n + 4000), 70, 1)[4000:]
            x += a * np.sin(k * turn + rng.uniform(0, 6)) * (1 + v["air"] * (1 + 0.5 * k) * shake / shake.std())
        hiss = low(band(rng.standard_normal(n), *v["wet"], 1), v["wet"][1], 2)
        puff = 1 + 2.2 * np.exp(-np.abs(u - 45) / 35)
        x = x * e + hiss * v["hiss"] * 2 * e ** 1.6 * puff
        put(out, x, start)
    return out


def follow(curves):
    """The same line as notes and wheel movements for a sampled instrument."""
    events, moves = [], []
    for start, pitch, force, tones in curves:
        for i, (on, off, p, f) in enumerate(tones):
            events.append((max(on, 0), p, 0.75, off - on + (0.03 if i + 1 < len(tones) else 0.1)))
            for t in np.arange(on, off, 0.014):
                k = min(max(int((t - start) * 1000), 0), len(pitch) - 1)
                moves += [(t, "bend", float(np.clip(pitch[k] - p, -2, 2))), (t, 11, float(round(127 * np.sqrt(np.clip(force[k], 0, 1)))))]
    return events, moves


def solo(notes, hand, seconds, kind, program=None, mix=-6, font=FLUID, bank=0, cents=0, voices=1, **how):
    """A solo voice: the made line, and if wanted a sampled instrument in unison `mix` dB below it. Several `voices` sing it slightly apart."""
    parts = []
    for i in range(voices):
        c = lines(notes, hand, **how)
        x = cached(lambda: blown(c, kind, seconds, dice(7 + i)), "blown", kind, seconds, i, [(a, np.round(p, 5), np.round(f, 5)) for a, p, f, _ in c])
        parts.append((pan(x, 0 if voices == 1 else (i / (voices - 1) - 0.5) * 1.1), 0))
        if program is not None and i == 0:
            events, moves = follow(c)
            parts.append((sampled(events, program, seconds, font, bank, moves, cents), mix))
    return blend(*parts)


# ---- pads, drones, choirs ----

WOLVES = {7, 11, 13, 14, 17, 19, 21, 22}  # overtones that belong to no scale and would rub against the game's notes


def held(chords, time):
    """(bar, bars, 'D3 A3 D4', force) to (seconds from, seconds to, pitches, force)."""
    return [(float(time.at(time.bar(b))), float(time.at(time.bar(b + n))), [midi(p) for p in tones.split()], f) for b, n, tones, f in chords]


def cloud(chords, seconds, seed, open_to=900, closed=350, voices=5, apart=9, rise=1.6, fall=2.6, tones=18, slope=0.9):
    """A soft wide pad: several voices for each tone, slightly out of tune with each other, whose brightness opens and closes with each chord."""
    def make():
        rng, out = dice(seed), np.zeros((int(seconds * SLOW) + 1, 2), dtype=np.float32)
        for a, b, pitches, force in chords:
            n = int((b - a + fall) * SLOW)
            t = np.arange(n, dtype=np.float32) / SLOW
            env = np.minimum(1, t / rise) ** 1.5 * np.clip((b - a + fall - t) / fall, 0, 1) ** 1.7
            gate = closed + (open_to * (0.5 + 0.7 * force) - closed) * np.abs(np.sin(np.pi * np.clip(t / (b - a + fall * 0.5), 0, 1))) ** 1.4
            for p in pitches:
                for v in range(voices):
                    f = hertz(p + (v - (voices - 1) / 2) / max(voices - 1, 1) * 2 * apart / 100 + rng.normal(0, 0.01))
                    side = (v / max(voices - 1, 1) - 0.5) * 1.7 * rng.choice([-1, 1])
                    sway = 1 + 0.25 * np.sin(2 * np.pi * rng.uniform(0.07, 0.23) * t + rng.uniform(0, 6))
                    x = np.zeros(n, dtype=np.float32)
                    for k in range(1, tones + 1):
                        if k * f > 5000:
                            break
                        if k in WOLVES:
                            continue
                        x += np.sin((2 * np.pi * k * f * t.astype(np.float64) + rng.uniform(0, 6)) % (2 * np.pi)).astype(np.float32) * (k ** -slope / (1 + (k * f / gate) ** 3))
                    x *= env * sway * force * (220 / f) ** 0.3
                    k = int(a * SLOW)
                    m = min(n, len(out) - k)
                    out[k:k + m] += pan(x[:m], side)
        return signal.resample_poly(out, 4, 1, axis=0)
    return cached(make, "cloud", chords, seconds, seed, open_to, closed, voices, apart, rise, fall, tones, slope).astype(float)


def drone(spans, seconds, seed, tones=22, dark=1.1, slow=0.11):
    """A bowed, humming tone whose overtones come and go by themselves, each at its own pace. `spans` as for `cloud`."""
    def make():
        rng, out = dice(seed), np.zeros((int(seconds * SLOW) + 1, 2), dtype=np.float32)
        for a, b, pitches, force in spans:
            n = int((b - a + 4) * SLOW)
            t = np.arange(n) / SLOW
            env = np.minimum(1, t / 3.5) ** 1.3 * np.clip((b - a + 4 - t) / 4, 0, 1) ** 1.5
            for p in pitches:
                for k in range(1, tones + 1):
                    f = float(hertz(p)) * k * 2 ** (rng.normal(0, 2) / 1200)
                    if f > 3600:
                        break
                    if k in WOLVES:
                        continue
                    points = np.arange(0, b - a + 4 + 1 / slow, 1 / slow / 2.2)
                    life = np.interp(t, points, rng.uniform(0.0, 1.0, len(points)) ** (1.0 if k > 1 else 0.3))
                    x = np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * life * k ** -dark * env * force
                    j = int(a * SLOW)
                    m = min(n, len(out) - j)
                    out[j:j + m] += pan(x[:m], rng.uniform(-0.8, 0.8) if k > 2 else 0).astype(np.float32)
        return signal.resample_poly(out, 4, 1, axis=0)
    return cached(make, "drone", spans, seconds, seed, tones, dark, slow).astype(float)


def section(chords, seconds, program, font=GENERAL, bank=0, strength=0.6, late=0.0, cents=0, over=0.35):
    """Sampled strings, horns or a choir that hold chords and swell through them."""
    events, moves = [], []
    for a, b, pitches, force in chords:
        events += [(max(a + late, 0), p, strength, b - a + over) for p in pitches]
        for t in np.arange(a, b, 0.05):
            u = (t - a) / (b - a)
            moves.append((t + late, 11, float(round(127 * np.sqrt(force * (0.35 + 0.65 * np.sin(np.pi * min(u * 1.15, 1)) ** 1.2))))))
    return sampled(events, program, seconds, font, bank, moves, cents)


def chime(events, seconds, ring=4.0, seed=5):
    """Far small bells: pure tones with one high and quickly gone overtone, soft in the attack. `events` as for `struck`."""
    out, rng = np.zeros((count(seconds), 2)), dice(seed)
    for at, pitch, force, _ in events:
        f, t = float(hertz(pitch)), np.arange(count(ring)) / RATE
        x = sum(g * np.sin(2 * np.pi * f * r * t + rng.uniform(0, 6)) * 10 ** (-3 * t / d) for r, g, d in ((1, 1, ring), (1.0021, 0.6, ring * 0.9), (2.756, 0.22, ring * 0.3), (5.4, 0.07, ring * 0.1)))
        put(out, pan(x * np.minimum(1, t / 0.006) * force ** 1.3 * 0.1, rng.uniform(-0.8, 0.8)), at)
    return out
