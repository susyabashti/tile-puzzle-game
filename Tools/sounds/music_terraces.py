"""Water on the Terraces: the gardens of Babylon. A dance in seven on D, one long step and two short ones (3+2+2). A beat is an eighth, 252 a minute.
A dulcimer and a harp play a figure that falls from step to step like the water. Oboe and ney sing a tune that leaps up a fourth and tumbles
down again, women answer, the violins open the garden, one reed is alone at night, and the main theme comes home in seven."""
import re

import numpy as np

from kit import FLUID, dice, low as dull
from music_band import bass, blend, cloud, harp, held, oud, picked, sampled, section, solo, struck
from music_desk import Desk, Hand, Note, Time, midi, moved, phrase, steps, swell
from music_drums import drum, pause
from music_hall import DRUMS, LOUD, beaten, boom, riser, sing, strokes
from music_overture import SKY, THEME

# The tune. Its idea is short-long and a leap (A D), then three quick tones down and a long one. It steps down once, climbs to F and falls home.
TUNE = ("A4:1 D5:2* D5:1 C5:1 D5:2 | E5:1 D5:1 C5:1 A4:4% | G4:1 C5:2* C5:1 A4:1 C5:2 | D5:1 C5:1 A4:1 G4:4 | "
        "A4:1 D5:2* D5:1 C5:1 D5:2 | E5:1 F5:2! E5:1 D5:1 C5:2 | A4:1 C5:1 A4:1 G4:2* E4:2 | D4:5 r:2")
# The second time it turns to the light in the middle and leaps up at the end.
TURNED = TUNE.replace("D5:1 C5:1 A4:1 G4:4", "D5:1 E5:1 D5:1 B4:2* G4:2").replace("D4:5 r:2", "D4:3 A4:2 D5:2")
TUNE_CHORDS = ["Dm", "Am", "C", "G", "Bb", "F", "Am", "Dm"]
# A second voice under it, in thirds and sixths.
UNDER = ("F4:1 A4:2 A4:1 G4:1 A4:2 | C5:1 B4:1 A4:1 E4:4 | E4:1 G4:2 G4:1 F4:1 G4:2 | B4:1 A4:1 F4:1 D4:4 | "
         "F4:1 Bb4:2 Bb4:1 A4:1 Bb4:2 | C5:1 A4:2 C5:1 Bb4:1 A4:2 | E4:1 A4:1 E4:1 E4:2 C4:2 | A3:5 r:2")
# The women answer with long tones.
ANSWER = "D5:5/ C5:1 D5:1 | E5:3 G5:4/ | E5:1 D5:1 C5:1 A4:4 | A4:5 r:2 | D5:5/ C5:1 D5:1 | F5:3* C5:4 | D5:1 C5:1 D5:1 Bb4:2* G4:2 | A4:5 r:2"
ANSWER_CHORDS = ["Bb", "C", "Am", "Dm", "Bb", "F", "Gm", "A"]
# The second tune: two bars are one breath.
WIDE = ("D5:5 A4:2 | F5:3 E5:4 | C5:3 D5:2 E5:2 | A4:7 | D5:5 A4:2 | G5:3 E5:4 | D5:3 E5:2 F5:2 | E5:7 | "
        "F5:5 C5:2 | A5:3! G5:4 | E5:3 F5:2 G5:2 | C5:7 | D5:5 A4:2 | F5:3 D5:4 | E5:2 D5:1 C5:2 E5:2 | D5:5 r:2")
WIDE_CHORDS = ["Bb", "C", "Am", "Dm", "Bb", "C", "Gm", "A", "F", "C", "Am", "F", "Bb", "Gm", "Am", "Dm"]
# What the celli sing against it: they move when it rests.
AGAINST = ("F3:3 G3:2 A3:2 | G3:5 C4:2 | A3:3 B3:2 C4:2 | D4:3 C4:1 A3:1 F3:2 | F3:3 G3:2 A3:2 | C4:5 G3:2 | Bb3:3 C4:2 D4:2 | E4:3 D4:1 C4:1 A3:2 | "
           "A3:3 C4:4 | E4:3 C4:4 | C4:3 A3:2 E4:2 | F4:3 E4:1 C4:1 A3:2 | F3:3 D4:4 | Bb3:3 G3:4 | A3:3 C4:2 A3:2 | F3:3 A3:2 D4:2")
NIGHT = ("A4:5% D5:2/ | C5:1 D5:1 C5:1 A4:4% | Bb4:2 A4:1 G4:2 F4:1 G4:1 | A4:7~ | D5:5/ C5:1 Bb4:1 | C5:2* A4:1 G4:4 | A4:3 G4:1 F4:1 E4:1 F4:1 | E4:5 r:2 | "
         "D4:1 E4:1 F4:1 A4:4* | Bb4:3 D5:2/ C5:1 Bb4:1 | A4:2% G4:1 F4:1 E4:1 C#4:1 E4:1 | D4:5 r:2")
NIGHT_CHORDS = ["Dm", "Dm", "Bb", "A", "Gm", "C", "F", "A", "Dm", "Gm", "A", "Dm"]
# The first bar of the tune climbs a step each time, back into the light.
CLIMB = "D4:1 G4:2 G4:1 F4:1 G4:2 | E4:1 A4:2 A4:1 G4:1 A4:2 | F4:1 Bb4:2 Bb4:1 A4:1 Bb4:2 | G4:1 C5:2 C5:1 D5:1 E5:2"

FORM = [("water", 1, 4), ("tune on the reeds", 5, 12), ("the women answer", 13, 20), ("tune with strings", 21, 28), ("the garden", 29, 44), ("water", 45, 48), ("night", 49, 60), ("gathering", 61, 64),
        ("tune, everybody", 65, 72), ("theme, everybody", 73, 80), ("sky, everybody", 81, 88), ("home", 89, 94)]
CHORDS = (["Dm", "C2", "Dm", "C2"] + TUNE_CHORDS + ANSWER_CHORDS + TUNE_CHORDS + WIDE_CHORDS + ["Dm", "C2", "Dm", "A"] + NIGHT_CHORDS + ["Gm", "Am", "Bb", "C"] + TUNE_CHORDS
          + ["Dm", "Am", "C", "Dm", "Bb", "Am", "F C", "Dm"] + ["Bb", "C", "Dm", "F", "Bb", "C", "Gm A", "Dm"] + ["Bb", "F", "Am", "Bb", "Am", "Dm"])

# The figure of the piece, sixteenths: x.xx.x x.x. xxx. over each chord, and its second bar, which falls to the ground and jumps up again.
HOOK = {
    "Dm": "D5! . A4 C5 . A4 D5! . C5 . A4! G4 A4 .", "C2": "C5! . G4 A4 . G4 F4! . E4 . D4! . E4 G4", "Am": "C5! . A4 B4 . A4 C5! . A4 . G4! E4 G4 .", "C": "C5! . G4 A4 . G4 C5! . D5 . C5! A4 G4 .",
    "G": "B4! . G4 A4 . G4 D5! . B4 . A4! G4 D4 .", "Bb": "D5! . Bb4 C5 . Bb4 D5! . C5 . Bb4! A4 F4 .", "F": "C5! . A4 G4 . A4 C5! . A4 . G4! F4 A4 .", "Gm": "D5! . Bb4 A4 . Bb4 G4! . A4 . Bb4! A4 G4 .",
    "A": "E5! . A4 C5 . A4 D5! . C5 . A4! G4 E4 .", "F C": "C5! . A4 G4 . F4 C5! . G4 . E4! G4 A4 .", "Gm A": "D5! . Bb4 A4 . G4 E5! . D5 . C5! A4 E4 .",
}
VOICES = {"Dm": "D3 A3 D4 F4 A4 D5", "Am": "A2 E3 A3 C4 E4 A4", "C": "C3 G3 C4 E4 G4 C5", "G": "G2 D3 G3 B3 D4 G4", "Bb": "Bb2 F3 Bb3 D4 F4 Bb4", "F": "F2 C3 A3 C4 F4 A4", "Gm": "G2 D3 G3 Bb3 D4 G4", "A": "A2 E3 A3 D4 E4 A4"}
CLOSE = {"Dm": "A3 D4 F4", "Am": "A3 C4 E4", "C": "G3 C4 E4", "G": "G3 B3 D4", "Bb": "F3 Bb3 D4", "F": "F3 A3 C4", "Gm": "G3 Bb3 D4", "A": "A3 D4 E4"}
# The recorded tabla sings an Eb. Here its skins are let down to the D of the piece, and its soft deep stroke is drawn up to A.
DRUMS |= {new: (DRUMS[old][0], tone, *DRUMS[old][2:]) for new, old, tone in (("n", "N", -1.15), ("u", "U", -1.22), ("q", "g", 3.18))}
ROOT = {"Dm": "D2", "Am": "A1", "C": "C2", "G": "G1", "Bb": "Bb1", "F": "F1", "Gm": "G1", "A": "A1"}


def bend(notes):
    """A tune in four becomes one in seven: the first half of a bar gets three eighths, the second twice two."""
    def seven(beat):
        return beat // 4 * 7 + float(np.interp(beat % 4, (0, 1, 1.5, 2, 2.5, 3, 3.5, 4), (0, 1, 2, 3, 4, 5, 6, 7)))
    return [n._replace(beat=seven(n.beat), length=seven(n.beat + n.length) - seven(n.beat)) for n in notes]


# How late a new tone of the recorded players is heard, in seconds, measured on the tune.
EARLY = {"oboe": 0.028, "flute": 0.028, "clarinet": 0.030, "violins": 0.034, "violas": 0.038, "celli": 0.036, "horns": 0.032, "trumpet": 0.026, "tubas": 0.030}


def play(kind, notes, t, seed, seconds, **how):
    """A recorded player in a quick dance: he begins sooner by as much as he is heard late, and a tone that comes twice is played anew."""
    notes, eighth = sorted(notes), 60 / t.bpm
    out = []
    for n in notes:
        again = any(m.pitch == n.pitch and abs(m.beat - n.beat - n.length) < 0.01 for m in notes)
        out.append(n._replace(beat=n.beat - (EARLY[kind] + 0.012) / eighth, length=n.length - (0.3 if again else 0)))
    return sing(kind, out, Hand(t, seed, late=0.012, loose=0.003), seconds, **how)


def dulcimer(notes, hand, seconds):
    """The santur of the band with felt on its strings, so that quick figures stay clear."""
    e = picked(notes, hand)
    return blend((struck(e, "santur", seconds, 0.5, 0.45), 0), (dull(sampled(e, 15, seconds, FLUID, hold=0.35), 5000), -4))


def dance(book, first, last, time, rng, turns=(), every=4, level=1.0, build=0.0):
    """As `groove`, but fourteen sixteenths to a bar, and the three steps of the dance are leant on."""
    out = []
    for b in range(first, last + 1):
        i = b - first
        text = turns[(i // every) % len(turns)] if turns and i % every == every - 1 else book[i % len(book)]
        marks = re.findall(r"([A-Za-z.])([',]?)", text.replace(" ", ""))
        assert len(marks) == 14, text
        for k, (letter, mark) in enumerate(marks):
            if letter != ".":
                f = LOUD.get(letter, 0.6) * {"'": 1.25, ",": 0.65, "": 1}[mark] * (1.12 if k in (0, 6, 10) else 0.98 if k % 2 == 0 else 0.86)
                out.append((time.bar(b) + k / 2, letter, float(np.clip(f * level * (1 + build * (i / max(last - first, 1) - 0.5)) * rng.uniform(0.93, 1.07), 0.05, 1))))
    return out


def spans(*parts):
    """(bar, beat, beats, chord) for every chord in some (first, last) bars; two chords in a bar take three and four beats."""
    for first, last in parts:
        for b in range(first, last + 1):
            some = CHORDS[b - 1].replace("C2", "C").split()
            yield from [(b, 0, 7, some[0])] if len(some) == 1 else [(b, 0, 3, some[0]), (b, 3, 4, some[1])]


def waves(bar, parts, orders, step, length, force):
    """Broken chords that go up and down like water: numbers count the tones of `VOICES` from below."""
    out = []
    for b, beat, n, c in spans(*parts):
        tones = [midi(p) for p in VOICES[c].split()]
        for k, o in enumerate(orders[b % len(orders)]):
            at = k * step
            if o != "." and beat <= at < beat + n:
                out.append(Note(bar(b) + at, tones[int(o)], length, force * (1.2 if at in (0, 3, 5) else 0.9)))
    return out


def run(end, beats, bottom, top, force, step=1 / 3):
    """The harp sweeps up to a moment through the tones of the game."""
    ladder = [p for p in range(midi(bottom), midi(top) + 1) if p % 12 in (0, 2, 4, 7, 9)]
    k = int(beats / step)
    return [Note(end - beats + i * step, ladder[int(round(i / (k - 1) * (len(ladder) - 1)))], step * 3, force * (0.5 + 0.5 * i / k)) for i in range(k)]


def octave(notes, force=1.0, tones=12):
    """The same tones an octave higher, or by so many `tones`, and stronger or softer."""
    return [n._replace(pitch=n.pitch + tones, force=min(n.force * force, 1)) for n in notes]


def make():
    """Puts the whole piece on the desk."""
    t = Time(252, 7, ((1, 1), (48, 1), (49, 0.95), (60, 0.95), (62, 1), (92, 1), (93, 0.97), (93.7, 0.86), (94, 0.8)), (0, 0.007), unit=0.5)
    d = Desk("terraces", t, 94, [(n, a) for n, a, _ in FORM], seed=12, hall=2.4, echo=2, tail=3.5)
    d.arc, d.light, d.sparkle = ((1, 0), (5, -0.5), (21, 0), (29, 0.2), (45, 0), (49, -2), (61, -1), (65, 0.4), (73, 1), (81, 1.2), (89, 0.6), (94, 0)), 4.5, 1.2
    s, bar, rng = d.seconds, t.bar, dice(252)

    # ---- the first tune ----
    tune = phrase(TUNE, bar(5), 0.72, bar=7)
    tune = swell(tune[:18], 0.55, 0.2) + swell(tune[18:], 0.4, 0.2)
    d.tune = tune
    again = swell(phrase(TURNED, bar(21), 0.74, bar=7), 0.6, 0.15)
    tutti = [n for n in moved(again, 44 * 7, force=1.12) if n.beat < bar(72)] + phrase("D4:5!", bar(72), 0.7)
    home = [n for n in moved(tune, 80 * 7, force=1.15) if n.beat >= bar(89)]
    last = phrase("A4:1! C5:1! A4:1! G4:2! E4:2! | D4:7!", bar(93), 0.8, bar=7)
    theme = bend(phrase(THEME.split("|", 1)[0], -1, 0.72) + phrase(THEME.split("|", 1)[1], 0, 0.82, bar=4))
    theme = swell(moved(theme, bar(73)), 0.55, 0.12)
    sky = moved(bend(phrase(SKY, 0, 0.85, bar=4)), bar(81))
    ours = tune + again + tutti + theme + home + last
    d.log("oboe", tune + again)
    d.add("oboe", play("oboe", ours, t, 1, s, shake=(5.4, 0.16)), -18.5, cut=220, eq=((520, 2.5, 0.8), (1400, -7, 0.8), (3200, 1.5, 0.8)), side=0.06, hall=0.28, wood=0.08, echo=0.08,
          ride=((5, 0), (28, 0), (65, -4), (72, -4), (73, -6), (88, -6), (89, -4)))
    d.add("ney", solo(ours, Hand(t, 2, late=0.004, loose=0.006), s, "ney", 77, -5), -21.5, cut=220, eq=((2600, -1.5, 0.8),), side=-0.08, hall=0.32, wood=0.06, echo=0.1)
    d.add("flute", play("flute", octave(again + tutti + theme + home + last, 0.8), t, 3, s, shake=(5.2, 0.16)), -26.5, cut=400, side=0.2, hall=0.4, echo=0.1, ride=((21, -1.5), (28.9, -1.5), (65, 4.5), (72.5, 4.5), (73, 0), (94, 0)))
    d.add("low violins", play("violins", again + tutti + theme + home + last, t, 4, s), -20, cut=190, eq=((1400, -3, 0.8), (3200, -1.5, 0.7)), side=-0.16, hall=0.3, ride=((21, 0), (28.9, 0), (65, -2), (94, -1)))
    under = phrase(UNDER, bar(21), 0.62, bar=7)
    under += moved(under, 44 * 7, force=1.1)
    d.log("violas", under)
    d.add("violas", play("violas", under, t, 5, s), -27.5, cut=170, side=0.2, hall=0.3)
    low_line = phrase("D3:3 F3:4 | E3:3 C3:4 | E3:3 G3:4 | D3:3 B3:2 G3:2 | F3:3 Bb3:4 | A3:3 F3:4 | E3:3 C4:2 A3:2 | D3:7", bar(21), 0.62, bar=7)
    theme_line = phrase("D3:3 F3:4 | E3:3 C3:4 | E3:3 C3:2 E3:2 | F3:3 D3:2 A2:2 | D3:3 F3:4 | E3:3 A3:4 | F3:3 G3:4 | D3:7 | D3:3 F3:4 | E3:3 G3:4 | F3:3 A3:4 | A3:3 C4:4 | Bb3:3 F3:4 | G3:3 E3:4 | Bb2:3 A2:4 | D3:7", bar(73), 0.7, bar=7)
    celli = low_line + phrase(AGAINST, bar(29), 0.66, bar=7) + moved(low_line, 44 * 7, force=1.1) + theme_line
    d.log("celli", celli)
    d.add("celli", play("celli", celli, t, 6, s), -24.5, cut=60, eq=((240, -1.5, 0.9),), side=0.2, hall=0.3, ride=((21, 0), (28.9, 0), (29, -1.5), (44.9, -1.5), (65, -1), (73, 0)))

    # ---- the women ----
    song = phrase(ANSWER, bar(13), 0.75, bar=7)
    song = swell(song[:10], 0.45, 0.22) + swell(song[10:], 0.4, 0.22)
    joined = [n._replace(length=9.0) if n.beat == bar(15) + 3 else n for n in song if n.beat != bar(16)]
    d.log("voice", joined)
    d.add("voice", solo(joined + octave(theme, 0.8) + octave(sky, 0.85, 0), Hand(t, 7, late=0.008, loose=0.01), s, "aah", 52, -3, voices=4, trem=(5.3, 0.17), scoop=0.7), -21, cut=230, eq=((2600, 2, 0.8),), width=1.2, hall=0.5, wood=0.08, echo=0.12,
          ride=((13, 0), (20.9, 0), (72, -5), (80.9, -5), (81, -4), (89, -4)))
    d.add("low voice", solo(octave(joined, 0.8, -12), Hand(t, 8, late=0.014, loose=0.01), s, "ooh", 53, -3, voices=3), -27.5, cut=160, hall=0.5)

    # ---- the second tune ----
    wide = phrase(WIDE, bar(29), 0.76, bar=7)
    wide = swell(wide[:16], 0.6, 0.22) + swell(wide[16:], 0.4, 0.22)
    d.log("violins", wide)
    d.add("violins", play("violins", wide + octave([n for n in wide if n.beat >= bar(37) and n.pitch + 12 <= 88], 0.55), t, 9, s, players=4), -17.5, cut=200, eq=((560, 2.5, 0.7), (3000, -1.5, 0.7)), side=-0.12, hall=0.38)
    d.add("wide celli", play("celli", octave(wide, 0.9, -12), t, 10, s), -26.5, cut=110, side=0.12, hall=0.35)
    d.add("wide horns", play("horns", [n for n in octave(wide, 0.85, -12) if n.beat >= bar(37)], t, 11, s, bite=0.7), -27, cut=90, side=0.22, hall=0.45)
    calls = phrase("r:1 D5:1 F5:1 E5:1 D5:1 C5:1 A4:1", bar(32), 0.66, bar=7) + phrase("r:1 A5:2* E5:1 G5:1 E5:1 D5:1", bar(36), 0.66, bar=7) + phrase("r:1 F5:1 A5:1 G5:1 F5:1 E5:1 C5:1", bar(40), 0.7, bar=7)
    calls += phrase("r:3 D5:1 E5:1 F5:1 G5:1", bar(16), 0.6, bar=7) + phrase("r:3 A4:1 C5:1 D5:1 E5:1", bar(20), 0.6, bar=7) + phrase("r:1 A5:2* G5:1 E5:1 D5:1 C5:1", bar(44), 0.7, bar=7)
    d.log("flute", calls)
    d.add("calls", play("flute", calls, t, 12, s, shake=(5.2, 0.16)), -30.5, cut=300, side=0.3, hall=0.45, echo=0.2)

    # ---- the night ----
    night = phrase(NIGHT, bar(49), 0.72, bar=7)
    night = swell(night[:12], 0.5, 0.25) + swell(night[12:24], 0.35, 0.25) + swell(night[24:], 0.45, 0.25)
    d.log("reed", night)
    d.add("reed", solo(night, Hand(t, 13, late=0.012, loose=0.01), s, "duduk", 71, -1, trem=(5.0, 0.22), scoop=0.7, glide=0.06), -20, cut=150, eq=((1650, -3, 0.8),), side=-0.05, hall=0.42, wood=0.08, echo=0.2)

    # ---- the way back, the theme, the sky ----
    climb = phrase(CLIMB, bar(61), 0.7, bar=7)
    d.log("climb", climb)
    d.add("climb", play("clarinet", climb, t, 14, s), -22, cut=150, side=-0.1, hall=0.3, ride=((61, 1), (65, 2)))
    d.add("climb strings", play("violins", [n for n in climb if n.beat >= bar(62)] + octave([n for n in climb if n.beat >= bar(63)], 0.8), t, 15, s), -23, cut=200, side=0.12, hall=0.35, ride=((61, -3), (65, 2)))
    high = octave(tutti, 0.95) + octave(theme, 1.05) + sky + octave([n for n in sky if n.pitch + 12 <= 88], 0.8) + octave(home, 0.95) + octave(last, 1.0)
    d.log("violins", octave(tutti) + octave(theme) + sky + octave(home + last))
    d.add("high violins", play("violins", high, t, 16, s, players=4), -17.8, cut=220, eq=((3200, -2, 0.7),), side=-0.1, hall=0.32,
          ride=((65, 2.4), (72.5, 2.4), (73, 0.5), (80.5, 0.5), (81, -1), (88.5, -1), (89, 1)))
    brass = octave(theme, 1.1, 0) + octave(sky, 1.1, -12)
    d.log("horns", brass)
    d.add("horns", play("horns", brass, t, 17, s), -20.5, cut=90, eq=((2400, 2, 0.8),), side=0.12, hall=0.4)
    d.add("horn line", play("horns", moved(low_line, 44 * 7, tones=12, force=0.95), t, 18, s, bite=0.7), -29, cut=100, side=0.25, hall=0.42)
    d.add("trumpet", play("trumpet", [n._replace(force=0.8) for n in theme if n.beat >= bar(77) - 0.1] + [n._replace(force=0.85) for n in sky], t, 19, s, bite=0.7), -26, cut=300, top=6500, side=0.25, hall=0.45)
    for a, b, level, force in ((37, 44, -26.5, 0.65), (73, 80, -26.5, 0.65), (81, 88, -24, 0.85)):
        parts = [(bk + beat / 7, n / 7, " ".join(VOICES[c].split()[1:5]), force) for bk, beat, n, c in spans((a, b))]
        d.add(f"choir {a}", section(held(parts, t), s, 52, late=0.02), level, cut=180, top=7000, width=1.4, hall=0.45)

    # ---- the water: dulcimer and harp ----
    def hook(first, last, force=0.62):
        return [n for b in range(first, last + 1) for n in steps(HOOK[CHORDS[b - 1]], bar(b), 0.5, 0.9, force)]
    falls = phrase("D6:.5! A5:.5 G5:.5 A5:.5 G5:.5 E5:.5 G5:.5! E5:.5 D5:.5 E5:.5 D5:.5! C5:.5 A4:.5 C5:.5 | D5:1! G#4:.5 A4:1.5* E4:.5 F4:.5 E4:1! r:2", bar(47), 0.62, bar=7)
    front = hook(1, 3) + steps("C5! . G4 A4 . G4 A4! . C5 . D5! E5 G5 E5", bar(4), 0.5, 0.9, 0.62) + hook(45, 46, 0.66) + falls
    sparks = phrase("r:4 E5:.5 D5:.5 E5:.5 G5:.5 A5:1", bar(6), 0.5) + phrase("r:4 D5:.5 B4:.5 D5:.5 E5:.5 G5:1", bar(8), 0.5) + phrase("r:3 D5:.5 E5:.5 F5:.5 E5:.5 F5:.5 G5:.5 A5:1", bar(12), 0.55)
    sparks += phrase("r:3 A5:.5 G5:.5 E5:.5 G5:.5 E5:.5 D5:.5 C5:1", bar(15) + 7, 0.5) + phrase("r:1 A4:.5 C5:.5 D5:.5 E5:.5 G5:.5 E5:.5 G5:.5 A5:.5 C6:.5 A5:.5 D6:1", bar(20), 0.55)
    sparks += phrase("r:4 A5:.5 G5:.5 E5:.5 D5:.5 C5:1", bar(22), 0.5) + phrase("r:4 G5:.5 A5:.5 B5:.5 A5:.5 G5:1", bar(24), 0.5) + phrase("r:2 A5:.5! G5:.5 F5:.5 E5:.5 D5:.5! E5:.5 F5:.5 G5:.5 A5:1!", bar(28), 0.58)
    rise = [n for b in range(61, 65) for n in steps(HOOK[CHORDS[b - 1]], bar(b), 0.5, 0.9, 0.5 + 0.05 * (b - 60))]
    late = moved(sparks[:5], 60 * 7, force=1.2) + moved(sparks[5:10], 60 * 7, force=1.2) + phrase("r:3 D6:.5! C6:.5 A5:.5 G5:.5 A5:.5! G5:.5 E5:.5 G5:.5", bar(76), 0.62) + phrase("r:2 D5:.5 E5:.5 F5:.5 G5:.5 A5:.5 G5:.5 A5:.5 C6:.5 D6:1!", bar(80), 0.62)
    late += phrase("r:2 A5:.5 G5:.5 F5:.5! G5:.5 A5:.5 C6:.5 A5:.5! G5:.5 F5:.5 A5:.5", bar(84), 0.6) + phrase("D6:.5! A5:.5 G5:.5 A5:.5 G5:.5 E5:.5 G5:.5! E5:.5 D5:.5 E5:.5 D5:.5! C5:.5 A4:.5 C5:.5", bar(88), 0.66)
    late += phrase("r:1 D5:.5 F5:.5 G5:.5 A5:.5 Bb5:.5! A5:.5 G5:.5 F5:.5 A5:.5! G5:.5 F5:.5 D5:.5", bar(92), 0.64) + octave(last)
    d.log("santur", front + sparks + late)
    d.add("santur", dulcimer(front + sparks + rise + late, Hand(t, 20, loose=0.003), s), -20, cut=200, eq=((420, -1.5, 0.9), (3400, -1, 0.8)), side=0.24, width=0.9, hall=0.2, wood=0.12, echo=0.1,
          ride=((1, 1), (4.9, 1), (5, -4), (44.9, -4), (45, 1), (48.9, 1), (60, -4), (64.9, -2), (65, -4), (94, -3)))
    back = octave(hook(5, 12, 0.6) + hook(21, 28, 0.62) + hook(37, 44, 0.6) + hook(65, 72, 0.62) + hook(81, 91, 0.62), 1, -12)
    d.log("low santur", back)
    d.add("low santur", dulcimer(back, Hand(t, 21, loose=0.003), s), -24, cut=110, eq=((300, -2, 0.8), (900, -1.5, 0.8), (2600, 1.5, 0.8)), side=-0.34, width=0.8, hall=0.12, wood=0.2, ride=((5, 0), (29, 0), (37, -3), (45, -2), (65, -1), (81, -2.5), (91, -2.5)))
    lute = octave(front, 1, -12) + octave(rise, 1, -12) + octave(last, 1, -12)
    d.add("lute", oud(lute, Hand(t, 22, late=0.002, loose=0.004), s), -24, cut=85, side=-0.3, width=0.8, hall=0.1, wood=0.2)
    wave = waves(bar, ((8, 8), (12, 20), (24, 24), (28, 44), (81, 88)), ["02345432345432", "01235434323453"], 0.5, 1.6, 0.46)
    still = waves(bar, ((49, 60),), ["0134342", "0234321"], 1, 3, 0.55)
    sweeps = run(bar(13), 3, "D4", "D6", 0.6) + run(bar(29), 4, "D3", "G5", 0.7) + run(bar(37), 3, "A3", "A5", 0.6) + run(bar(65), 6, "D3", "D6", 0.75) + run(bar(73), 4, "D3", "D6", 0.7) + run(bar(81), 4, "D3", "D6", 0.7)
    bells = phrase("D2+A2+D3+A3+D4+F4+A4:9", bar(94), 0.7) + phrase("D3+A3+D4+F4+A4:7", bar(49), 0.5)
    d.log("harp", still + wave)
    d.add("harp", harp(wave + still + sweeps + bells + octave(front, 0.9, -12), Hand(t, 23, loose=0.004), s), -23.5, cut=80, eq=((300, -1.5, 0.8), (2800, 1, 0.8)), side=0.3, width=1.2, hall=0.25, echo=0.08,
          ride=((1, 0), (5, -2), (13, -1), (28.9, -1), (29, -4), (44.9, -4), (45, 0), (48.9, 0), (49, 1), (60.9, 1), (61, 0), (81, -3), (92.9, -3), (93, 0), (94, 2)))
    d.add("glockenspiel", strokes("glockenspiel", [n._replace(force=0.45) for n in octave(sky, 1) if n.length >= 2] + [n._replace(force=0.4) for n in octave(night, 1) if n.length >= 4], Hand(t, 24), s, ring=1.2), -34, cut=700, side=-0.3, hall=0.4)

    # ---- plucked strings and the bass, the feet of the dance ----
    plucks = []
    for b, beat, n, c in spans((3, 12), (17, 28), (45, 47), (61, 91)):
        tones = CLOSE[c].split()
        for x, f in ((1, 0.4), (2, 0.62), (4, 0.62), (6, 0.6)) if b % 2 == 0 else ((2, 0.64), (4, 0.62), (6, 0.5), (6.5, 0.45)):
            if beat <= x < beat + n:
                plucks += phrase("+".join(tones[1:] if x != 6 else tones[:2]) + ":.6", bar(b) + x, f)
    plucks += octave(last, 1, 0) + phrase("D4+A4+D5:1", bar(94), 0.8)
    d.add("pizzicato", strokes("violinsPizz", plucks, Hand(t, 25, loose=0.004), s, ring=0.35, spread=0.5, roll=0.004), -24.5, cut=180, eq=((900, 1.5, 0.8),), side=-0.2, hall=0.25, wood=0.15, ride=((3, 1), (5, 0), (21, 0), (29, -1), (45, 1), (61, 0), (65, -2.5), (92.9, -2.5), (93, 2)))
    ground = feet(t)
    d.log("bass", ground)
    d.add("bass", bass(ground, Hand(t, 26, late=0.003, loose=0.003), s), -21.5, cut=38, top=1000, eq=((110, 1.5, 0.9), (260, -2, 0.8), (700, 2, 0.8)), width=0.2, ride=((3, 0), (48.9, 0), (49, -3), (60.9, -3), (61, 0)))
    spring = [n._replace(length=0.6) for n in octave(ground, 0.95) if not bar(49) <= n.beat < bar(61)]
    d.add("low pizzicato", strokes("celliPizz", spring, Hand(t, 27, loose=0.004), s, ring=0.3, spread=0.2), -25, cut=70, eq=((1200, 2, 0.8),), side=0.14, hall=0.15, wood=0.12)
    gallop = []
    for b, beat, n, c in spans((37, 44), (61, 91)):
        a = [midi(p) for p in VOICES[c].split()]
        a = [p + 12 if p < 43 else p for p in (a[0], a[1], a[3])]
        gallop += [Note(bar(b) + k / 2, a[i], 0.42, f) for k, i, f in ((0, 0, .8), (2, 0, .5), (3, 0, .66), (5, 0, .5), (6, 1, .76), (8, 0, .5), (9, 0, .46), (10, 2, .76), (12, 1, .54), (13, 0, .5)) if beat <= k / 2 < beat + n]
    gallop += octave(last, 1, -12) + octave(last, 1, -24)
    d.log("spiccato", gallop)
    d.add("spiccato", strokes("spiccato", gallop, Hand(t, 28, loose=0.003), s, ring=0.1, spread=0.3), -24.5, cut=75, eq=((2200, 2.5, 0.8),), side=0.22, hall=0.2, ride=((37, -3), (44.9, -1), (61, -6), (65, -1), (73, 0), (94, 1)))
    d.add("tuba", play("tubas", [n for b, beat, k, c in spans((73, 88)) for n in phrase(f"{ROOT[c]}:{k}", bar(b) + beat, 0.7)], t, 29, s), -29, cut=40, top=1400, hall=0.2)

    # ---- the air under it ----
    pads = [(b + beat / 7, n / 7, VOICES[c].rsplit(" ", 1)[0], 0.55) for b, beat, n, c in spans((5, 47), (49, 93))] + [(94, 1.6, VOICES["Dm"], 0.6)]
    d.add("pad", cloud(held(pads, t), s, 2, open_to=1700, closed=420, rise=0.35, fall=0.9), -31, cut=130, eq=((300, -2, 0.8),), hall=0.2, ride=((5, 0), (29, 1), (45, -2), (49, 3), (60, 3), (61, 0), (94, 2)))
    warm = [n for b, beat, k, c in spans((5, 20), (29, 44), (49, 64), (73, 92)) for n in phrase("+".join(CLOSE[c].split()) + f":{k}", bar(b) + beat, 0.5)] + phrase("D3+A3+D4+F4:7", bar(94), 0.7)
    d.add("strings", play("violas", warm, t, 30, s, bite=0.35), -27, cut=160, width=1.3, hall=0.32, ride=((5, -2.5), (13, 0), (28.9, 0), (29, -1.5), (44.9, -1.5), (49, -0.5), (61, 0), (73, -1), (94, 2)))

    percussion(d, t, s, rng)
    return d


def feet(t):
    """The bass: a long step, a spring up to the octave, a short step, and a way into the next chord."""
    out, bar = [], t.bar
    for b, beat, n, c in spans((3, 92)):
        root = midi(ROOT[c])
        fifth, top = root + 7, root + 12
        coming = CHORDS[b].split()[0].replace("C2", "C")
        goal = midi(ROOT[coming])
        way = goal - 1 if goal in (midi("F1"), midi("C2")) else goal - 2 if goal != root else fifth

        def add(x, pitch, length, force, b=b):
            out.append(Note(bar(b) + x, pitch, length, force))
        if 49 <= b <= 60:
            add(0, root, 4.6, 0.62)
            add(5, fifth if b % 2 else top, 1.8, 0.5)
        elif n < 7:
            add(beat, root, 1.3, 0.9)
            add(beat + 1.5 if beat == 0 else beat + 2, top, 0.8, 0.7)
            if n == 4:
                add(beat + 3, fifth, 0.8, 0.7)
        elif 29 <= b <= 44:
            add(0, root, 2.4, 0.86)
            add(3, fifth if b % 2 else top, 1.6, 0.68)
            add(5, top if b % 2 else fifth, 0.9, 0.7)
            add(6, way, 0.8, 0.66)
        elif b == 48:
            for x, p in ((0, root), (1, root), (1.5, top), (3, fifth), (4, root)):
                add(x, p, 0.7, 0.8)
        elif b % 2:
            add(0, root, 1.3, 0.92)
            add(1.5, top, 0.6, 0.66)
            add(3, fifth, 1.0, 0.74)
            add(5, root, 0.9, 0.78)
            add(6, top, 0.45, 0.6)
            add(6.5, fifth, 0.45, 0.62)
        else:
            add(0, root, 1.3, 0.92)
            add(1.5, top, 0.6, 0.66)
            add(3, fifth, 0.6, 0.72)
            add(4, top, 0.5, 0.62)
            add(5, root, 0.9, 0.78)
            add(6, way, 0.8, 0.7)
    out += [Note(bar(93) + x, midi(p), length, 0.9) for x, p, length in ((0, "A1", 2.6), (3, "G1", 1.7), (5, "E2", 1.6), (7, "D2", 8))]
    return out


def percussion(d, t, s, rng):
    """Tabla and goblet drum dance in front, the frame drum gives the step, claps fall on the two short ones, great drums come with the great parts."""
    bar = t.bar
    walk = ["G'.tG.k N'.tk N.tk", "G'.tG.k N'.G. N.Nk"]
    full = ["G'ktG.k N'.tk NktG", "G'.tGtk N'.Gk NtNk"]
    turn = ["G'.tG.k N'kNk NkNN", "G'kNG.N U.Gk N'NNN", "G'.tG.k GkNk GNNN"]
    calm = ["g'....t k...  U...", "g'..... U.t.  k.t."]
    tabla = dance(walk, 1, 12, t, rng, turn) + dance(["G'.k..t U'.tk N.tk", "G'.kG.t U'.k. G.Nk"], 13, 20, t, rng, turn) + dance(full, 21, 28, t, rng, turn[1:]) + dance(["G'..k.t N'.tk G.tk", "G'.tG.k N'... U.tk"], 29, 44, t, rng, turn)
    tabla += dance(["G'ktGtk N'kGk NkNG", "G'ktGtk NNkN GkNk"], 45, 47, t, rng) + dance(["G'NkNkN G'... ...."], 48, 48, t, rng) + dance(calm, 49, 60, t, rng) + dance(["G'.tG.k N.tk N.tk", "G'ktGtk N.Gk NtNk", "G'ktGtk NkGk NkNk", "GkNkGkN GNkN NNNN"][:3], 61, 63, t, rng, build=0.3)
    tabla += dance(["G'kNkGk NkGk NNNN"], 64, 64, t, rng) + dance(full, 65, 92, t, rng, turn, build=0.08) + [(bar(93) + x, c, f) for x, c, f in ((0, "G", 1), (1, "N", 0.7), (2, "N", 0.75), (3, "G", 1), (4, "N", 0.6), (4.5, "k", 0.5), (5, "G", 1), (6, "N", 0.8), (6.5, "N", 0.9), (7, "G", 1))]
    tabla = pause(tabla, t, (72, 5)) + [(bar(72) + 5, "N", 0.9), (bar(72) + 6, "N", 1)]
    tabla = [(b, {"N": "n", "U": "u", "g": "q"}.get(c, c), f) for b, c, f in tabla]
    d.add("tabla", beaten(tabla, Hand(t, 40, loose=0.003), s, {"n": 0.18, "t": 0.22, "k": 0.08, "u": 0.12}), -21, "beat", cut=60, eq=((3500, 1.5, 0.8),), wood=0.12, hall=0.05)

    clay = dance(["O'.m..n O.m. n.m.", "O'.m..n O.mm n.n."], 5, 28, t, rng, ["O'.mn.m Nmnm nmnm", "O'.nmnm O.nm NmNm"]) + dance(["O'.mnmn O.mn O.nm", "O'.mnmn O.nm nmnm"], 45, 47, t, rng) + dance(["O'.mnmn O.mn N.nm", "O'.mnmn O.nm nmnm"], 65, 92, t, rng, ["O'.nmnm Nmnm NmNm", "O'mnmnm Omnm NNNN"])
    strong = {"O": 0.8, "N": 0.75, "n": 0.45, "m": 0.36, "o": 0.5}
    clay = [(b, c.upper(), f * strong[c] / 0.6) for b, c, f in clay]
    d.add("goblet drum", drum(pause(clay, t, (72, 5)), Hand(t, 41, loose=0.003), s, {"O": -0.1, "N": -0.25, "M": -0.4}), -25.5, "beat", cut=95, eq=((3000, 1, 0.8),), wood=0.2, hall=0.05)

    frame = dance(["D'..D.k T.k. T.kk", "D'..D.k T.kD T.k."], 1, 28, t, rng, ["D'..D.k T.k. TTTT"]) + dance(["D'....k T... T.k.", "D'..... T.k. T..."], 29, 44, t, rng, ["D'..D.k T.T. TkTT"]) + dance(["D'.kD.k T.kk T.kk"], 45, 47, t, rng)
    frame += dance(["D'..... T... T...", "D'....k T.k. T..."], 49, 60, t, rng, level=0.85) + dance(["D'..D.k T.kk T.kk", "D'.kD.k T.kD T.kk"], 61, 92, t, rng, ["D'.kD.k T.Tk TTTT"]) + [(bar(93) + x, "D", 0.95) for x in (0, 3, 5, 7)]
    d.add("frame drum", drum(pause([(b, c.upper(), f) for b, c, f in frame], t, (72, 5)) + [(bar(72) + 5, "T", 0.8), (bar(72) + 6, "T", 0.9)], Hand(t, 42, loose=0.004), s, {"D": -0.05, "T": 0.14, "K": -0.22}), -23, "beat", cut=62, wood=0.18, hall=0.06)

    great = [(bar(b), "B", f) for b, f in ((1, 0.85), (5, 0.7), (13, 0.7), (21, 0.8), (29, 0.9), (33, 0.6), (37, 0.95), (41, 0.8), (45, 0.8), (49, 0.7), (53, 0.4), (57, 0.45), (65, 1), (69, 0.8), (73, 1), (77, 0.9), (81, 1), (85, 0.95), (89, 0.9), (94, 1))]
    great += dance(["O'..... o... o...", "O'..o.. o... o.h."], 37, 44, t, rng, level=0.85) + dance(["O'..... O... O...", "O'..o.. O... O.o.", "O'..o.. O.o. O.oo", "o.oo.o oooo OOOO"], 61, 64, t, rng, build=0.4)
    great += dance(["O'..o.. o... O.o.", "O'..o.. o.h. O.oo"], 65, 71, t, rng, ["O'..o.. o.hh hhoO"]) + dance(["O'..o.. O... O.O."], 72, 72, t, rng) + dance(["O'..... O'... O'...", "O'..o.. O'... O'.oo"], 73, 80, t, rng, ["O'..o.. O'.hh hhOO"])
    great += dance(["O'..o.. O'... O'.o.", "O'..o.. O'.h. O'.oo"], 81, 92, t, rng, ["O'..o.o O.oo hhOO"]) + [(bar(93) + x, c, 1.0) for x in (0, 3, 5) for c in "O"] + [(bar(94), "O", 1.0)]
    d.add("great drums", beaten(great, Hand(t, 43, loose=0.003), s, {"o": -0.25, "h": 0.3, "O": 0.1}), -23, "beat", cut=40, eq=((82, -2, 1.0),), hall=0.25, wood=0.05)
    d.add("boom", boom([(float(t.at(bar(b))), f) for b, f in ((1, 0.7), (29, 0.8), (65, 0.9), (73, 1), (81, 1), (94, 0.9))], s, t60=1.3), -35, "beat", cut=25, top=200)
    kick = dance(["K'..K,.. .... ....", "K'..K,.. ..K. ...."], 5, 28, t, rng) + dance(["K'..... ..K. ....", "K'..... ..K,. ..K."], 29, 47, t, rng) + dance(["K'..K.. ..K. ....", "K'..K.. ..K. ..K."], 61, 92, t, rng)
    d.add("kick", beaten(pause(kick, t, (72, 5)), Hand(t, 44, loose=0.002), s), -25.5, "beat", cut=40, top=3500)

    hands = [(bar(b) + x, "C", f) for b in [*range(21, 29), *range(45, 48), *range(65, 93)] for x, f in ((3, 0.72), (5, 0.8))] + [(bar(b) + x, "C", 0.5) for b in range(37, 45) for x in (3, 5)] + [(bar(b) + 6.5, "C", 0.5) for b in range(66, 92, 4)]
    d.add("claps", drum(pause(hands, t, (72, 5)), Hand(t, 45, late=0.003, loose=0.004), s), -28, "beat", cut=350, top=8000, wood=0.35, hall=0.1)
    seeds = [(bar(b) + k / 2, "H", 0.64 if k in (2, 8, 12) else 0.42 if k in (4, 6, 10) else 0.27) for b in [*range(1, 49), *range(61, 93)] for k in range(14) if b < 29 or b > 44 or k % 2 == 0]
    d.add("gourd", drum(pause(seeds, t, (72, 5)), Hand(t, 46, late=0.002, loose=0.003), s, {"H": 0.5}), -30.5, "beat", cut=600, top=11000, wood=0.12)
    bronze = [(bar(b) + x, "J", f) for b in [*range(13, 29), *range(37, 48), *range(65, 93)] for x, f in ((3, 0.6), (5, 0.7), (6, 0.42))]
    d.add("small bronze", drum(bronze, Hand(t, 47, loose=0.004), s, {"J": -0.45}), -31, "beat", cut=900, top=11000, wood=0.15, hall=0.1)
    metal = [(bar(b), "S", f) for b, f in ((29, 0.7), (37, 0.6), (65, 0.8), (73, 0.9), (81, 0.8), (94, 0.6))] + [(bar(b), "C", f) for b, f in ((29, 0.55), (37, 0.55), (65, 0.8), (69, 0.45), (73, 0.85), (77, 0.6), (81, 0.85), (85, 0.7), (89, 0.6), (94, 0.8))]
    metal += [(bar(b) + x, "i", f) for b in range(49, 61) for x, f in (((3, 0.4),) if b % 2 else ((5, 0.34),))]
    d.add("cymbals", beaten(metal, Hand(t, 48), s, {"C": 0.25, "S": -0.2, "i": 0.4}), -31, "beat", cut=250, hall=0.3)
    d.add("riser", riser([(float(t.at(bar(b) - n)), float(t.at(bar(b))), f) for b, n, f in ((29, 7, 0.7), (65, 14, 1), (73, 7, 0.7), (81, 7, 0.7))], s), -36, "beat", hall=0.2)
