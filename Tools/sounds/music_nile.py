"""Nile, the builders of the pyramid: heat, ropes and heavy stones. 100 beats a minute, 4/4, on D, over the old Egyptian rhythm dum dum - tek, dum - tek.
A stubborn lute riff, the builders' tune (long, short, LONG: heave and HO) on ney, then on low strings and horns while the men answer "hey - ya".
A second tune opens the sky over the river; at the high point the main theme rides on the builders' tune, which fits under it."""
from functools import lru_cache

import numpy as np

from kit import RATE, band, count, db, dice, noise, pan, put
from music_band import bass, blend, cloud, harp, held, hertz, oud, sampled, santur, section, solo
from music_desk import Desk, Hand, Time, awake, cached, midi, moved, phrase, steps, swell
from music_drums import drum, pause
from music_hall import DRUMS, SECTIONS, beaten, bent, boom, endless, groove, nearest, recordings, riser, sing, stroke, strokes, turned
from music_overture import THEME

# The builders' tune: up a fifth in one pull, a stubborn A, back down to D. The answer pulls once more, up to the high F, and walks all the way home.
QUESTION = "D4:.75 F4:.25 A4:1 A4:.75 G4:.25 A4:1 | C5:.75 A4:.25 G4:.5 A4:2 r:.5 | A4:.75 G4:.25 F4:1 G4:.75 E4:.25 C4:1 | D4:3 r:1"
ANSWER = "D4:.75 F4:.25 A4:1 A4:.75 C5:.25 D5:1 | F5:1.5 E5:.5 D5:.75 C5:.25 A4:1 | Bb4:.75 A4:.25 G4:1 F4:.75 G4:.25 E4:1 | D4:3 r:1"
BUILDERS = f"{QUESTION} | {ANSWER}"
BUILDERS_CHORDS = ["Dm", "C Am", "F C", "Dm2", "Dm", "Bb F", "Gm A", "Dm2"]
# The river: wide steps of three, three and two, up to the light and down again.
RIVER = "F4:1.5 A4:1.5 C5:1 | E5:3 D5:.5 C5:.5 | D5:1.5 Bb4:1.5 G4:1 | A4:3.5 r:.5 | F4:1.5 A4:1.5 C5:1 | E5:1.5 G5:1.5 E5:1 | F5:1.5 D5:1.5 C5:.5 D5:.5 | E5:4 | D5:1.5 r:2.5"
RIVER_CHORDS = ["F", "C", "Gm", "Dm", "F", "C", "Bb", "Am"]
# The builders' tune once more, bent a little so that the main theme can ride on it.
UNDER = "D3:.75 F3:.25 A3:1 A3:.75 G3:.25 A3:1 | C4:.75 A3:.25 G3:.5 A3:2.5 | G3:.75 A3:.25 C4:1 G3:.75 E3:.25 C3:1 | D3:.75 F3:.25 Bb3:1 A3:.75 F3:.25 D3:1 | " \
        "D3:.75 F3:.25 A3:1 A3:.75 C4:.25 D4:1 | A3:.75 C4:.25 E4:1 E4:.75 C4:.25 A3:1 | A3:.75 G3:.25 F3:1 G3:.75 E3:.25 C3:1 | D3:.75 F3:.25 A3:1 A3:.75 F3:.25 D3:1"
THEME_CHORDS = ["Dm", "Am", "C", "Bb", "Dm", "Am", "F C", "Dm"]

PAD = {"Dm": "D3 A3 D4 F4", "Am": "A2 E3 A3 C4", "C": "C3 G3 C4 E4", "F": "F2 C3 A3 C4", "Bb": "Bb2 F3 Bb3 D4", "Gm": "G2 D3 Bb3 D4", "A": "A2 E3 A3 E4"}
# The riff: one half bar that climbs and one that comes down. Every fourth or second bar it stops, and the men have the word.
UP = {"Dm": "D3! . . D3 F3 . G3 .", "C": "C3! . . C3 E3 . G3 .", "Am": "A2! . . A2 C3 . E3 .", "F": "F3! . . F3 G3 . A3 .", "Bb": "Bb2! . . Bb2 D3 . F3 .", "Gm": "G2! . . G2 Bb2 . D3 .", "A": "A2! . . A2 E3 . G3 ."}
DOWN = {"Dm": "A3! . . G3 F3 . D3 .", "C": "G3! . . E3 D3 . C3 .", "Am": "A3! . . G3 E3 . C3 .", "F": "C4! . . A3 G3 . F3 .", "Bb": "Bb3! . . A3 F3 . D3 .", "A": "A3! . . G3 E3 . A2 ."}
STOP = "C4! . . A3 G3 . F3 . D3! . . . . . A2 C3"
WAVES = {"F": "F3! C4 F4 A4! F4 C4 F4! C4", "C": "C3! G3 C4 E4! C4 G3 E4! G3", "Gm": "G2! D3 G3 Bb3! G3 D3 Bb3! D3", "Dm": "D3! A3 D4 F4! D4 A3 F4! A3", "Bb": "Bb2! F3 Bb3 D4! Bb3 F3 D4! F3", "Am": "A2! E3 A3 C4! A3 E3 C4! E3"}
# The bass stamps twice with the drums, then slides up and sings.
STAMP = {
    "Dm": "D2:.45! r:.05 D2:.4 r:.6 A2:.4/ r:.1 D3:.9 r:.1 C3:.45 r:.05 A2:.45 r:.05", "Dm2": "D2:.45! r:.05 D2:.4 r:.6 F2:.4/ r:.1 G2:.9 r:.1 A2:.45 r:.05 C2:.45 r:.05",
    "Am": "A1:.45! r:.05 A1:.4 r:.6 E2:.4/ r:.1 A2:.9 r:.1 G2:.45 r:.05 E2:.45 r:.05", "C": "C2:.45! r:.05 C2:.4 r:.6 G2:.4/ r:.1 C3:.9 r:.1 A2:.45 r:.05 G2:.45 r:.05",
    "Bb": "Bb1:.45! r:.05 Bb1:.4 r:.6 F2:.4/ r:.1 Bb2:.9 r:.1 A2:.45 r:.05 F2:.45 r:.05", "A": "A1:.45! r:.05 A1:.4 r:.6 E2:.4/ r:.1 A2:.9 r:1.1",
}
HALF = {"C": "C2 G2", "Am": "A1 E2", "F": "F2 A2", "Bb": "Bb1 D2", "Gm": "G2 D2", "A": "A2 A1"}
FLOW = {"F": "F2 C3 A2 G2", "C": "C2 G2 C3 A2", "Gm": "G2 D3 Bb2 A2", "Dm": "D2 D3 A2 G2", "Bb": "Bb1 F2 D2 C2", "Am": "A1 E2 G2 C2"}
GALLOP = {"Dm": "D3 A2", "C": "C3 G2", "Am": "A2 E3", "F": "F2 C3", "Bb": "Bb2 F2", "Gm": "G2 D3", "A": "A2 E3"}

FORM = [("riff", 1, 4), ("builders, ney", 5, 12), ("builders, low strings", 13, 20), ("river", 21, 28), ("riff", 29, 32), ("noon", 33, 40), ("gathering", 41, 44), ("builders, everybody", 45, 52), ("main theme", 53, 60), ("last stone", 61, 64)]
CHORDS = ["Dm", "Dm2"] * 2 + BUILDERS_CHORDS * 2 + RIVER_CHORDS + ["Dm", "Dm2"] * 2 + RIVER_CHORDS[:7] + ["A", "Dm", "C", "Bb", "A"] + BUILDERS_CHORDS + THEME_CHORDS + ["Dm", "Dm2", "Gm A", "Dm"]


def halves(first, last):
    """(bar, beat, beats, chord) for every chord between two bars."""
    for b in range(first, last + 1):
        some = CHORDS[b - 1].replace("Dm2", "Dm").split()
        for i, c in enumerate(some):
            yield b, i * 4 // len(some), 4 // len(some), c


# ---- the men ----

# How the mouth moves: (seconds, first, second and third formant).
WORDS = {"hey": ((0, 520, 1700, 2450), (0.1, 470, 1850, 2550), (0.24, 340, 2050, 2650)), "ya": ((0, 320, 2050, 2650), (0.09, 700, 1230, 2480), (0.4, 680, 1150, 2450))}


def shout(calls, hand, seconds, men=3):
    """Work calls of a gang: (beat, word, 'D3 A3 D4', length in seconds, force). Every man starts a little below his tone and lets it fall at the end."""
    calls = [(round(hand.when(b), 5), w, [midi(p) for p in tones.split()], long, f) for b, w, tones, long, f in calls]

    def make():
        out, rng = np.zeros((count(seconds) + count(2), 2)), dice(11)
        for at, word, pitches, long, force in calls:
            path = np.array(WORDS[word])
            for p in pitches:
                for m in range(men):
                    n = count(long + 0.14)
                    t = np.arange(n) / RATE
                    f = hertz(p + rng.normal(0, 0.09) - rng.uniform(1.2, 2.6) * np.exp(-t / 0.032) - 1.8 * np.clip((t - long) / 0.14, 0, 1) ** 1.5)
                    turn, x = 2 * np.pi * np.cumsum(f) / RATE, np.zeros(n)
                    mouth = [np.interp(t, path[:, 0], path[:, i]) * rng.uniform(0.95, 1.05) for i in (1, 2, 3)]
                    for k in range(1, int(4600 / f.max()) + 1):
                        a = sum(g / (1 + ((k * f - c) / w) ** 2) for c, w, g in zip(mouth, (95, 150, 210), (1, 0.5, 0.22)))
                        x += k ** -0.55 * (a + 0.02) * np.sin(k * turn + rng.uniform(0, 6))
                    x *= np.minimum(1, t / 0.022) * np.clip((long + 0.14 - t) / 0.13, 0, 1) ** 1.3 * (0.72 + 0.28 * np.exp(-t / 0.1))
                    late = abs(rng.normal(0, 0.009))
                    if word == "hey":
                        h = band(noise(0.07, rng), 700, 3200)
                        put(x, h / h.std() * np.exp(-np.arange(len(h)) / RATE / 0.022), 0, 0.12)
                    put(out, pan(x, rng.uniform(-0.75, 0.75)), max(at + late - 0.012, 0), force ** 1.2)
        return out[:count(seconds)]
    made = awake(cached(make, "shout", calls, seconds, men, WORDS, 1))
    low_choir = sampled([(max(at - 0.05, 0), p, f, long + 0.05) for at, _, tones, long, f in calls for p in tones], 52, seconds)
    return blend((made, 0), (low_choir, -5))


@lru_cache(None)
def speaks(kind):
    """How many seconds each recording needs until it is heard at half its height: bows and horns take their time."""
    out = {}
    for _, _, name, x in recordings(kind):
        e = np.convolve(np.abs(x[:count(0.9)]).max(axis=1), np.ones(1440) / 1440, "same")
        out[name] = float(np.argmax(e > 0.6 * e.max())) / RATE
    return out


def march(kind, notes, hand, seconds, players=None, release=0.2):
    """A section that marks every tone: it begins where the recording is already speaking, so that long, short, LONG stands on the beat."""
    many, apart, late, *_, width = SECTIONS[kind]
    many = players or many

    def make():
        out = np.zeros((count(seconds) + count(2), 2))
        for who in range(many):
            rng, place = dice([seed, who]), 0 if many == 1 else who / (many - 1) * 2 - 1
            for at, pitch, length, force in played:
                p0, _, name, _ = nearest(kind, pitch, force, rng)
                ratio = 2 ** ((pitch + place * apart / 100 + rng.normal(0, 0.015) - p0) / 12)
                skip, m = max(speaks(kind)[name] - 0.03, 0), count(length + release)
                x = bent(endless(kind, name, round((length + release) * ratio * 1.03 + skip + 0.4, 1))[count(skip):], ratio, m)
                t = np.arange(len(x)) / RATE
                env = np.minimum(1, t / 0.024) * np.cos(np.pi / 2 * np.clip((t - length) / release, 0, 1)) ** 1.6
                env *= 0.8 + 0.3 * np.exp(-t / 0.13) + (0.12 * np.sin(np.pi * np.clip(t / length, 0, 1)) if length > 0.7 else 0)
                put(out, turned(x * env[:, None], place * width / 2), at + rng.uniform(0, late * 0.6), force ** 1.15 / many ** 0.6)
        return out[:count(seconds)]
    seed = int(hand.rng.integers(1 << 30))
    played = [(round(hand.when(n.beat), 5), n.pitch, max(float(hand.time.at(n.beat + n.length) - hand.time.at(n.beat)) - 0.05, 0.07), hand.touch(n.force, 0.05)) for n in sorted(notes)]
    return awake(cached(make, "march", kind, played, seed, seconds, many, release, 2))


def give_way(x, hits, t, depth=4.0, back=0.09):
    """Turns a part down for a moment under every great drum stroke, so that both keep their weight. `hits` are (beat, letter, force)."""
    g = np.zeros(len(x))
    fall = np.concatenate([np.linspace(0, 1, count(0.006)), np.exp(-np.arange(count(back * 4)) / count(back))])
    for beat, _, force in hits:
        a = max(count(t.groove(beat)) - count(0.004), 0)
        part = g[a:a + len(fall)]
        np.maximum(part, fall[:len(part)] * min(force, 1), out=part)
    return x * db(-depth * g)[:, None]


# The recorded tabla sings a little above Eb and the barrels between the tones; semitones that bring them to D and A.
TUNING = {"N": -1.2, "U": -1.2, "t": -1.2, "O": -2.9, "o": -2.4}


def in_tune(hits, hand, seconds, sides=None):
    """`beaten` with the drums tuned to this piece. The drums of the hall are left as they were."""
    was = {k: DRUMS[k] for k in TUNING}
    DRUMS.update({k: (v[0], v[1] + TUNING[k], *v[2:]) for k, v in was.items()})
    stroke.cache_clear()
    try:
        return beaten(hits, hand, seconds, sides)
    finally:
        DRUMS.update(was)
        stroke.cache_clear()


# ---- the piece ----

def make():
    """Puts the whole piece on the desk."""
    t = Time(100, 4, ((1, 1), (32, 1), (33, 0.96), (40, 0.96), (42, 1), (63, 1), (63.9, 0.86), (66, 0.86)), (0, 0.022, 0.003, 0.024))
    d = Desk("nile", t, 64, [(n, a) for n, a, _ in FORM], seed=6, hall=2.4, tail=4.2)
    d.arc, d.light, d.sparkle = ((1, -0.8), (5, -0.6), (13, 0), (21, 0.4), (29, 0), (32.5, -1), (33, -2), (41, -1.2), (45, 0.4), (53, 1.2), (61, 0.8), (64, 0.5)), 5.5, 1.5
    s, bar, rng = d.seconds, t.bar, dice(100)

    # ---- the builders' tune ----
    def tune(b, force):
        return swell(phrase(QUESTION, bar(b), force, bar=4), 0.4, 0.15) + swell(phrase(ANSWER, bar(b + 4), force * 1.05, bar=4), 0.45, 0.2)

    one = tune(5, 0.74)
    d.tune = one
    d.log("ney", one)
    d.add("ney", solo(one, Hand(t, 1, late=0.004, loose=0.006), s, "ney", 77, -5), -20.5, cut=200, eq=((2600, -1.5, 0.8),), side=0.05, hall=0.25, wood=0.06, echo=0.08)
    d.add("flute", sing("flute", [n._replace(pitch=n.pitch + 12, force=n.force * 0.8, length=n.length - 0.1 if n.length >= 0.75 else n.length) for n in one], Hand(t, 2, loose=0.005), s, shake=(5.2, 0.18)), -25.5, cut=350, side=0.12, hall=0.35, echo=0.08)

    two = moved(tune(13, 0.85), 0, -12)
    d.log("low strings", two)
    d.add("low strings", march("celli", two, Hand(t, 3, loose=0.005), s, players=4), -20.5, cut=90, eq=((320, 2, 0.7), (2400, 3, 0.7)), side=-0.12, hall=0.28)
    d.add("low bite", strokes("spiccato", two, Hand(t, 45, loose=0.004), s, ring=0.15, spread=0.2), -25.5, cut=130, eq=((2200, 2, 0.8),), side=-0.12, hall=0.15)
    d.add("low violas", march("violas", [n._replace(pitch=n.pitch + 12, force=n.force * 0.8) for n in two], Hand(t, 4, loose=0.006), s), -22.5, cut=200, side=0.15, hall=0.28, ride=((13, -2), (16.9, -2), (17, 0)))
    d.add("horns", march("horns", two, Hand(t, 5, loose=0.006), s), -20.8, cut=90, eq=((330, 1.5, 0.7), (1700, 2.5, 0.7)), side=0.1, hall=0.35)

    three = tune(45, 0.92)
    d.log("everybody", three)
    d.add("all violins", march("violins", [n._replace(pitch=n.pitch + 12) for n in three] + three, Hand(t, 6, loose=0.005), s, players=4), -19.5, cut=200, eq=((3200, -2, 0.7),), side=-0.12, hall=0.3)
    d.add("all neys", solo(three, Hand(t, 7, late=0.003, loose=0.006), s, "ney", 77, -5), -22, cut=220, side=0.15, hall=0.28, echo=0.06)
    d.add("all horns", march("horns", moved(three, 0, -12), Hand(t, 8, loose=0.006), s), -21.5, cut=90, eq=((1700, 2, 0.7),), side=0.12, hall=0.35)
    second = phrase("A3:.75 D4:.25 F4:1 F4:.75 A4:.25 A4:1 | D5:1.5 C5:.5 A4:1 F4:1 | G4:.75 F4:.25 D4:1 D4:.75 E4:.25 C4:1 | A3:2 r:2", bar(49), 0.8, bar=4)
    d.log("second", second)
    d.add("second voice", march("violas", second, Hand(t, 9, loose=0.006), s), -24, cut=140, eq=((1800, 2, 0.8),), side=0.2, hall=0.3)

    # ---- the river ----
    river = swell(phrase(RIVER, bar(21), 0.8, bar=4), 0.6, 0.15)
    d.log("violins", river)
    d.add("violins", sing("violins", river, Hand(t, 10, late=-0.02, loose=0.005), s, players=4), -18.8, cut=200, eq=((3200, -3, 0.7),), side=-0.12, hall=0.38)
    d.add("river ney", solo(river, Hand(t, 11, late=0.006, loose=0.007), s, "ney", 77, -5), -24.5, cut=250, side=0.14, hall=0.35, echo=0.1)
    d.add("river violas", sing("violas", moved(river, 0, -12), Hand(t, 12, late=-0.02, loose=0.006), s), -24.5, cut=140, side=0.18, hall=0.3)
    banks = phrase("r:4 | r:1 G3:.75 C4:.25 E4:1 D4:.5 C4:.5 | Bb3:1.5 D4:1.5 Bb3:1 | r:1 A3:.75 D4:.25 F4:1 E4:.5 D4:.5 | C4:1.5 A3:1.5 F3:1 | G3:1.5 C4:1.5 G3:1 | Bb3:1.5 F4:1.5 D4:1 | A3:.75 C4:.25 E4:1 A3:.75 C4:.25 E4:1", bar(21), 0.75, bar=4)
    d.log("banks", banks)
    d.add("river horns", sing("horns", banks, Hand(t, 13, late=-0.05, loose=0.006), s, bite=0.8), -24, cut=90, side=0.2, hall=0.42)

    # ---- noon: one cello in the heat, and a ney far away ----
    noon = phrase("F3:1.5/ A3:1.5 C4:1 | E4:3 D4:.5 C4:.5 | D4:1.5* Bb3:1.5 G3:1 | A3:3.5 r:.5 | F3:1.5/ A3:1.5 C4:1 | E4:1.5 G4:1.5* E4:1 | F4:1.5 D4:1.5 C4:.5 Bb3:.5 | A3:3.5 r:.5", bar(33), 0.75, bar=4)
    d.log("cello", noon)
    d.add("cello", sing("celli", swell(noon, 0.6, 0.2), Hand(t, 14, late=-0.02, loose=0.008), s, players=1, bite=0.6, legato=0.09, shake=(5.1, 0.16)), -20.5, cut=80, eq=((280, -1.5, 0.8), (1500, 2, 0.8)), side=-0.05, hall=0.4, wood=0.08, echo=0.06)
    far = phrase("r:4 | r:1 G4:.75 C5:.25 E5:1.25 r:.75 | r:4 | r:1 D4:.75 F4:.25 A4:1 G4:.5 F4:.5 | r:1.5 C5:1.5? A4:1? | r:4 | r:4 | r:1 A4:.75 C5:.25 D5:.75 C5:.25 E5:1", bar(33), 0.6, bar=4)
    d.log("far ney", far)
    d.add("far ney", solo(far, Hand(t, 15, late=0.01, loose=0.01), s, "ney", 77, -5), -26, cut=250, top=6000, side=0.35, hall=0.6, echo=0.2)
    pull = phrase("D3:.75 F3:.25 A3:2.5 r:.5 | E3:.75 G3:.25 C4:2.5 r:.5 | F3:.75 Bb3:.25 D4:2.5 r:.5 | A3:.75 C4:.25 E4:1.5 r:1.5", bar(41), 0.75, bar=4)
    d.log("pull", pull)
    d.add("pull", march("celli", pull, Hand(t, 16, loose=0.006), s, players=3), -22, cut=80, side=-0.15, hall=0.3, ride=((41, -3), (44, 1)))
    d.add("pull horns", march("horns", pull + [n._replace(pitch=n.pitch + 12) for n in pull if n.beat >= bar(43)], Hand(t, 17, loose=0.006), s), -23, cut=90, side=0.12, hall=0.38, ride=((41, -5), (44, 1)))

    # ---- the main theme, and the builders under it ----
    first, rest = THEME.split("|", 1)
    high_point = phrase(first, bar(53) - 1, 0.85) + swell(phrase(rest, bar(53), 0.95, bar=4), 0.6, 0.12)
    d.log("theme", high_point)
    d.add("theme violins", sing("violins", [n._replace(pitch=n.pitch + 12) for n in high_point] + high_point, Hand(t, 20, late=-0.02, loose=0.005), s, players=5), -17.8, cut=200, eq=((3200, -3, 0.7),), side=-0.1, hall=0.32)
    d.add("theme trumpet", sing("trumpet", high_point, Hand(t, 21, loose=0.005), s, bite=0.9), -23, cut=250, top=7000, side=0.14, hall=0.42)
    d.add("theme voices", solo(high_point, Hand(t, 22, late=0.008, loose=0.01), s, "aah", 53, -2, voices=4), -25, cut=220, hall=0.5)
    under = phrase(UNDER, bar(53), 0.85, bar=4)
    d.log("under", under)
    d.add("under horns", march("horns", under, Hand(t, 23, loose=0.006), s), -24.8, cut=80, side=0.2, hall=0.3)
    d.add("under trombones", march("trombones", under, Hand(t, 24, loose=0.006), s), -25.5, cut=80, top=4500, side=-0.22, hall=0.28)
    d.add("bells", strokes("glockenspiel", [n._replace(pitch=n.pitch + 12, force=0.42) for n in high_point if n.length >= 1], Hand(t, 25), s, ring=1.2), -33, cut=700, side=-0.3, hall=0.4)

    # ---- the last stone ----
    end = phrase("r:4 | r:4 | Bb4:.75 A4:.25 G4:1 F4:.75 G4:.25 E4:1 | D4:.4 r:.1 D4:.4 r:.6 A4:.4 r:.1 D4+D5:4.5", bar(61), 0.95)
    d.log("end", end)
    d.add("end violins", march("violins", [n._replace(pitch=n.pitch + 12) for n in end] + end, Hand(t, 26, loose=0.004), s, players=4), -20.5, cut=200, side=-0.12, hall=0.4)
    stone = phrase("D3:.7 r:.05 D3:.25 F3:.5 G3:.5 A3:.7 r:.05 G3:.25 F3:.5 D3:.5 | C4:.7 r:.05 A3:.25 G3:.5 F3:.5 D3:1 r:1", bar(61), 0.9, bar=4) + phrase("G3:.75 F3:.25 D3:1 A3:.75 G3:.25 E3:1 | D3:.4 r:.1 D3:.4 r:.6 A3:.4 r:.1 D3+A3+D4:4.5", bar(63), 0.95)
    d.log("stone", stone)
    d.add("end horns", march("horns", stone, Hand(t, 27, loose=0.004), s), -21, cut=80, side=0.12, hall=0.38)
    d.add("end celli", march("celli", stone, Hand(t, 28, loose=0.004), s, players=4), -21.5, cut=80, side=-0.1, hall=0.3)

    # ---- the men answer ----
    def call(b, beat, chords="Dm", force=0.8, long=0.34):
        c = chords.split()
        hey = "C3 G3 C4" if c[0] == "Dm" else " ".join(PAD[c[0]].split()[-3:])
        ya = "D3 A3 D4" if c[-1] == "Dm" else " ".join(PAD[c[-1]].split()[-3:])
        return [(bar(b) + beat, "hey", hey, 0.17, force), (bar(b) + beat + 1, "ya", ya, long, force * 1.1)]
    calls = call(4, 2.5, force=0.6)
    for b in (13, 45):
        calls += call(b + 1, 2.5, "Am", 0.75) + call(b + 3, 1.5) + call(b + 5, 2.5, "F", 0.75)
    calls += call(20, 1.5) + call(52, 1.5) + call(30, 2.5) + call(32, 2.5, force=0.9)
    calls += call(41, 1.5, force=0.5) + call(42, 1.5, "C", 0.6) + call(43, 1.5, "Bb", 0.75) + call(44, 2.5, "A", 0.95)
    calls += call(54, 2.5, "Am") + call(56, 1.5, "Bb") + call(58, 2.5, "Am") + call(60, 1.5) + call(62, 2.5, force=0.95)
    calls += [(bar(64) + 1.5, "hey", "C3 G3 C4", 0.17, 0.95), (bar(64) + 2, "ya", "D3 A3 D4", 1.1, 1.0)]
    d.log("calls", [n for b, _, tones, long, f in calls for n in phrase("+".join(tones.split()) + f":{long / 0.6:.3f}", b, f)])
    d.add("men", shout(calls, Hand(t, 30, loose=0.004), s), -21.3, cut=95, eq=((250, -1.5, 0.8), (2600, -1.5, 0.8)), hall=0.32, wood=0.15)
    for a, b, level, force in ((21, 28, -26.5, 0.7), (53, 60, -26.5, 0.8)):
        d.add(f"choir {a}", section(held([(k + beat / 4, n / 4, PAD[c], force) for k, beat, n, c in halves(a, b)], t), s, 52, late=0.03), level, cut=160, top=7000, width=1.4, hall=0.45)

    # ---- the riff ----
    riff = []
    for b in [*range(1, 21), *range(29, 33), *range(41, 64)]:
        c = CHORDS[b - 1].split()
        riff += steps(STOP if c == ["Dm2"] else f"{UP[c[0]]} {DOWN[c[-1]]}", bar(b), 0.25, 0.42, 0.66)
    waves = [n for b in range(21, 29) for n in steps(WAVES[CHORDS[b - 1]], bar(b), 0.5, 0.6, 0.55)]
    hit = phrase("D3+A3:.4 r:.1 D3+A3:.4 r:.6 A2+E3:.4 r:.1 D2+A2+D3+A3+D4:4", bar(64), 0.9)
    d.log("oud", riff + waves + hit)
    d.add("oud", oud(riff + waves + hit, Hand(t, 31, late=0.001, loose=0.004), s), -20.5, cut=85, eq=((250, -2, 0.9), (2800, 2, 0.9)), side=-0.25, width=0.8, hall=0.08, wood=0.18,
          ride=((1, 1), (4.95, 1), (5, -2), (12.9, -2), (13, -5.5), (20.9, -5.5), (21, -5.5), (28.9, -5.5), (29, 1), (32.9, 1), (41, -2), (45, -5), (60, -5), (61, 0), (64, 0)))
    pizz = [n for n in riff if n.beat < bar(5) or bar(29) <= n.beat < bar(33) or bar(41) <= n.beat < bar(45) or n.beat >= bar(61)] + hit
    d.add("pizzicato", strokes("celliPizz", pizz, Hand(t, 32, loose=0.004), s, ring=0.35, spread=0.2), -24, cut=70, side=0.2, hall=0.2, ride=((1, -1), (4, 0), (41, -2), (44, 1)))
    replies = [n._replace(pitch=n.pitch + 12, force=n.force * 0.85) for n in riff if bar(3) <= n.beat < bar(5) - 1 or bar(61) <= n.beat < bar(63)]
    replies += phrase("r:1 D5:.5 C5:.25 A4:.25 C5:.5 A4:.5 G4:.5 A4:.5", bar(8), 0.75, bar=4) + phrase("r:1 A4:.75 C5:.25 D5:.75 F5:.25 E5:.5 C5:.5", bar(12), 0.8, bar=4)
    replies += phrase("r:2 D5:.25 F5:.25 E5:.5 D5:.25 C5:.25 A4:.5", bar(20), 0.8, bar=4)
    replies += phrase("D4:.75! D4:.25 F4:.5 G4:.5 A4:.75! G4:.25 F4:.5 D4:.5 | C5:.75! A4:.25 G4:.5 F4:.5 D4:2 | D5:.75! D5:.25 C5:.5 A4:.5 G4:.75 A4:.25 F4:.5 D4:.5 | C5:.75! A4:.25 G4:.5 F4:.5 D4:2", bar(29), 0.72, bar=4)
    d.log("santur", replies)
    d.add("santur", santur(replies, Hand(t, 33, loose=0.005), s), -21, cut=200, side=0.3, hall=0.25, wood=0.1, echo=0.12, ride=((60, 0), (61, -2)))
    above = phrase("r:.5 D5:.25 E5:.25 F5:.5 E5:.5 D5:.75 C5:.25 A4:1", bar(16), 0.7, bar=4)
    d.log("above", above)
    d.add("above", solo(above, Hand(t, 34, loose=0.007), s, "ney", 77, -5), -23.5, cut=250, side=0.25, hall=0.4, echo=0.12)
    shout_back = phrase("r:1 D5:.75 C5:.25 A4:.5 C5:.5 D5:1", bar(48), 0.75, bar=4) + phrase("r:1 D5:.75 F5:.25 E5:1 r:1", bar(56), 0.75, bar=4)
    d.log("trumpet", shout_back)
    d.add("trumpet", sing("trumpet", shout_back, Hand(t, 35, loose=0.005), s, bite=0.9), -24, cut=250, top=6500, side=0.25, hall=0.45)

    # ---- bass, celli, brass that hammer ----
    ground = []
    for b in range(3, 64):
        c = CHORDS[b - 1].split()
        if 21 <= b <= 28:
            r, f, x, y = FLOW[c[0]].split()
            ground += phrase(f"{r}:1.4! r:.1 {f}:1.4/ r:.1 {x}:.45 r:.05 {y}:.45 r:.05", bar(b), 0.72)
        elif 33 <= b <= 40:
            r, f, x, y = FLOW["Am" if c[0] == "A" else c[0]].split()
            ground += phrase(f"{r}:2.9 r:.1 {f}:.9 r:.1", bar(b), 0.55)
        elif len(c) == 2:
            for i, h in enumerate(c):
                r, f = HALF[h].split()
                ground += phrase(f"{r}:.45! r:.05 {r}:.4 r:.6 {f}:.42{'/' if h not in ('Gm', 'A') else ''} r:.08", bar(b) + 2 * i, 0.74)
        else:
            ground += phrase(STAMP[c[0]], bar(b), 0.74)
    ground = [n for n in ground if not bar(44) + 2 <= n.beat < bar(45)] + phrase("D2:.45 r:.05 D2:.4 r:.6 A1:.4 r:.1 D2:4", bar(64), 0.85)
    d.log("bass", ground)

    great = great_drums(t, rng)
    d.add("bass", give_way(bass(ground, Hand(t, 36, late=0.002, loose=0.003), s), great, t), -20.5, cut=45, top=1100, eq=((58, -2, 0.9), (130, 2, 0.7), (260, -1.5, 0.8), (700, 2, 0.8)), width=0.2, ride=((3, 0), (32.9, 0), (33, -3), (40.9, -3), (41, 0), (64, 0)))
    gallop = []
    for b, beat, n, c in halves(41, 63):
        lo, hi = GALLOP[c].split()
        gallop += [x for k in range(n) for x in steps(f"{lo if k % 2 == 0 else hi}! . {lo}? {lo}", bar(b) + beat + k, 0.25, 0.2, 0.62)]
    gallop = [n for n in gallop if not bar(44) + 2 <= n.beat < bar(45) and not bar(52) + 2 <= n.beat < bar(53)]
    d.add("gallop", strokes("spiccato", gallop, Hand(t, 37, loose=0.004), s, ring=0.12, spread=0.3), -24.5, cut=80, eq=((2200, 2, 0.8),), side=0.2, hall=0.2, ride=((41, -6), (45, 0), (63, 0)))
    blows = [n._replace(length=0.32) for b, beat, k, c in halves(45, 52) for i in ((0, 0.5) if k == 2 else (0, 0.5, 2)) for n in phrase("+".join(PAD[c].split()[:3]) + ":1", bar(b) + beat + i, 0.8 if i == 0 else 0.68) if b != 52 or beat + i < 2]
    d.add("blows", march("trombones", blows, Hand(t, 38, loose=0.004), s, release=0.1), -25.5, cut=80, top=4000, side=-0.18, hall=0.25)
    d.add("tuba", sing("tubas", [n for b, beat, k, c in halves(53, 60) for n in phrase(f"{UP[c].split('!')[0]}:{k - 0.1}", bar(b) + beat, 0.7)], Hand(t, 39), s), -29, cut=45, top=1500, hall=0.2)

    # ---- the ground under it ----
    d.add("pad", cloud(held([(b + beat / 4, n / 4, PAD[c], 0.55) for b, beat, n, c in halves(5, 63)], t), s, 3, open_to=1700, closed=400, rise=0.4, fall=1.0), -31, cut=130, eq=((300, -2, 0.8),), hall=0.2, ride=((5, 0), (33, 2), (40, 2), (41, 0)))
    warm = [n for b, beat, k, c in [*halves(5, 28), *halves(33, 44), *halves(45, 60)] for n in phrase("+".join(PAD[c].split()[1:]) + f":{k}", bar(b) + beat, 0.5)]
    d.add("strings", sing("violas", warm, Hand(t, 40, loose=0.008), s, bite=0.3), -28, cut=150, width=1.3, hall=0.35, ride=((5, -2), (13, -2), (21, 0.5), (33, 1), (41, -1), (45, 0), (60, 0)))
    rolls = [n for b in range(21, 29) for n in steps(WAVES[CHORDS[b - 1]], bar(b), 0.5, 1.2, 0.5)]
    rolls += [n for b, c in zip(range(33, 41), RIVER_CHORDS) for n in steps(WAVES[c], bar(b), 0.5, 1.5, 0.4)]
    d.log("harp", rolls)
    d.add("harp", harp(rolls, Hand(t, 41, loose=0.006), s), -24.5, cut=80, side=0.25, width=1.2, hall=0.3, echo=0.12, ride=((21, -2), (28.9, -2), (33, 0)))
    d.add("timpani", sing("timpaniRoll", phrase("A2:2", bar(44), 0.9), Hand(t, 42), s, swell=0.0, bite=0.0), -27, "beat", cut=60, hall=0.3)

    percussion(d, t, s, rng, great)
    return d


def great_drums(t, rng):
    """Barrel drums: two steps and a pull. In the river they go in threes, like the tune."""
    great = groove(["B'....... b......."], 1, 12, t, rng, level=0.85)
    great += groove(["B'.O...o. B...o.o.", "B'.O...o. B...O.oo"], 13, 20, t, rng, ["B'.O...o. B.ohOo..", "B'.O.o.O. hhooOOO."], level=0.85)
    great += groove(["B'.....O. ....O.o.", "B'.....O. ..o.O.oo"], 21, 28, t, rng, ["B'.....O. ..hoO.oo", "B'.o.O.o. hhooOOoO"], level=0.9)
    great += groove(["B'.O..... B...O...", "B'.O..... B......."], 29, 30, t, rng) + groove(["B'.O...O. B...O...", "B'.O..... B......."], 31, 32, t, rng, level=0.9)
    great += groove(["b....... ........"], 33, 40, t, rng, level=0.8)
    great += groove(["B'....... O...o.o.", "B'.....o. O.o.o.oo", "B'.o.o.o. O.ooOooo", "B'ooOoooO B'......."], 41, 44, t, rng, build=0.25)
    great += groove(["B'.O.o.O. B.o.O.oo", "B'.O...O. B.ohO.hh"], 45, 60, t, rng, ["B'.O.o.O. hhooOOO.", "B'.O.ooO. B......."], build=0.08)
    great += groove(["B'.O...O. B.o.O.oo", "B'.O...O. B......."], 61, 62, t, rng) + groove(["B'..oO.o. B'.ohO.OO"], 63, 63, t, rng) + groove(["B'.B'...O' B'......."], 64, 64, t, rng)
    return great


def percussion(d, t, s, rng, great):
    """The frame drum says dum dum - tek, dum - tek all the way through; tabla runs around it, great drums pull the stones."""
    bar = t.bar
    walk, full = ["G'.g.tkN. G.tkN.tk", "G'.g.tkN. gktkN'tN."], ["G'kg.tkNk GtktN'.tk", "G'kg.tkN. GtNtU.tk"]
    turn = ["G'.g.tkN. NkNtUtNk", "G'.G.N.G. NNtkUtGg"]
    tabla = groove(walk, 1, 20, t, rng, turn) + groove(full, 21, 30, t, rng, ["G'kg.tkN. GtNkUkNt"]) + groove(["G'.G.NtkN GkNtNkUt", "G'.g...N. G'......."], 31, 32, t, rng)
    tabla += groove(["g'...t.k. ....U...", "g'...t.k. ..t.U.k."], 33, 40, t, rng, level=0.8) + groove(["G'.g.tkN. GtktN.tk", "G'kg.tkNk GtktNktk", "GkGktkNk GtktNkNk", "GkNkGkNk N......."], 41, 44, t, rng, build=0.2)
    tabla += groove(full, 45, 60, t, rng, turn, build=0.06) + groove(full, 61, 63, t, rng) + groove(["G'.G'...N' G'......."], 64, 64, t, rng)
    tabla = pause(tabla, t, (52, 2))
    d.add("tabla", in_tune(tabla, Hand(t, 50, loose=0.003), s, {"N": 0.16, "t": 0.2, "k": 0.1, "U": 0.12}), -21.5, "beat", cut=55, eq=((3500, 1.5, 0.8),), wood=0.12, hall=0.05)

    frame = groove(["D'.D.kkT. D..kT.kk", "D'.D.kkT. D.kkT.T."], 1, 20, t, rng, ["D'.D.kkT. TkTkD.T'."]) + groove(["D'.DkkkT. D.kkT.kk", "D'.DkkkT. D.kTT.kT"], 21, 30, t, rng, ["D'.D.kkT. TkTkD.TT"])
    frame += groove(["D'.D...T. D...T...", "D'.D...T. D'......."], 31, 32, t, rng) + groove(["D'.d...t. ........", "D'.d...t. d...t..."], 33, 40, t, rng, level=0.75)
    frame += groove(["D'.D.kkT. D..kT.kk", "D'.DkkkT. D.kkT.kk", "D'.DkDkT. DkkkTkkk", "DkDkTkTk D'......."], 41, 44, t, rng) + groove(["D'.DkkkT. D.kkT.kk", "D'.DkkkT. D.kTT.kT"], 45, 62, t, rng, ["D'.D.kkT. TkTkD.T'.", "D'.T.D.T. D'kT'kD'kT'k"])
    frame += groove(["D'.D.kkT. DkTkTkTk"], 63, 63, t, rng) + groove(["D'.D'...T' D'......."], 64, 64, t, rng)
    frame = pause([(b, c.upper(), f) for b, c, f in frame], t, (52, 2))
    d.add("frame drum", drum(frame, Hand(t, 51, loose=0.004), s, {"D": -0.05, "T": 0.1, "K": -0.2}), -21.5, "beat", cut=60, eq=((115, -1.5, 0.9),), wood=0.2, hall=0.06)

    d.add("great drums", in_tune(pause(great, t, (52, 2)), Hand(t, 52, loose=0.003), s, {"o": -0.25, "h": 0.3, "O": 0.1}), -22, "beat", cut=34, eq=((125, -3, 0.8),), hall=0.25, wood=0.05)
    d.add("boom", boom([(float(t.at(bar(b))), f) for b, f in ((1, 0.7), (21, 0.9), (33, 0.6), (45, 1), (53, 1), (61, 0.8), (64.5, 1))], s), -34, "beat", cut=25, top=200)

    metal = [(bar(b), "S", f) for b, f in ((13, 0.4), (21, 0.8), (45, 0.9), (53, 0.9))] + [(bar(b), "C", f) for b, f in ((21, 0.7), (25, 0.5), (29, 0.5), (45, 0.8), (49, 0.5), (53, 0.9), (57, 0.7), (61, 0.7), (64.5, 0.9))]
    d.add("cymbals", beaten(metal, Hand(t, 53), s, {"C": 0.25, "S": -0.2}), -31, "beat", cut=250, hall=0.3)
    d.add("riser", riser([(float(t.at(bar(b) - n)), float(t.at(bar(b))), f) for b, n, f in ((21, 4, 0.7), (45, 8, 1), (53, 2, 0.6))], s), -36, "beat", hall=0.2)

    busy = [*range(1, 32), *range(41, 64)]
    seeds = [(bar(b) + i / 4, "H", (0.62 if i % 4 == 2 else 0.36 if i % 2 == 0 else 0.26)) for b in busy for i in range(16)]
    d.add("gourd", drum(pause(seeds, t, (44, 2), (52, 2)), Hand(t, 54, late=0.002, loose=0.004), s, {"H": 0.5}), -30, "beat", cut=600, top=11000, wood=0.12)
    bronze = [(bar(b) + x, "R", f) for b in busy if b > 4 for x, f in (((1, 0.55), (3, 0.7)) if b < 21 else ((0.5, 0.4), (1.5, 0.7), (2.5, 0.4), (3, 0.65)))]
    d.add("sistrum", drum(pause(bronze, t, (44, 2), (52, 2)), Hand(t, 55, loose=0.005), s, {"R": -0.45}), -32, "beat", cut=900, top=10000, wood=0.15, hall=0.1)
    hands = [(bar(b) + x, "C", f) for b in [*range(3, 5), *range(13, 21), *range(29, 32), *range(45, 63)] for x, f in ((1.5, 0.7), (3, 0.8))] + [(bar(64) + 1.5, "C", 0.9), (bar(64) + 2, "C", 0.9)]
    d.add("claps", drum(pause(hands, t, (52, 2)), Hand(t, 56, late=0.002, loose=0.004), s), -28, "beat", cut=350, top=8000, wood=0.35, hall=0.12)
    picks = groove(["....X... ..c.X...", "....X... ......c."], 5, 12, t, rng) + groove(["......X. ....c...", "......X. ..c.X..."], 33, 40, t, rng)
    d.add("picks", beaten(picks, Hand(t, 57, loose=0.005), s, {"X": -0.5, "c": 0.45}), -32, "beat", cut=250, hall=0.3, wood=0.2)
    kick = groove(["K'.K..... K......."], 5, 31, t, rng) + groove(["K'.K..... K.....K."], 41, 63, t, rng)
    d.add("kick", beaten(pause(kick, t, (44, 2), (52, 2)), Hand(t, 58, loose=0.002), s), -26, "beat", cut=45, top=3500)
