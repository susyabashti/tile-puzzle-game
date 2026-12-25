"""Ships below the Giant: Halicarnassus and Rhodes, both by the sea. 86 dotted quarters a minute, 12/8, on D.
A lute rocks like a boat and great drums give the rowers their beat. Fiddles and ney have a sailors' tune, horns sing of the giant of bronze,
the night lies on the open sea, and then the main theme comes back with everybody, rolling like the waves."""
from functools import lru_cache

import numpy as np

from kit import RATE, band, count, dice, noise, put
from music_band import bass, cloud, guitar, harp, held, neighbour, oud, santur, section, solo
from music_desk import Desk, Hand, Time, awake, cached, phrase, swell
from music_drums import drum
from music_hall import beaten, bent, boom, bowed, groove, riser, sing, strokes
from music_overture import THEME

# All tunes here are counted in eighths, twelve to a bar.
# The sailors' tune. Low tone, a leap, and a wave on top of it; the same a step lower; then higher, and wait on A. The answer starts with the lift to F.
QUESTION = "D4:2 A4:1 A4:3* G4:1 A4:1 C5:1 A4:3 | C4:2 G4:1 G4:3* F4:1 G4:1 A4:1 G4:3 | D4:2 A4:1 A4:3* C5:1 D5:1 E5:1 D5:3 | C5:2 A4:1 G4:3 A4:4.7 r:.3 A4:1"
ANSWER = "F5:3 E5:2 D5:1 E5:3 C5:2 A4:1 | D5:3 C5:2 A4:1 G4:2 A4:1 C5:3 | D4:2 A4:1 A4:3* G4:1 A4:1 C5:1 D5:3 | C5:2 A4:1 G4:2 E4:1 D4:5 r:1"
# The second time the long tones run on.
AGAIN = "D4:2 A4:1 A4:3* G4:1 A4:1 C5:1 A4:2 E4:1 | C4:2 G4:1 G4:3* F4:1 G4:1 A4:1 G4:2 C4:1 | D4:2 A4:1 A4:3* C5:1 D5:1 E5:1 D5:2 E5:1 | C5:2 A4:1 G4:2 E4:1 A4:3 A4:1 C5:1 D5:1"
HOME = "F5:3 E5:2 D5:1 E5:3 C5:2 A4:1 | D5:2 E5:1 D5:1 C5:1 A4:1 G4:2 A4:1 C5:3 | D4:2 A4:1 A4:3* G4:1 A4:1 C5:1 D5:3 | C5:2 A4:1 G4:2 E4:1 D4:5 r:1"
# The giant: long steps over long harmonies.
GIANT = "D5:6 F5:3 E5:2 D5:1 | C5:9 A4:3 | G4:3 C5:3 E5:6 | D5:9 A4:3 | D5:6 F5:3 G5:3 | A5:5 G5:1 F5:3 C5:3 | G5:6 E5:3 D5:2 C5:1 | E5:8 r:4"
NIGHT = "r:1 D4:1 E4:1 A4:6 G4:1 A4:1 C5:1 | A4:3 G4:1 F4:1 G4:1 D4:5 r:1 | r:1 F4:1 G4:1 C5:6* D5:1 C5:1 A4:1 | G4:2 A4:1 E4:3 G4:5 r:1"
STARS = "r:1 D4:1 A4:1 D5:6 E5:1 D5:1 C5:1 | F5:2/ E5:1 D5:2 C5:1 D5:3 Bb4:2 A4:1 | A4:2 G4:1 E4:2 D4:1 G4:3* E4:3 | D4:9 r:3"

PAD = {"Dm": "D3 A3 D4 F4", "Am": "A2 E3 A3 C4 E4", "C": "C3 G3 C4 E4", "F": "F2 C3 A3 C4 F4", "Bb": "Bb2 F3 Bb3 D4 F4", "Gm": "G2 D3 Bb3 D4", "G": "G2 D3 B3 D4 G4"}
ROOT = {"Dm": "D2", "Am": "A1", "C": "C2", "F": "F1", "Bb": "Bb1", "Gm": "G1", "G": "G1"}
FIFTH = {"Dm": "A2", "Am": "E2", "C": "G2", "F": "C2", "Bb": "F2", "Gm": "D2", "G": "D2"}
EIGHT = {"Dm": "D3", "Am": "A2", "C": "C3", "F": "F2", "Bb": "Bb2", "Gm": "G2", "G": "G2"}
TOWARDS = {"Dm": "C2", "Am": "G1", "C": "D2", "F": "G1", "Bb": "C2", "Gm": "A1", "G": "A1"}
# The riff is an oar stroke: the pull, and the way back. A bar with two chords pulls twice.
PULL = {"Dm": "D3! . A3 D4! E4 F4", "Am": "A2! . E3 A3! C4 D4", "C": "C3! . G3 C4! D4 E4", "F": "F2! . C3 F3! G3 A3", "Bb": "Bb2! . F3 Bb3! C4 D4", "Gm": "G2! . D3 G3! A3 Bb3", "G": "G2! . D3 G3! A3 B3"}
BACK = {"Dm": "E4! . C4 D4 A3 G3", "Am": "C4! . A3 E3 G3 A3", "C": "D4! . G3 C4 G3 E3", "F": "C4! . A3 G3 F3 C3", "Bb": "C4! . A3 Bb3 F3 D3", "Gm": "D4! . Bb3 A3 G3 D3", "G": "D4! . B3 A3 G3 D3"}
CREST = "G4! . E4 C4 A3 C4"
# What the celli hammer: 3 3 3 3, then 3 3 2 2 2.
HAMMER = {"Dm": "D3! D3 F3 A3! F3 D3", "Am": "A2! A2 C3 E3! C3 A2", "C": "C3! C3 E3 G3! E3 C3", "F": "F2! F2 A2 C3! A2 F2", "Bb": "Bb2! Bb2 D3 F3! D3 Bb2", "Gm": "G2! G2 Bb2 D3! Bb2 G2", "G": "G2! G2 B2 D3! B2 G2"}
TWOS = {"Dm": "D3! A2 F3! A2 A3! A2", "Am": "A2! E2 C3! E2 E3! E2", "C": "C3! G2 E3! G2 G3! G2", "F": "F2! C2 A2! C3 C3! C3", "Bb": "Bb2! F2 D3! F2 F3! F2", "Gm": "G2! D2 Bb2! D2 D3! D2", "G": "G2! D2 B2! D2 D3! D2"}

FORM = [("oars", 1, 4), ("sailors' tune", 5, 12), ("sailors' tune, all hands", 13, 20), ("the giant", 21, 28), ("rowers", 29, 30), ("night at sea", 31, 38), ("land in sight", 39, 42), ("theme, everybody", 43, 50), ("sailors' answer", 51, 54), ("harbour", 55, 57)]
CHORDS = ["Dm", "Dm", "Bb", "C"] + ["Dm", "C", "Dm Bb", "C Am", "Bb C", "Dm F", "Dm Bb", "C Dm"] + ["Dm", "C", "F Bb", "C Am", "Bb C", "Dm F", "Dm G", "Am Dm"] + ["Bb", "F", "C", "Dm", "Bb", "F", "G", "Am"] + ["Dm", "Dm"]
CHORDS += ["Dm", "Bb", "F", "C", "Dm", "Gm", "Am", "Dm"] + ["Dm", "C", "Bb", "Gm Am"] + ["Dm", "Am", "C", "Dm C", "Bb", "Am", "F C", "Dm"] + ["Bb C", "Dm F", "Dm Bb", "C Dm"] + ["Bb C", "Dm C", "Dm"]


# In these bars the whole band turns the last six eighths into 2 2 2.
TURNS = {4, 8, 12, 16, 24, 54}


def six(text, start, force=0.6, bar=12):
    """A tune counted in eighths, laid on beats of three."""
    return [n._replace(beat=start + n.beat / 3, length=n.length / 3) for n in phrase(text, 0, force, bar=bar)]


def rolled(notes):
    """A tune in 4/4 bent into 12/8: what fell on the half of a beat falls on its last third."""
    def third(beat):
        return beat // 1 + {0: 0, 0.5: 2 / 3}[beat % 1]
    return [n._replace(beat=third(n.beat), length=third(n.beat + n.length) - third(n.beat)) for n in notes]


def row(text, start, length=1.2, force=0.5):
    """One tone or chord for every eighth, a dot is a rest."""
    return [n for i, w in enumerate(text.split()) if w != "." for n in phrase(f"{w.rstrip('!?')}:{length / 3}{w[len(w.rstrip('!?')):]}", start + i / 3, force)]


def halves(first, last):
    """(bar, beat, beats, chord) for every chord between two bars."""
    for b in range(first, last + 1):
        some = CHORDS[b - 1].split()
        for i, c in enumerate(some):
            yield b, i * 4 // len(some), 4 // len(some), c


def sung(text, start, time, force):
    """Chords counted in eighths, as `section` wants them."""
    now = {}
    for n in six(text, start):
        now.setdefault((n.beat, n.length), []).append(n.pitch)
    return [(float(time.at(a)), float(time.at(a + b)), pitches, force) for (a, b), pitches in now.items()]


def octave(notes, by=12, force=1.0, most=1.0):
    return [n._replace(pitch=n.pitch + by, force=min(n.force * force, most)) for n in notes]


def tuned(hits, hand, seconds, tones, **how):
    """Recorded drums in another tuning: they are played a little fast and the tape is slowed down again. The tabla rings on E flat as it was recorded,
    a half tone beside this music, and the deep toms between B and C."""
    ratio, own = 2 ** (tones / 12), hand.when
    hand.when = lambda beat: own(beat) * ratio
    return awake(bent(beaten(hits, hand, seconds * ratio + 0.1, **how), ratio, count(seconds)))


def make():
    """Puts the whole piece on the desk."""
    t = Time(86, 4, ((1, 1), (28.5, 1), (31, 0.96), (38, 0.96), (41, 1), (54.5, 1), (56, 0.95), (56.9, 0.82), (57, 0.9)), (0, 0.004, 0.010, 0.008, 0.003, 0.005), unit=1.5)
    d = Desk("harbour", t, 57, [(n, a) for n, a, _ in FORM], seed=14, hall=2.7, tail=3.2)
    d.arc, d.light, d.sparkle = ((1, 0), (5, -0.4), (13, 0), (21, 0.6), (29, 0), (31, -2.2), (38, -1.6), (42, -0.4), (43, 1.1), (50, 1.1), (51, 0.9), (57, 0.5)), 5.0, 1.5
    s, bar, rng = d.seconds, t.bar, dice(86)

    # ---- the sailors' tune ----
    ask, reply = swell(six(QUESTION, bar(5), 0.74), 0.7, 0.15), swell(six(ANSWER, bar(9), 0.8), 0.3, 0.2)
    one = ask + reply
    d.tune = one
    d.log("fiddles", one)
    d.add("fiddles", bowed(one, Hand(t, 1, loose=0.005), s, players=2, bite=0.6), -18.8, cut=190, eq=((3300, -1.5, 0.8),), side=-0.12, hall=0.28, wood=0.08)
    d.add("lute with them", oud(one, Hand(t, 36, loose=0.004), s), -28, cut=150, side=0.25, hall=0.15, wood=0.12)
    d.add("ney", solo(reply, Hand(t, 2, late=0.005, loose=0.006), s, "ney", 77, -5), -22, cut=220, eq=((2600, -1.5, 0.8),), side=0.12, hall=0.3, wood=0.05, echo=0.1)
    d.add("flute", sing("flute", octave(ask[-1:] + reply, 12, 0.8), Hand(t, 3, loose=0.005), s, shake=(5.2, 0.16)), -28, cut=400, side=0.2, hall=0.4, echo=0.08)

    two = swell(six(AGAIN, bar(13), 0.82), 0.7, 0.12) + swell(six(HOME, bar(17), 0.88), 0.3, 0.15)
    d.log("violins", octave(two))
    d.add("violins", bowed(octave(two), Hand(t, 4, loose=0.005), s), -18.3, cut=220, eq=((3300, -2, 0.7),), side=-0.15, hall=0.32)
    d.add("low violins", bowed(two, Hand(t, 5, loose=0.006), s), -21.5, cut=190, side=0.12, hall=0.28)
    d.add("strings of the tune", santur(octave(two, 12, 0.8), Hand(t, 6, loose=0.004), s), -27.5, cut=300, side=0.3, hall=0.25, wood=0.1)
    # what the horns say to it
    say = six("r:3 D4:3 E4:3 F4:3 | E4:6 D4:3 C4:3 | A3:3 C4:3 D4:3 F4:3 | E4:6 C4:3 E4:3 | D4:6 G4:3 E4:3 | F4:3 D4:3 C4:3 A3:3 | r:3 F4:3 D4:3 B3:3 | C4:6 A3:3 r:3", bar(13), 0.62, bar=None)
    d.log("horn answer", say)
    d.add("horn answer", sing("horns", say, Hand(t, 7, loose=0.006), s, bite=0.7), -28, cut=90, eq=((900, -3, 0.8),), side=0.2, hall=0.35, ride=((13, -3), (17, 0), (20, 0)))

    # ---- the giant ----
    giant = six(GIANT, bar(21), 0.86)
    d.log("horns", octave(giant, -12))
    d.add("horns", sing("horns", [n._replace(beat=bar(21) - 1, length=1, pitch=57, force=0.7) for n in giant[:1]] + octave(giant, -12), Hand(t, 8, loose=0.006), s, bite=0.95), -20.5, cut=90, eq=((2400, 2, 0.8),), side=-0.14, hall=0.4)
    under = six("Bb3:6 D4:3 C4:2 Bb3:1 | A3:9 F3:3 | E3:3 G3:3 C4:6 | A3:9 F3:3 | Bb3:6 D4:3 D4:3 | F4:5 E4:1 C4:3 A3:3 | B3:6 C4:3 B3:2 A3:1 | C4:8 r:4", bar(21), 0.8)
    d.log("trombones", under)
    d.add("trombones", sing("trombones", under, Hand(t, 9, loose=0.006), s, bite=0.9), -24.5, cut=80, side=0.18, hall=0.35)
    d.add("high violins", bowed(giant, Hand(t, 10, loose=0.005), s, players=4, attack=0.03, bite=0.3), -21.5, cut=220, eq=((3200, -1.5, 0.7),), side=0.1, hall=0.35)
    spray = six("r:6 C5:.5 D5:.5 F5:.5 G5:.5 A5:.5 C6:.5 D6:1 C6:.5 A5:.5 G5:1", bar(22), 0.6) + six("r:3 D5:.5 E5:.5 G5:.5 A5:.5 C6:.5 D6:.5 E6:1 D6:.5 C6:.5 A5:1 G5:.5 A5:.5 C6:.5 A5:.5 G5:.5 E5:.5", bar(24), 0.6)
    spray += six("r:9 A5:.5 G5:.5 F5:.5 E5:.5 D5:.5 C5:.5", bar(26), 0.6) + six("r:3 A4:.5 C5:.5 D5:.5 E5:.5 G5:.5 A5:.5 C6:1 A5:.5 G5:.5 E5:1 r:3", bar(28), 0.7)
    d.log("spray", spray)
    d.add("spray", sing("flute", spray, Hand(t, 11, loose=0.004), s, legato=0.03), -28, cut=400, side=0.3, hall=0.4, echo=0.1)
    d.add("spray on strings", santur(spray, Hand(t, 12, loose=0.004), s), -28, cut=250, side=0.35, hall=0.3)

    # ---- the rowers, alone with their beat ----
    solo_run = six("r:3 D5:.5 C5:.5 A4:1 C5:1 D5:1 A4:.5 C5:.5 D5:1 E5:1 D5:.5 C5:.5 D5:1 | A4:1 r:2 G4:.5 A4:.5 C5:1 A4:1 G4:.5 E4:.5 G4:.5 A4:.5 G4:.5 E4:.5 D4:2 r:1", bar(29), 0.85)
    d.log("santur", solo_run)
    d.add("santur", santur(solo_run, Hand(t, 13, loose=0.005), s), -20.5, cut=200, side=0.25, hall=0.25, wood=0.1, echo=0.18)

    # ---- night ----
    calm, stars = swell(six(NIGHT, bar(31), 0.72), 0.5, 0.25), swell(six(STARS, bar(35), 0.8), 0.4, 0.25)
    d.log("duduk", calm + stars)
    d.add("duduk", solo(calm + [n._replace(force=n.force * 0.85) for n in stars], Hand(t, 14, late=0.012, loose=0.01), s, "duduk", 69, -4, cents=8, trem=(4.8, 0.2), scoop=0.6), -21.5, cut=130, eq=((2800, -2, 0.8),), side=-0.08, hall=0.42, wood=0.06, echo=0.14)
    d.add("voice", solo(stars, Hand(t, 15, late=0.01, loose=0.008), s, "aah", 53, -3, trem=(5.1, 0.2)), -24, cut=220, side=0.1, hall=0.55, echo=0.1)

    # ---- land in sight: the head of the tune, called from ship to ship ----
    calls = six("D4:2 A4:1 A4:6 r:3 | C4:2 G4:1 G4:6 r:3 | D4:2 A4:1 A4:3 C5:1 D5:1 E5:1 D5:3 | G4:2 D5:1 D5:3 E5:2 C5:1 r:3", bar(39), 0.75)
    d.log("calls", calls)
    d.add("calls", sing("horns", calls, Hand(t, 16, loose=0.006), s, bite=0.9), -23.5, cut=90, side=-0.2, hall=0.45, ride=((39, -2), (41, 0), (42, 1)))
    d.add("calls high", bowed(octave([n for n in calls if n.beat >= bar(41)]), Hand(t, 17, loose=0.005), s), -23.5, cut=220, side=0.12, hall=0.35)

    # ---- the theme of the whole game, with everybody ----
    pick = bar(43) - 1
    big = swell(rolled(phrase(THEME.split("|", 1)[0], pick, 0.85)), 0.6, 0.1) + swell(rolled(phrase(THEME.split("|", 1)[1], bar(43), 0.92, bar=4)), 0.5, 0.12)
    finale = swell(six(ANSWER, bar(51), 0.92), 0.4, 0.1) + six("F5:3 E5:2 D5:1 E5:3 G5:3 | A5:5 G5:1 E5:3 C5:3 | D5:10 r:2", bar(55), 0.95)
    everybody = big + finale
    d.log("violins", octave(big) + octave([n for n in finale if n.beat < bar(55)]) + [n for n in finale if n.beat >= bar(55)])
    d.add("tutti violins", bowed(octave([n for n in everybody if n.beat < bar(55)]) + [n for n in finale if n.beat >= bar(55)], Hand(t, 18, loose=0.005), s, players=4), -17.5, cut=220, eq=((3300, -3, 0.7),), side=-0.12, hall=0.26)
    d.add("tutti low violins", bowed([n for n in everybody if n.beat < bar(55)] + octave([n for n in finale if n.beat >= bar(55)], -12), Hand(t, 19, loose=0.006), s), -22, cut=190, side=0.1, hall=0.24)
    d.add("tutti horns", sing("horns", [n._replace(force=min(n.force, 0.95), pitch=n.pitch - (12 if n.beat >= bar(51) else 0)) for n in everybody], Hand(t, 20, loose=0.006), s), -21.5, cut=90, side=0.14, hall=0.32, ride=((43, 0), (50.9, 0), (51, -1.5)))
    d.add("trumpet", sing("trumpet", [n._replace(force=0.8) for n in everybody if n.beat >= bar(47) - 1.01 and n.pitch >= 62], Hand(t, 21, loose=0.006), s, bite=0.8), -25, cut=300, top=6500, side=0.22, hall=0.45)
    # and into its long tones the sailors throw their own
    throw = six("r:9 A4:1 C5:1 D5:1 | E5:3 r:9", bar(44), 0.8) + six("D5:2 A5:1 A5:3* G5:1 A5:1 G5:1 r:3", bar(46), 0.85) + six("D5:2 A5:1 A5:3* G5:1 A5:1 C6:1 A5:3", bar(50), 0.9)
    d.log("throw", throw)
    d.add("throw", solo(throw, Hand(t, 22, late=0.004, loose=0.006), s, "ney", 77, -5), -25.5, cut=300, side=0.25, hall=0.3, echo=0.1)
    d.add("throw on strings", santur(throw, Hand(t, 23, loose=0.004), s), -27.5, cut=250, side=0.35, hall=0.15, wood=0.1)

    # ---- voices ----
    chant = "Bb3+D4+F4:12 | A3+C4+F4:12 | G3+C4+E4:12 | A3+D4+F4:12 | Bb3+D4+F4:12 | C4+F4+A4:12 | B3+D4+G4:12 | A3+C4+E4:9 r:3"
    d.add("choir 21", section(sung(chant, bar(21), t, 0.8), s, 52, late=0.03), -24.5, cut=180, top=7000, width=1.4, hall=0.5)
    crowd = "A3+D4+F4:12 | A3+C4+E4:12 | G3+C4+E4:12 | A3+D4+F4:6 G3+C4+E4:6 | Bb3+D4+F4:12 | A3+C4+E4:12 | A3+C4+F4:6 G3+C4+E4:6 | A3+D4+F4:12"
    d.add("choir 43", section(sung(crowd, bar(43), t, 0.7), s, 52, late=0.03), -28, cut=180, top=7000, width=1.4, hall=0.5)
    crowd = "Bb3+D4+F4:6 G3+C4+E4:6 | A3+D4+F4:6 A3+C4+F4:6 | A3+D4+F4:6 Bb3+D4+F4:6 | G3+C4+E4:6 A3+D4+F4:6 | Bb3+D4+F4:6 C4+E4+G4:6 | D4+F4+A4:6 C4+E4+G4:6 | D4+A4+D5:12"
    d.add("choir 51", section(sung(crowd, bar(51), t, 0.75), s, 52, late=0.03), -27.5, cut=180, top=7000, width=1.4, hall=0.5)
    # hauling together: a low cry on each pull
    ho = [n for b in (29, 30, 39, 40, 41, 42) for x in ((0, 2) if b != 42 else (0, 1, 2)) for n in six("D3:1.4/", bar(b) + x, 0.9 if x == 0 else 0.75, bar=None)]
    d.add("rowers", solo(ho, Hand(t, 24, loose=0.012), s, "aah", 53, -4, voices=5, scoop=1.4), -26, cut=110, hall=0.25, wood=0.25)
    d.add("rowers high", solo(octave(ho, 7), Hand(t, 25, loose=0.012), s, "aah", voices=4, scoop=1.4), -29, cut=150, hall=0.25, wood=0.25)

    # ---- the riff, the chop, the bass, the hammer ----
    riff = []
    for b in list(range(1, 31)) + list(range(39, 56)):
        some = CHORDS[b - 1].split()
        if b in TURNS:
            a, c, e = PAD[some[-1]].split()[:3] if some[-1] not in ("F", "Gm", "G") else (EIGHT[some[-1]], FIFTH[some[-1]], EIGHT[some[-1]])
            riff += row(PULL[some[0]], bar(b), force=0.44) + row(f"{a}! . {c}! . {e}! {c}", bar(b) + 2, force=0.46)
        elif len(some) == 2:
            riff += row(PULL[some[0]], bar(b), force=0.44) + row(PULL[some[1]], bar(b) + 2, force=0.44)
        else:
            riff += row(PULL[some[0]], bar(b), force=0.44) + row(CREST if some[0] == "Dm" and b % 2 == 0 else BACK[some[0]], bar(b) + 2, force=0.44)
    riff += row("D3! . A3 D4! E4 F4 C3! . G3 C4! . C4", bar(56), force=0.6) + six("D3+A3+D4:8!", bar(57), 0.65, bar=None)
    d.log("oud", riff)
    d.add("oud", oud(riff, Hand(t, 26, late=0.002, loose=0.005), s), -21.5, cut=85, eq=((250, -2, 0.9), (2800, 2, 0.9)), side=-0.3, width=0.8, hall=0.08, wood=0.18,
          ride=((1, 3), (4.9, 3), (5, -2), (12.9, -2), (13, -4.5), (28.9, -4.5), (29, 1), (30.9, 1), (39, -3), (43, -7), (55.9, -7), (56, 0)))
    skeleton = [n._replace(length=0.3, force=n.force * 1.1) for n in riff if n.beat < bar(31) and round(n.beat % 1 * 3) in (0, 2) and round(n.beat % 4) != 3]
    d.add("plucked celli", strokes("celliPizz", octave([n for n in skeleton if n.pitch >= 48], -12), Hand(t, 37, loose=0.004), s, ring=0.35, spread=0.2), -26.5, cut=60, side=-0.1, hall=0.15, wood=0.12, ride=((1, 1), (4.9, 1), (5, -1), (21, -3), (29, 1)))
    chop = [n for b, beat, k, c in list(halves(3, 30)) + list(halves(41, 55)) for i in range(k) if (beat + i) % 2 for x, f in ((0, 0.6), (2 / 3, 0.38)) for n in phrase("+".join(PAD[c].split()[1:4]) + ":.22", bar(b) + beat + i + x, f)]
    d.add("guitar", guitar(chop, Hand(t, 27, late=0.004, loose=0.005), s, roll=0.012), -26.5, cut=140, eq=((300, -2, 0.8), (2500, 2, 0.8)), side=0.32, hall=0.1, wood=0.15, ride=((3, 0), (13, -1), (21, -3), (29, 0), (43, -3), (55, -3)))

    low = []
    course = list(halves(3, 56))
    for i, (b, beat, n, c) in enumerate(course):
        r, f, e, to = ROOT[c], FIFTH[c], EIGHT[c], TOWARDS[course[i + 1][3] if i + 1 < len(course) else "Dm"]
        if 31 <= b <= 38:
            low += phrase(f"{r}:{n}", bar(b) + beat, 0.6)
        elif b in TURNS and beat + n == 4:
            low += six((f"{r}:2.6! r:2.4 {r}:1 " if n == 4 else "") + f"{r}:1.6! r:.4 {f}:1.6! r:.4 {to if to != r else e}:1.6! r:.4", bar(b) + beat, 0.75, bar=None)
        elif b == 28:
            low += six(f"{r}:2.6! r:2.4 {r}:1 {r}:1.8", bar(b), 0.8, bar=None)
        elif n == 2:
            low += six(f"{r}:2.6! r:.4 {f}:1.7 r:.3 {to if beat and to != r else r}:1", bar(b) + beat, 0.75, bar=None)
        elif 21 <= b <= 27 or b >= 43:
            low += six(f"{r}:1.8! r:.2 {r}:1 r:2 {r}:1 {e}:1.8 r:.2 {f}:1 r:2 {to if to != r else f}:1", bar(b), 0.75, bar=None)
        else:
            low += six(f"{r}:2.6! r:2.4 {r}:1 {e}:1.8 r:.2 {f}:1 r:2 {f}:1" if b % 2 else f"{r}:2.6! r:2.4 {r}:1 {e}:1.8 r:.2 {e}:1 {f}:1.6 r:.4 {to if to != r else f}:1", bar(b), 0.75, bar=None)
    low += six("D2:11", bar(57), 0.85, bar=None)
    d.log("bass", low)
    d.add("bass", bass(low, Hand(t, 28, late=0.004, loose=0.003), s), -21.5, cut=38, top=900, eq=((75, 1, 0.8), (260, -2, 0.8)), width=0.2, ride=((3, 0), (31, -3), (38.9, -3), (39, 0)))

    hammer = []
    for b, beat, n, c in list(halves(21, 27)) + list(halves(39, 55)):
        for x in range(beat, beat + n, 2):
            hammer += row(TWOS[c] if b in TURNS and x == 2 else HAMMER[c], bar(b) + x, 0.9, 0.55)
    hammer += [n._replace(beat=n.beat + 1 / 6, force=n.force * 0.6) for n in hammer if n.beat >= bar(43)]
    hammer += row("D3! . A2 D3! E3 F3 C3! . G2 C3! . C3", bar(56), 0.9, 0.7) + row("D3!", bar(57), 2, 0.8)
    d.log("celli", hammer)
    d.add("spiccato", strokes("spiccato", hammer, Hand(t, 29, loose=0.004), s, ring=0.12, spread=0.3), -24, cut=70, eq=((2200, 2, 0.8),), side=0.2, hall=0.2, ride=((21, 0), (28, 0), (39, -3), (43, -1.5), (50.9, -1.5), (51, -3), (55.9, -3), (56, 0.5)))

    counter = six("F3:6 A3:6 | E3:6 G3:3 E3:3 | F3:6 D3:6 | E3:6 A3:6 | F3:3 D3:3 G3:6 | A3:6 F3:3 C3:3 | F3:6 G3:3 B3:3 | C4:3 A3:3 D3:5 r:1", bar(13), 0.6)
    counter += six("A3:6 F3:3 G3:3 | A3:6 C4:3 B3:3 | C4:6 G3:3 E3:3 | F3:6 E3:3 G3:3 | F3:6 D3:3 F3:3 | E3:6 A3:3 C4:3 | A3:6 G3:6 | F3:6 A3:6", bar(43), 0.72)
    d.log("low strings", counter)
    d.add("celli", sing("celli", counter, Hand(t, 30, loose=0.006), s), -24.5, cut=60, side=0.18, hall=0.3)
    roots = [n for b, beat, k, c in list(halves(21, 27)) + list(halves(43, 56)) for n in phrase(f"{ROOT[c] if c not in ('F', 'G') else EIGHT[c]}:{k}", bar(b) + beat, 0.75)] + phrase("A1:3", bar(28), 0.75) + phrase("D2:3.6", bar(57), 0.9)
    d.add("tuba", sing("tubas", roots, Hand(t, 31), s), -27.5, cut=35, top=1500, hall=0.2)
    d.add("low brass", sing("trombones", six("D3+A3:11", bar(57), 0.85, bar=None) + [n for b, beat, k, c in halves(43, 56) for n in phrase("+".join(PAD[c].split()[1:3]) + f":{k}", bar(b) + beat, 0.7)], Hand(t, 32, loose=0.006), s, bite=0.8), -29, cut=80, top=2500, side=-0.2, hall=0.25)

    # ---- the ground under it ----
    d.add("pad", cloud(held([(b + beat / 4, n / 4, PAD[c], 0.55) for b, beat, n, c in halves(5, 57)], t), s, 2, open_to=1700, closed=400, rise=0.5, fall=1.2), -31, cut=120, eq=((300, -2, 0.8),), hall=0.2, ride=((5, 0), (30, 0), (31, 3), (38, 3), (39, 0)))
    warm = [n for b, beat, k, c in list(halves(9, 12)) + list(halves(21, 28)) + list(halves(31, 38)) + list(halves(41, 57)) for n in phrase("+".join(PAD[c].split()[1:4]) + f":{k}", bar(b) + beat, 0.5)]
    d.add("violas", sing("violas", warm, Hand(t, 33, loose=0.008), s, bite=0.3), -28, cut=150, width=1.3, hall=0.35, ride=((9, -2), (21, 0), (31, 1), (43, 0)))
    waves = []
    for b, beat, k, c in halves(31, 38):
        a = PAD[c].split()
        for i, j in enumerate([0, 1, 2, 3, -1, 3, 2, 3, -1, 3, 2, 1]):
            waves += phrase(f"{a[j]}:{0.9 if i else 1.6}", bar(b) + i / 3, 0.6 if i == 0 else 0.5 if i % 3 == 0 else 0.4)
    runs = [n for b, x, text in ((20, 3, "A3 C4 D4 E4 G4 A4 C5 D5 E5 G5 A5 C6"), (30, 3, "D3 G3 A3 C4 D4 G4 A4 C5 D5 G5 A5 D6"), (42, 2, "A2 C3 D3 E3 G3 A3 C4 D4 E4 G4 A4 C5 D5 E5 G5 A5 C6 D6"), (56, 3, "C3 E3 G3 C4 D4 E4 G4 C5 D5 E5 G5 C6")) for i, p in enumerate(text.split()) for n in phrase(f"{p}:.5", bar(b) + x + i / 12, 0.4 + 0.025 * i)]
    d.log("harp", waves)
    d.add("harp", harp(waves + runs + phrase("D3+A3+D4+A4+D5:4", bar(57), 0.7), Hand(t, 34, loose=0.006), s), -24, cut=80, side=-0.25, width=1.2, hall=0.3, echo=0.12, ride=((20, -3), (30, -3), (31, 0), (39, 0), (42, -1), (57, -1)))
    d.add("glockenspiel", strokes("glockenspiel", [n._replace(pitch=n.pitch + 12, force=0.42) for n in giant + big + finale if n.length >= 0.9 and n.pitch >= 64 and n.pitch + 12 <= 93], Hand(t, 35), s, ring=1.2), -33.5, cut=700, side=-0.3, hall=0.4)

    percussion(d, t, s, rng)
    return d


def percussion(d, t, s, rng):
    """Great drums row, two pulls to a bar; tabla and frame drum run between them. Every fourth bar ends in 2 2 2 against the 3 3."""
    bar = t.bar
    row_on, row_hard = ["O'....oO..h..", "O'....oO..hoo"], ["O'.oh.oO'.oh.o", "O'.oh.oO'.ohoo"]
    twos, storm = "O'....oO'.O'.O'.", "O'...o.h...o.O'.ooO'.ooO'ohh"
    great = groove(row_on, 1, 12, t, rng, [twos], step=1 / 3) + groove(row_hard, 13, 19, t, rng, [twos], step=1 / 3, level=0.92) + groove(["O'....oO'....."], 20, 20, t, rng, step=1 / 3)
    great += groove(row_hard, 21, 23, t, rng, step=1 / 3) + groove([storm], 24, 24, t, rng, step=1 / 6) + groove(row_hard, 25, 27, t, rng, step=1 / 3) + groove(["O'.oh.oO'.O'.O'."], 28, 28, t, rng, step=1 / 3) + groove(["O'..h.oO'..hoo", "O'.o..oO'....."], 29, 30, t, rng, step=1 / 3)
    great += groove(["O'.....O....."], 39, 40, t, rng, step=1 / 3, level=0.8) + groove(["O'..h..O'..h.o"], 41, 41, t, rng, step=1 / 3) + groove(["O'.o.o.O'.o.o.O'ohohoO'....."], 42, 42, t, rng, step=1 / 6)
    great += groove(row_hard, 43, 50, t, rng, ["O'.oh.oO'oohhh"], step=1 / 3) + groove(row_hard, 51, 53, t, rng, step=1 / 3) + groove([storm], 54, 54, t, rng, step=1 / 6) + groove(["O'.oh.oO'.oh.o", "O'....oO'..O'.o"], 55, 56, t, rng, step=1 / 3) + [(bar(57), "O", 1.0)]
    great = [x for x in great if not bar(42) + 2.99 < x[0] < bar(43) - 0.01]
    deep = [(bar(b) + x, "B", f) for b, x, f in ((1, 0, 0.9), (5, 0, 0.8), (13, 0, 0.9), (17, 0, 0.7), (21, 0, 1), (23, 0, 0.7), (25, 0, 0.95), (27, 0, 0.7), (28, 2, 0.9), (29, 0, 0.9), (31, 0, 0.6), (33, 0, 0.4), (35, 0, 0.55), (37, 0, 0.4),
                                                      (43, 0, 1), (45, 0, 0.8), (47, 0, 1), (49, 0, 0.8), (51, 0, 1), (53, 0, 0.8), (55, 0, 0.95), (55, 2, 0.95), (56, 0, 0.9), (56, 2, 0.9), (57, 0, 1))]
    d.add("great drums", tuned(great, Hand(t, 42, loose=0.004), s, -2.3, sides={"o": -0.25, "h": 0.3, "O": 0.1}), -21.5, "beat", cut=44, hall=0.26, wood=0.08)
    d.add("bass drum", beaten(deep, Hand(t, 49, loose=0.003), s), -27, "beat", cut=32, hall=0.35)
    d.add("boom", boom([(float(t.at(bar(b))), f) for b, f in ((1, 0.7), (21, 0.9), (43, 1), (47, 0.7), (51, 0.9), (57, 1))], s), -34, "beat", cut=25, top=200)

    walk, full = ["G'...k.N.t.k.G.t.k.N...tk", "G'...k.N.t.kGG...k.N.tktk"], ["G'.tk.kN.t.kgG.tk.kN.tkG.", "G'.tk.kN.tkGtG.U.tkN.tktk"]
    turn, light = ["G'.tk.kN.t.kgN.tkN.tkN.tk", "G'...N...N...tktktkNkNkNk"], ["g'.....t...k...U...t...k.", "g'.....t...k.U.......t.k."]
    tabla = groove(walk, 1, 12, t, rng, turn, step=1 / 6) + groove(full, 13, 27, t, rng, turn, step=1 / 6) + groove(["G'.tk.kN.t.kgG...N...N...", "G'.tk.kN.tkGtN.tkN.tkN.tk", "G'.tk.kN.tk..G..........."], 28, 30, t, rng, step=1 / 6)
    tabla += groove(light, 31, 38, t, rng, step=1 / 6) + groove(walk, 39, 41, t, rng, step=1 / 6, build=0.2) + groove(["G'.tktkN.tktkNkNkNk......"], 42, 42, t, rng, step=1 / 6) + groove(full, 43, 55, t, rng, turn, step=1 / 6, build=0.1) + groove(["G'.tk.kN.t.kgG...k.N.NkNk"], 56, 56, t, rng, step=1 / 6)
    tabla = [x for x in tabla if x[0] >= 0.99] + [(bar(57), "G", 1.0)]
    d.add("tabla", tuned(tabla, Hand(t, 40, loose=0.004), s, -1.2, sides={"N": 0.16, "t": 0.2, "k": 0.1, "U": 0.12}), -21.5, "beat", cut=55, eq=((3500, 1.5, 0.8),), wood=0.12, hall=0.05)

    frame = groove(["D'..T.kD.DT.k", "D'..T.kD.kTkT"], 1, 30, t, rng, ["D'..T.kD.T.T."], step=1 / 3) + groove(["D'.....T..D.."], 31, 38, t, rng, step=1 / 3, level=0.75) + groove(["D'..T.kD.DT.k", "D'..T.kD.kTkT"], 39, 56, t, rng, ["D'..T.kD.T.T."], step=1 / 3)
    d.add("frame drum", drum([(b, c.upper(), f) for b, c, f in frame if not bar(42) + 2.99 < b < bar(43) - 0.01], Hand(t, 41, loose=0.005), s, {"D": -0.05, "T": 0.1, "K": -0.2}), -24, "beat", cut=45, wood=0.2, hall=0.05)
    kick = groove(["K'....KK.....", "K'.K..KK....K"], 13, 27, t, rng, step=1 / 3) + groove(["K'....KK.....", "K'.K..KK....K"], 43, 56, t, rng, step=1 / 3) + [(bar(57), "K", 1.0)]
    d.add("kick", beaten(kick, Hand(t, 47, loose=0.002), s), -26, "beat", cut=38, top=3500)

    seeds = [(bar(b) + i / 6, "H", (0.5, 0, 0.32, 0.2, 0.6, 0.24 if b < 13 else 0.32)[i % 6]) for b in list(range(3, 29)) + list(range(41, 57)) for i in range(24) if i % 6 != 1 and not (b == 42 and i > 17)]
    seeds += [(bar(b) + x, "H", f) for b in range(31, 41) for x, f in ((1, 0.35), (1 + 2 / 3, 0.25), (3, 0.42), (3 + 2 / 3, 0.28))]
    d.add("gourd", drum(seeds, Hand(t, 44, late=0.003, loose=0.004), s, {"H": 0.5}), -30.5, "beat", cut=600, top=11000, wood=0.12)
    bell = groove(["c'.c.cc.c.c.c"], 13, 20, t, rng, step=1 / 3, level=0.8) + groove(["c'.c.cc.c.c.c"], 29, 30, t, rng, step=1 / 3) + groove(["c'.c.cc.c.c.c"], 51, 55, t, rng, step=1 / 3, level=0.8)
    d.add("claves", beaten(bell, Hand(t, 48, loose=0.004), s, {"c": -0.4}), -33.5, "beat", cut=400, top=7000, wood=0.3, hall=0.1)
    after = [(bar(b) + x, f) for b in list(range(17, 28)) + list(range(43, 56)) for x, f in ((1, 0.7), (3, 0.8))]
    d.add("small bronze", drum([(bar(b) + x, "J", f) for b in list(range(9, 28)) + list(range(43, 56)) for x, f in ((1, 0.6), (3, 0.7))], Hand(t, 45, loose=0.005), s, {"J": -0.45}), -31, "beat", cut=900, top=11000, wood=0.15, hall=0.1)
    d.add("claps", drum([(b, "C", f) for b, f in after] + [(bar(30) + x, "C", 0.8) for x in (1, 3)] + [(bar(29) + x, "C", 0.8) for x in (1, 3)], Hand(t, 46, late=0.004, loose=0.005), s), -28.5, "beat", cut=350, top=8000, wood=0.35, hall=0.12)

    metal = [(bar(b), "S", f) for b, f in ((13, 0.5), (21, 0.8), (43, 0.95), (51, 0.6), (57, 0.8))] + [(bar(b), "C", f) for b, f in ((21, 0.75), (25, 0.55), (43, 0.9), (47, 0.7), (51, 0.8), (55, 0.7), (57, 0.95))] + [(bar(b), "y", f) for b, f in ((31, 0.6), (33, 0.4), (35, 0.6), (37, 0.4))]
    d.add("cymbals", beaten(metal, Hand(t, 43), s, {"C": 0.25, "S": -0.2, "y": 0.4}), -30.5, "beat", cut=250, hall=0.3)
    d.add("riser", riser([(float(t.at(bar(b) - n)), float(t.at(bar(b) - stop)), f) for b, n, stop, f in ((21, 4, 0, 0.8), (43, 9, 1, 1), (51, 3, 0, 0.5))], s), -36, "beat", hall=0.2)
