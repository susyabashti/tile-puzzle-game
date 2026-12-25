"""Lighthouse: Alexandria, the last wonder. Fire above the sea.
90 beats a minute, 4/4, on D. The drums lean back in half time with quick tabla inside, and marimba, kalimba and harp turn round and round like the
beam of the light: three tones up, three tones down, brightest in the middle. A reed asks, a woman answers. The strings climb the tower, the night
holds its breath, and then the main theme comes home with everybody, while the reed's first call answers it from above."""
import numpy as np

from kit import RATE, dice
from music_band import VOICES, bass, chime, cloud, formants, harp, held, mallets, section, solo
from music_desk import Desk, Hand, Time, moved, phrase, swell
from music_drums import drum
from music_hall import DRUMS, beaten, boom, groove, riser, sing, stroke, strokes
from music_overture import SKY, THEME

# The first tune: a leap and a sigh. The leap grows from a fifth to a sixth to an octave, then everything it won runs down again.
ASK = "r:.5 D4:.5 A4:1.5, Bb4:.5 A4:.5 G4:.5 | F4:1.5 G4:.25 A4:2.25 | r:.5 C4:.5 A4:1.5 Bb4:.5 A4:.5 G4:.5 | E4:1.5* F4:.25 G4:2.25"
TELL = "r:.5 D4:.5 D5:1.5/ E5:.5 D5:.5 C5:.5 | Bb4:1.5 C5:.25 D5:2.25 | r:.5 C5:.5* Bb4:.5 A4:.5 Bb4:1, A4:.5 G4:.5 | A4:1 F4:.5 E4:.25 D4:2.25"
# The second time some corners are turned, the ask runs on into the answer, and the highest tone is one step higher.
ASK_AGAIN = "r:.5 D4:.5 A4:1.5, Bb4:.25 C5:.25 A4:.5 G4:.5 | F4:1.5 G4:.25 A4:2.25 | r:.5 C4:.5 A4:1.5 Bb4:.25 C5:.25 A4:.5 G4:.5 | E4:1.5* F4:.25 G4:1.25 A4:.5 C5:.5"
TELL_AGAIN = "r:.5 D4:.5 D5:1.5/ E5:.25 F5:.25 D5:.5 C5:.5 | Bb4:1.5 C5:.25 D5:2.25 | r:.5 C5:.5* Bb4:.5 A4:.5 Bb4:1, A4:.5 G4:.5 | A4:1 F4:.5 E4:.25 D4:2.25"
# The second tune is the turning of the light in long tones.
TOWER = "D5:2.5 E5:.5 F5:1 | G5:1.5 F5:.5 E5:1 C5:1 | A4:2.5 C5:.5 D5:1 | E5:1.5 D5:.5 C5:2 | F5:2.5 G5:.5 A5:1 | G5:1.5 F5:.5 E5:1 C5:1 | D5:1.5 E5:.5 F5:1 D5:1 | E5:4"

#           hook                 the reed asks, a woman answers                      again                                              the tower                                       hook         night
CHORDS = "Dm|Dm2|Bb|C".split("|") + "Dm|Bb|F|C|Dm|Bb|Gm|Am Dm".split("|") + "Dm|Bb|F|C|F|Bb|Gm|Am Dm".split("|") + "Gm|C|F|Am|Dm|C|Bb|A".split("|") + ["Dm", "Dm2"] \
    + "Bb|C|Dm|Am|Bb|C|Gm|A".split("|") + "Dm|E|F|Gm|Bb|A".split("|") + "Dm|Am|C|Bb|F|Am|Bb C|Dm".split("|") + "Bb|C|Dm|F|Bb|C|Gm A|Dm".split("|") + "Bb|Gm|Am Dm|Dm".split("|")
FORM = [("beam", 1, 4), ("reed and voice", 5, 12), ("again, fuller", 13, 20), ("the tower", 21, 28), ("beam", 29, 30), ("night", 31, 38), ("the fire grows", 39, 44), ("theme, everybody", 45, 52), ("sky, everybody", 53, 60), ("stars", 61, 64)]

# "E" is C with its third below, "A" keeps its fourth and has no third.
PAD = {"Dm": "D3 A3 D4 F4", "Bb": "Bb2 F3 D4 F4", "F": "F2 C3 A3 C4", "C": "C3 G3 C4 E4", "Gm": "G2 D3 Bb3 D4", "Am": "A2 E3 A3 C4", "A": "A2 E3 A3 D4", "E": "E3 G3 C4 E4"}
MIDDLE = {"Dm": "F3+A3+D4", "Bb": "F3+Bb3+D4", "F": "F3+A3+C4", "C": "E3+G3+C4", "Gm": "G3+Bb3+D4", "Am": "E3+A3+C4", "A": "E3+A3+D4", "E": "G3+C4+E4"}
ROOT = {"Dm": "D2", "Bb": "Bb1", "F": "F1", "C": "C2", "Gm": "G1", "Am": "A1", "A": "A1", "E": "E2"}
FIFTH = {"Dm": "A2", "Bb": "F2", "F": "C2", "C": "G2", "Gm": "D2", "Am": "E2", "A": "E2", "E": "G2"}
EIGHT = {"Dm": "D3", "Bb": "Bb2", "F": "F2", "C": "C3", "Gm": "G2", "Am": "A2", "A": "A2", "E": "C3"}
# The beam over each chord: its six tones, and the tone it turns around.
BEAM = {"Dm": ("D4 E4 F4 E4 D4 C4", "A3"), "Dm2": ("A3 C4 D4 C4 D4 E4", "D3"), "Bb": ("D4 E4 F4 E4 D4 C4", "F3"), "F": ("C4 D4 F4 D4 C4 A3", "F3"), "C": ("C4 D4 E4 D4 C4 G3", "E3"),
        "Gm": ("Bb3 C4 D4 C4 Bb3 A3", "D3"), "Am": ("C4 D4 E4 D4 C4 A3", "E3"), "A": ("D4 E4 G4 E4 D4 A3", "E3"), "E": ("C4 D4 E4 D4 C4 G3", "E3"), "home": ("C4 D4 E4 F4 D4 A3", "A3")}
PLACES, SHINE = (0, 0.75, 1.5, 2, 2.75, 3.5), (0.62, 0.56, 0.84, 0.72, 0.52, 0.46)
# What the celli drive with under the great parts, sixteenths.
DRIVE = {"Dm": ("D3", "A3", "F3"), "Bb": ("Bb2", "F3", "D3"), "F": ("F2", "C3", "A2"), "C": ("C3", "G3", "E3"), "Gm": ("G2", "D3", "Bb2"), "Am": ("A2", "E3", "C3"), "A": ("A2", "E3", "D3"), "E": ("E3", "G3", "C3")}

# A woman's open throat: its tones lie higher than those of the shared "aah", with a ring near 3 kHz.
VOICES["woman"] = dict(tones=18, fall=lambda k, f, e: k ** -0.95 * formants(f, [(790, 260, 1.0), (1220, 230, 0.4), (2950, 420, 0.12)]) * e ** (0.12 * (k - 1)), air=0.035, hiss=0.014, wet=(500, 3800))
FALLING = [2, 4, 5, 7, 9, 10, 0]  # aeolian


def tune(text, start, force):
    """A tune whose small ornaments never touch B natural, which would hurt beside the B flat of this piece."""
    notes = phrase(text, start, force, bar=4)
    for n in notes:
        assert not (("*" in n.mark or "~" in n.mark or "%" in n.mark) and n.pitch % 12 in (9, 10)) and not ("," in n.mark and n.pitch % 12 == 0), n
    return notes


def halves(first, last):
    """(bar, beat, beats, chord) for every chord between two bars."""
    for b in range(first, last + 1):
        some = CHORDS[b - 1].replace("Dm2", "Dm").split()
        for i, c in enumerate(some):
            yield b, i * 4 // len(some), 4 // len(some), c


def beam(b, start, force=1.0):
    """One turn of the light in bar `b`: (the six tones, the tone between them)."""
    some, top, inner = CHORDS[b - 1].split(), [], []
    for i, (p, f) in enumerate(zip(PLACES, SHINE)):
        tones, still = BEAM["home" if len(some) == 2 and some[1] == "Dm" else some[int(p) * len(some) // 4]]
        top += phrase(f"{tones.split()[i]}:.5", start + p, f * force)
        if i not in (2, 5):
            inner += phrase(f"{still}:.25", start + p + 0.5, 0.36 * force)
    return top, inner


def turning(x, t, seconds, wide=0.55, beats=8):
    """Leads a part around the listener once every `beats` beats, like the beam."""
    at = np.arange(0, seconds + 0.1, 0.02)
    beat = np.interp(at, t.seconds, t.grid)
    a = (wide * np.sin(2 * np.pi * beat / beats) + 1) * np.pi / 4
    now = np.arange(len(x)) / RATE
    return x * np.stack([np.interp(now, at, np.cos(a)), np.interp(now, at, np.sin(a))], axis=1) * np.sqrt(2)


def tucked(x, hits, t, depth=0.45, back=0.13):
    """Makes room for heavy strokes: the part steps back for a moment at each of them. `hits` in beats."""
    gain, shape = np.ones(len(x)), np.concatenate([np.linspace(0, 1, 240), np.exp(-np.arange(int(back * 4 * RATE)) / RATE / back)])
    for beat, force in hits:
        k = int(t.groove(beat) * RATE) - 240
        if 0 <= k < len(x):
            m = min(len(shape), len(x) - k)
            gain[k:k + m] = np.minimum(gain[k:k + m], 1 - depth * force * shape[:m])
    return x * gain[:, None]


def step_to(c, after):
    """The scale tone next to the root of the chord that follows, from the side of this chord's root."""
    here, there = phrase(f"{ROOT[c]}:1")[0].pitch, phrase(f"{ROOT[after]}:1")[0].pitch
    p = there + (1 if here > there else -1)
    while p % 12 not in FALLING:
        p += 1 if here > there else -1
    return p


def make():
    """Puts the whole piece on the desk."""
    t = Time(90, 4, ((1, 1), (30.5, 1), (31, 0.96), (38, 0.96), (39, 1), (60.5, 1), (61, 0.97), (63, 0.92), (64, 0.74), (65, 0.68)), (0, 0.015, 0.003, 0.013))
    d = Desk("lighthouse", t, 64, [(n, a) for n, a, _ in FORM], seed=15, hall=3.0, tail=3.2)
    d.arc, d.light, d.sparkle = ((1, -0.8), (5, -0.6), (13, 0), (21, 0.5), (29, 0), (31, -2), (39, -1.4), (43, 0), (45, 0.9), (53, 1.6), (60.9, 1.2), (61, 0.8), (64, 0)), 5.0, 1.2
    s, bar, rng = d.seconds, t.bar, dice(90)

    # ---- the first tune ----
    ask, tell = swell(tune(ASK, bar(5), 0.72), 0.5, 0.2), swell(tune(TELL, bar(9), 0.72), 0.35, 0.2)
    d.tune = ask + tell
    d.log("duduk", ask)
    d.log("voice", tell)
    again, tell_again = swell(tune(ASK_AGAIN, bar(13), 0.74), 0.5, 0.2), swell(tune(TELL_AGAIN, bar(17), 0.76), 0.35, 0.2)
    reed = ask + tell_again
    d.log("duduk", tell_again)
    d.add("duduk", solo(reed, Hand(t, 1, late=0.012, loose=0.008), s, "duduk", 69, -4, cents=8, trem=(4.8, 0.2), scoop=0.6), -20.5, cut=130, eq=((2600, 1, 0.8),), side=-0.08, hall=0.3, wood=0.06, echo=0.12)
    d.log("voice", again)
    d.add("voice", solo(tell, Hand(t, 2, late=0.012, loose=0.009), s, "woman", 53, -7, trem=(5.3, 0.24), scoop=0.7), -20.5, cut=190, side=0.06, hall=0.4, echo=0.14)
    d.add("women", solo(again + tell_again, Hand(t, 3, late=0.01, loose=0.01), s, "woman", 53, -4, voices=3), -21, cut=190, hall=0.42, echo=0.08, ride=((13, 0), (16.9, 0), (17, -4), (21, -4)))
    d.add("flute", sing("flute", [n._replace(pitch=n.pitch + 12, force=n.force * 0.8) for n in again], Hand(t, 4, loose=0.005), s, shake=(5.2, 0.18)), -28, cut=350, side=0.2, hall=0.4, echo=0.1)
    d.add("low violins", sing("violins", tell_again, Hand(t, 5, loose=0.006), s), -23.5, cut=190, side=0.14, hall=0.32)

    # ---- the second tune ----
    tower = tune(TOWER, bar(21), 0.8)
    d.log("violins", tower)
    d.add("violins", sing("violins", tower, Hand(t, 6, loose=0.005), s, players=4), -18.5, cut=220, eq=((3200, -2, 0.7),), side=-0.12, hall=0.35)
    d.add("horns", sing("horns", [n._replace(pitch=n.pitch - 12) for n in tower], Hand(t, 7, loose=0.006), s, bite=0.8), -22, cut=90, eq=((520, -1.5, 0.8), (2400, 2, 0.8)), side=0.14, hall=0.4)
    sigh = tune("r:1 A4:.5 E5:1 F5:.5 E5:.5 C5:.5 | D5:2.5 r:1.5", bar(28), 0.7)
    d.log("sigh", sigh)
    low_night = [n._replace(pitch=n.pitch - 12, force=n.force * 0.9) for n in moved(tower, 10 * 4)]
    d.log("voice", low_night)
    d.add("night voice", solo(sigh + swell(low_night, 0.6, 0.2), Hand(t, 8, late=0.015, loose=0.011), s, "woman", 53, -6, trem=(5.0, 0.25), scoop=0.9, glide=0.07), -20.5, cut=150, side=0.04, hall=0.45, wood=0.05, echo=0.16)
    far = phrase("A4:2.5 Bb4:.5 A4:1 | G4:3.5 r:.5", bar(3), 0.6, bar=4) + [n._replace(force=n.force * 0.8) for n in moved(tower, 10 * 4) if n.beat >= bar(35)]
    d.add("far voices", solo(far, Hand(t, 9, late=0.03, loose=0.014), s, "ooh", 53, -2, voices=4), -27.5, cut=300, hall=0.7)

    # ---- the fire grows: the first call goes from hand to hand and climbs ----
    calls = ["r:.5 D4:.5 A4:1.5 Bb4:.5 A4:.5 G4:.5", "r:.5 E4:.5 C5:1.5 D5:.5 C5:.5 Bb4:.5", "r:.5 F4:.5 D5:1.5 E5:.5 D5:.5 C5:.5", "r:.5 G4:.5 F5:1.5 G5:.5 F5:.5 D5:.5", "F5:.5 G5:.5 F5:.5 D5:.5 F5:.5 G5:.5 Bb5:1", "A5:2 r:2"]
    climb = [n for i, c in enumerate(calls) for n in tune(c, bar(39 + i), 0.6 + 0.07 * i)]
    d.log("duduk", [n for n in climb if n.beat < bar(41)])
    d.add("duduk calls", solo([n for n in climb if n.beat < bar(41)], Hand(t, 10, late=0.01), s, "duduk", 69, -4, cents=8), -21.5, cut=130, side=-0.1, hall=0.35, echo=0.12)
    d.log("violins", [n for n in climb if n.beat >= bar(41)])
    d.add("climbing violins", sing("violins", [n for n in climb if n.beat >= bar(40)], Hand(t, 11, loose=0.005), s, players=4), -19.5, cut=220, side=-0.12, hall=0.32, ride=((40, -3), (41, -1), (44, 1)))
    d.add("climbing horns", sing("horns", [n._replace(pitch=n.pitch - 12) for n in climb if n.beat >= bar(41)], Hand(t, 12, loose=0.006), s), -23, cut=90, eq=((520, -1.5, 0.8),), side=0.12, hall=0.4)

    # ---- the main theme comes home ----
    theme = phrase(THEME.split("|", 1)[0], bar(45) - 1, 0.95) + phrase(THEME.split("|", 1)[1], bar(45), 0.85, bar=4)
    sky = phrase(SKY, bar(53), 0.92, bar=4)
    d.log("violins", [n._replace(pitch=n.pitch + 12) for n in theme] + sky)
    d.add("tutti violins", sing("violins", [n._replace(pitch=n.pitch + 12) for n in theme] + sky + [n._replace(pitch=n.pitch + 12, force=0.8) for n in sky], Hand(t, 13, loose=0.005), s, players=4), -17.5, cut=220, eq=((3200, -2, 0.7),), side=-0.12, hall=0.32)
    d.add("tutti horns", sing("horns", [n._replace(force=0.9) for n in theme] + [n._replace(pitch=n.pitch - 12, force=0.95) for n in sky], Hand(t, 14, loose=0.006), s), -20.5, cut=90, eq=((520, -2, 0.8),), side=0.12, hall=0.38)
    thirds = phrase("D5:2 C5:1 Bb4:1 | E5:2 C5:1 G4:1 | Bb4:1 D4:1 A4:1 C5:1 | A4:4", bar(57), 0.85, bar=4)
    d.add("second violins", sing("violins", thirds, Hand(t, 23, loose=0.005), s), -23.5, cut=220, side=0.25, hall=0.32)
    d.add("tutti violas", sing("violas", theme, Hand(t, 15, loose=0.006), s), -23, cut=180, side=0.2, hall=0.3)
    d.add("all voices", solo([n._replace(force=0.75) for n in theme + sky], Hand(t, 17, late=0.01, loose=0.012), s, "woman", 53, -2, voices=4), -22.5, cut=230, hall=0.5)
    # Where the theme holds its breath, the first call answers from above.
    reply = phrase("r:.5 D4:.5 A4:1 Bb4:.5 A4:.5", bar(48), 0.8) + phrase("r:.5 D4:.5 A4:1.5 Bb4:.5 A4:.5 G4:.5", bar(52), 0.85) + phrase("r:1 C4:.5 A4:1 Bb4:.5 A4:.5 G4:.5", bar(56), 0.85) + phrase("r:.5 D4:.5 A4:1.5 Bb4:.5 A4:.5 G4:.5", bar(60), 0.85)
    d.log("reply", [n._replace(pitch=n.pitch + 12) for n in reply])
    d.add("trumpet", sing("trumpet", [n._replace(force=0.8) for n in theme + sky if n.length < 3] + [n._replace(pitch=n.pitch + 12, force=0.85) for n in reply], Hand(t, 16, loose=0.006), s, bite=0.7), -23.5, cut=250, top=6500, side=0.2, hall=0.45)
    d.add("reply violins", sing("violins", [n._replace(pitch=n.pitch + 12) for n in reply], Hand(t, 18, loose=0.005), s), -21, cut=250, side=0.3, hall=0.4)
    d.add("reply reed", solo(reply, Hand(t, 19, late=0.008), s, "duduk", 69, -4, cents=8), -22.5, cut=150, side=-0.3, hall=0.4, echo=0.1)

    end = tune("F4:1.5 G4:.25 A4:2.25 | r:.5 C5:.5* Bb4:.5 A4:.5 Bb4:1, A4:.5 G4:.5 | A4:1 F4:.5 E4:.25 D4:2.25 | r:4", bar(61), 0.66)
    d.log("duduk", end)
    d.add("last reed", solo(end, Hand(t, 20, late=0.015, loose=0.01), s, "duduk", 69, -4, cents=8, trem=(4.8, 0.2)), -22.5, cut=130, side=-0.06, hall=0.42, echo=0.16)
    d.add("last voice", solo([n._replace(force=n.force * 0.8) for n in end], Hand(t, 21, late=0.02, loose=0.012), s, "woman", 53, -5, voices=2), -25.5, cut=190, side=0.1, hall=0.5, echo=0.14)
    last = phrase("D4:.5 E4:.5 A4:4", bar(64), 0.62)
    d.log("last horns", last)
    d.add("last horns", sing("horns", [n._replace(pitch=n.pitch - 12) for n in last], Hand(t, 22), s, bite=0.6), -26, cut=90, side=0.1, hall=0.45)

    turning_light(d, t, s, bar)
    strings(d, t, s, bar)
    ground(d, t, s, bar, percussion(d, t, s, rng))
    return d


def turning_light(d, t, s, bar):
    """The hook on marimba, kalimba and harp, and what the harp does between."""
    line, inner, flash, wide = [], [], [], []
    for b in list(range(1, 31)) + list(range(39, 44)) + list(range(45, 64)) + [34, 38]:
        far = 0.62 if b in (34, 38) else 1.0
        a, i = beam(b, bar(b), far)
        line, inner = line + a, inner + i
        if b < 5 or 13 <= b <= 30 or b in (34, 38) or 39 <= b:
            flash += [n._replace(pitch=n.pitch + 12, force=n.force * (1.05 if j in (2, 3) else 0.7)) for j, n in enumerate(a) if b < 5 or b in (29, 30, 34, 38) or b >= 53 or j in (2, 3)]
        if b < 5 or b in (29, 30):
            wide += [n._replace(pitch=n.pitch + 12, length=1.0) for n in a]
    d.log("marimba", line + inner)
    d.add("marimba", turning(strokes("marimba", line + inner, Hand(t, 30, late=0.001, loose=0.004), s, ring=0.35, spread=0.3), t, s, 0.4), -20, cut=110, eq=((280, -1.5, 0.9), (2200, -2, 0.8)), hall=0.12, wood=0.12, echo=0.06,
          ride=((1, 2), (4.9, 2), (5, -5), (12.9, -5), (13, -7), (20.9, -7), (21, -8.5), (28.9, -8), (29, 1.5), (30.9, 1.5), (31, -2), (39, -3), (43, -4), (45, -10), (53, -8.5), (60.9, -8), (61, -6), (63, -6)))
    d.log("kalimba", flash)
    d.add("kalimba", turning(mallets(flash, Hand(t, 31, late=0.002, loose=0.004), s, wood=8), t, s, 0.7), -25.5, cut=250, hall=0.22, echo=0.18, ride=((1, 1.5), (4.9, 1.5), (13, -1.5), (28.9, -2), (29, 1.5), (31, -1), (45, -3), (53, -1), (61, 0)))

    # The harp: the hook in ringing tones, small waves where the tune rests, water in the night, stars at the end.
    waves = [("r:2.5 D5:.25 F5:.25 E5:.5 D5:.5", 6), ("r:2.5 C5:.25 D5:.25 E5:.5 G5:.5", 8), ("r:2.5 F5:.25 G5:.25 F5:.5 D5:.5", 10), ("r:2.5 D5:.25 E5:.25 F5:.5 A5:.5", 12),
             ("r:2.5 D5:.25 F5:.25 E5:.5 D5:.5", 14), ("r:2.5 C5:.25 D5:.25 E5:.5 G5:.5", 16), ("r:2.5 F5:.25 G5:.25 F5:.5 D5:.5", 18), ("r:3 G4:.25 A4:.25 Bb4:.25 C5:.25", 20)]
    small = [n for text, b in waves for n in phrase(text, bar(b), 0.55)]
    chords = [n for b, beat, k, c in list(halves(5, 20)) for n in phrase("+".join(PAD[c].split()[:3]) + ":2", bar(b) + beat, 0.5)]
    water = []
    for b, beat, k, c in list(halves(31, 38)) + list(halves(61, 63)):
        a = [n.pitch for n in phrase("+".join(PAD[c].split()) + ":1")]
        way = [a[0], a[1], a[2] + 12, a[3], a[1], a[3] + 12, a[2] + 12, a[1]] if k == 4 else [a[0], a[1], a[2] + 12, a[3]]
        water += [phrase("D4:1.5", bar(b) + beat + i / 2, 0.6 if i == 0 else 0.42 if i % 2 else 0.5)[0]._replace(pitch=p) for i, p in enumerate(way)]
    runs = [n for text, b in (("r:2 D4:.25 E4:.25 G4:.25 A4:.25 C5:.25 D5:.25 E5:.25 G5:.25", 44), ("r:2 A4:.25 Bb4:.25 C5:.25 D5:.25 E5:.25 F5:.25 G5:.25 A5:.25", 52)) for n in phrase(text, bar(b), 0.7)]
    final = phrase("D3:4 | D4:.5 E4:.5 A4:1 D5:.5 E5:.5 A5:1", bar(64) - 4, 0.6)[1:] + phrase("D2+D3+A3:4", bar(64), 0.55)
    whole = wide + small + chords + water + runs + final
    d.log("harp", whole)
    d.add("harp", harp(whole, Hand(t, 32, loose=0.006), s), -22, cut=70, eq=((300, -1.5, 0.9), (3000, 2, 0.8)), side=0.18, width=1.2, hall=0.28, echo=0.14, ride=((1, 0), (4.9, 0), (5, -2), (12.9, -2), (13, -3), (20.9, -3), (29, 0), (31, 0), (38.9, 0), (44, 2), (52, 1), (53, -2), (61, 1)))

    sparks = [(33, 0, "A5"), (33, 2.5, "D6"), (33, 3.5, "E6"), (35, 3, "C6"), (36, 1, "G5"), (37, 0.5, "D6"), (37, 2.75, "A5"), (38, 1.5, "E6"), (61, 2.5, "A5"), (62, 1, "D6"), (63, 2.5, "D6"), (64, 1, "A5"), (64, 2, "E6"), (64, 3, "D6")]
    d.add("sparks", chime([(t.groove(bar(b) + x), phrase(f"{p}:1")[0].pitch, 0.6, 1) for b, x, p in sparks], s, 3.0), -33, cut=500, hall=0.5, echo=0.2)
    d.add("glockenspiel", strokes("glockenspiel", [n._replace(pitch=n.pitch + 12, force=0.45) for n in phrase(SKY, bar(53), 0.9) if n.length >= 1], Hand(t, 33), s, ring=1.2), -33, cut=700, side=-0.3, hall=0.4)


def strings(d, t, s, bar):
    """Counter tunes of the celli, chords, choir, and the driving bows."""
    second = "F3:2.5 E3:.5 D3:1 | D3:2 F3:.5 G3:.5 A3:.5 Bb3:.5 | C4:2 A3:2 | G3:2 C4:.5 D4:.5 E4:.5 C4:.5 | A3:2.5 G3:.5 F3:1 | D3:2 Bb3:.5 A3:.5 G3:.5 F3:.5 | G3:2 D3:2 | E3:1 C3:1 D3:2"
    under = "G3:1 A3:1 Bb3:2 | E3:1 G3:1 C4:1 E4:1 | F4:1.5 E4:.5 C4:1 A3:1 | A3:1 C4:1 E4:1 C4:1 | D4:1.5 C4:.5 A3:1 F3:1 | G3:1 C4:1 E4:1 G3:1 | F4:1.5 D4:.5 Bb3:1 F3:1 | A3:1 D4:1 C4:1 E4:1"
    home = "D3:2 F3:2 | E3:1 C3:1 E3:1 A3:1 | G3:2 E3:2 | F3:1 D3:1 F3:1 Bb3:1 | A3:2 C4:2 | C4:1 A3:1 E3:2 | D3:1 F3:1 G3:1 C4:1 | A3:1 F3:1 D3:2"
    above = "Bb3:2 D4:1 F4:1 | G3:2 E4:1 C4:1 | A3:1.5 C4:.5 D4:2 | F4:1 E4:1 C4:2 | D4:2 Bb3:1 D4:1 | E4:1.5 D4:.5 C4:1 G3:1 | Bb3:1 D4:1 A3:1 E3:1 | F3:1 A3:1 D4:2"
    counter = [n for text, b, f in ((second, 13, 0.62), (under, 21, 0.7), (home, 45, 0.78), (above, 53, 0.85)) for n in phrase(text, bar(b), f, bar=4)]
    counter += phrase("D3:2 F3:2 | E3:2 C3:2 | Bb2:2 D3:2 | A2:4", bar(35), 0.55, bar=4) + phrase("D3:4 | E3:4 | F3:4 | G3:4 | Bb3:2 F3:2 | A3:2 r:2", bar(39), 0.62, bar=4) + phrase("Bb2:4 | G2:4 | A2:2 D3:2 | D3:5.5", bar(61), 0.5, bar=4)
    d.log("celli", counter)
    d.add("celli", sing("celli", counter, Hand(t, 40, loose=0.006), s), -23.5, cut=65, eq=((300, -1.5, 0.8),), side=0.2, hall=0.3, ride=((13, 0), (31, -1), (45, 0.5), (61, -2)))
    brass = [n for text, b in ((home, 45), (above, 53)) for n in phrase(text, bar(b), 0.8)]
    d.add("trombones", sing("trombones", brass, Hand(t, 41, loose=0.005), s, bite=0.8), -26, cut=80, side=-0.2, hall=0.3, ride=((45, -1.5), (52.9, -1.5), (53, 0)))
    d.add("tuba", sing("tubas", [n for b, beat, k, c in list(halves(43, 44)) + list(halves(53, 60)) for n in phrase(f"{ROOT[c]}:{k}", bar(b) + beat, 0.7)], Hand(t, 42), s), -29, cut=40, top=1200, hall=0.2)

    warm = [n for b, beat, k, c in list(halves(9, 28)) + list(halves(31, 63)) for n in phrase(MIDDLE[c] + f":{k}", bar(b) + beat, 0.5)] + phrase("F3+A3+D4:5.5", bar(64), 0.45)
    d.add("violas", sing("violas", warm, Hand(t, 43, loose=0.008), s, bite=0.3), -27, cut=160, width=1.3, hall=0.35, ride=((9, 0), (13, -1), (21, 0), (31, 1), (45, -3), (52.9, -3), (53, -2), (60.9, -2), (61, 1), (64, -2)))
    # Plucked strings on the two places where the beam is bright.
    plucked = [n for b, beat, k, c in halves(13, 20) for x in (1.5, 3.5) if beat <= x < beat + k for n in phrase(MIDDLE[c] + ":.25", bar(b) + x, 0.6)]
    d.add("plucked celli", strokes("celliPizz", plucked, Hand(t, 44, loose=0.005), s, ring=0.4, roll=0.008), -26, cut=130, side=-0.25, hall=0.2, wood=0.1)

    drive = []
    for b in list(range(21, 29)) + list(range(39, 44)) + list(range(45, 61)):
        some = CHORDS[b - 1].split()
        for i in range(16):
            r, f, e = DRIVE[some[i * len(some) // 16]]
            tone = {0: r, 3: f, 6: e, 8: r, 11: f, 14: e}.get(i)
            if tone or b >= 39:
                drive += phrase(f"{tone or r}:.25", bar(b) + i / 4, 0.8 if tone else 0.42)
    d.log("spiccato", drive)
    d.add("spiccato", strokes("spiccato", drive, Hand(t, 45, loose=0.004), s, ring=0.12, spread=0.3), -24, cut=75, eq=((2200, 2, 0.8),), side=0.15, hall=0.2, ride=((21, -1), (28, -1), (39, -7), (43, -2), (45, -1), (53, 0), (60, 0)))

    for a, b, level, force in ((21, 28, -26.5, 0.65), (41, 44, -27, 0.7), (45, 52, -27, 0.65), (53, 60, -24.5, 0.85)):
        parts = [(bk + beat / 4, n / 4, " ".join(PAD[c].split()[1:]), force) for bk, beat, n, c in halves(a, b)]
        d.add(f"choir {a}", section(held(parts, t), s, 52, late=0.03), level, cut=170, top=7000, width=1.4, hall=0.5)
    pads = [(b + beat / 4, n / 4, PAD[c], 0.55) for b, beat, n, c in halves(1, 63)] + [(64, 1.4, PAD["Dm"], 0.55)]
    d.add("pad", cloud(held(pads, t), s, 9, open_to=1600, closed=380, rise=0.4, fall=1.0), -30.5, cut=130, eq=((300, -2, 0.8),), hall=0.2, ride=((1, 0), (31, 2.5), (38, 2.5), (39, 0), (61, 1.5), (64, 1)))


def ground(d, t, s, bar, heavy):
    """The bass: long root, a push on the last sixteenth before the stick, silence for the stick, and a way on to the next root."""
    low, plan = [], list(halves(1, 64))
    for i, (b, beat, n, c) in enumerate(plan):
        r, f, e = ROOT[c], FIFTH[c], EIGHT[c]
        if b < 3 or b == 44:
            low += phrase(f"{r}:2", bar(b), 0.8) if b == 44 else []
            continue
        if 31 <= b <= 38 or b >= 61:
            low += phrase(f"{r}:{n if b < 64 else 5}", bar(b) + beat, 0.6)
            continue
        if n == 2:
            line = f"{r}:1.25! r:.25 {f}:.5" if beat == 0 else f"r:.5 {r}:.75! r:.25 {f}:.5"
        elif 53 <= b <= 60:
            line = f"{r}:.65! r:.1 {r}:.25 r:.25 {f}:.25 {e}:.4 r:.1 {r}:.4! r:.1 {r}:.5 {f}:.4 r:.1 {e}:.25 {f}:.25"
        elif b % 2:
            line = f"{r}:1.4! r:.35 {r}:.25? r:.5 {r}:.5 {f}:.5 {e}:.5/"
        else:
            line = f"{r}:.65! r:.1 {r}:.25 r:.5 {f}:.5 r:.5 {e}:.5/ r:.25 {f}:.25 {r}:.5"
        now = phrase(line, bar(b) + beat, 0.75)
        if n == 4 and not b % 2 and b < 53 and i + 1 < len(plan):
            now[-1] = now[-1]._replace(pitch=step_to(c, plan[i + 1][3]))
        low += now
    low += phrase("Bb1:.5! C2:.5!", bar(3) - 1, 0.6)
    d.log("bass", low)
    d.add("bass", tucked(bass(low, Hand(t, 50, late=0.004, loose=0.003), s), heavy, t), -20.5, cut=36, top=900, eq=((75, 1.5, 0.8), (260, -1.5, 0.8)), width=0.2, ride=((3, 0), (31, -3), (38.9, -3), (39, -1), (45, 0.5), (60.9, 0.5), (61, -2), (64, -2)))


def in_tune(hits, hand, seconds, **how):
    """`beaten` on drums that are tuned for this piece: the small tabla of the recordings rings on C sharp and the toms between the tones;
    here the tabla stands on D, the toms on D, G and A, and the stick on A."""
    before = {k: DRUMS[k] for k in "NUtkOohX"}
    DRUMS.update({k: (v[0], {"O": -5.6, "o": -5.5, "h": -7.5, "X": -7.15, "U": -1.2}.get(k, 0.85), *v[2:]) for k, v in before.items()})
    stroke.cache_clear()
    try:
        return beaten(hits, hand, seconds, **how)
    finally:
        DRUMS.update(before)
        stroke.cache_clear()


def roll(at, letters, soft, strong):
    """Thirty-seconds on the tabla, growing."""
    n = len(letters)
    return [(at + i / 8, c, soft + (strong - soft) * i / (n - 1)) for i, c in enumerate(letters) if c != "."]


def percussion(d, t, s, rng):
    """Kick on one, dry stick on three, frame drum around them, tabla in sixteenths inside. Gives back the heavy strokes, so that the bass can step aside."""
    bar = t.bar
    sway = ["G'.tk N,.tk .kN,. G.tk", "G'.tk N,.kG .kN,. U.tk"]
    quick = ["G'ktk N,ktG .kN,k G.tk", "G'ktk N,.kG tkN,k UktN"]
    turn = ["G'.tk N,.kG .kNk ....", "G'.tk N,ktN .kUk ...."]
    light = ["g'... .... ..t. k...", "g'... ...k ..U. ...."]
    tabla = groove(sway, 1, 12, t, rng, turn) + groove(quick, 13, 30, t, rng, turn) + groove(light, 31, 38, t, rng, level=0.85)
    tabla += groove(sway, 39, 42, t, rng, build=0.2) + groove(quick, 43, 43, t, rng) + groove(quick, 45, 60, t, rng, turn, build=0.1) + groove(light, 61, 63, t, rng, level=0.8)
    for b in (4, 8, 12, 16, 20, 24, 28, 48, 52, 56, 60):
        tabla += roll(bar(b) + 3, ["NkNkNkNN", "UktkNkNk", "NtkNtkNN"][b // 4 % 3], 0.35, 0.8)
    tabla = [x for x in tabla if not bar(30) + 1.9 < x[0] < bar(31) - 0.01]
    d.add("tabla", in_tune(tabla, Hand(t, 60, loose=0.003), s, sides={"N": 0.18, "t": 0.24, "k": 0.06, "U": 0.14}), -20.5, "beat", cut=60, eq=((3500, 1.5, 0.8),), wood=0.12, hall=0.05)

    round_ = ["D'..k ..kD T'..k D.k.", "D'..k ..k. T'.kD .kT."]
    frame = groove(round_, 1, 30, t, rng, ["D'..k ..kD T'.kT .TTT"]) + groove(["D'... .... ..D. ....", "D'... .... .... D.k."], 31, 38, t, rng, level=0.75) + groove(round_, 39, 43, t, rng, build=0.2) + groove(round_, 45, 60, t, rng, ["D'..k ..kD T'.kT .TTT"])
    frame = [(b, c.upper(), f) for b, c, f in frame if not bar(30) + 1.9 < b < bar(31) - 0.01]
    d.add("frame drum", drum(frame, Hand(t, 61, loose=0.004), s, {"D": -0.05, "T": 0.12, "K": -0.25}), -23, "beat", cut=50, wood=0.2, hall=0.05)

    kick = groove(["K'... ...K ..K. ....", "K'..K .... ..K. ...K"], 1, 30, t, rng) + groove(["K'... .... ..K. ....", "K'... ...K ..K. ...."], 39, 43, t, rng) + groove(["K'... ...K ..K. ....", "K'..K .... ..K. ...K"], 45, 52, t, rng) + groove(["K'..K ..K. K'.K. ..K.", "K'..K ..K. K'..K ..KK"], 53, 60, t, rng)
    kick = [x for x in kick if not bar(30) + 1.9 < x[0] < bar(31) - 0.01]
    d.add("kick", beaten(kick, Hand(t, 62, loose=0.002), s), -23.5, "beat", cut=40, top=3500)
    stick = [(bar(b) + 2, "X", f) for b, f in [(b, 0.8) for b in range(1, 30)] + [(b, 0.7) for b in range(41, 44)] + [(b, 0.95) for b in range(45, 53)]]
    stick += [(bar(b) + x, "X", 0.9) for b in range(53, 61) for x in (1, 3)]
    stick += [(bar(b) + 3.25, "c", 0.35) for b in range(2, 30, 2)] + [(bar(b) + 1.75, "c", 0.3) for b in range(5, 30, 4)]
    d.add("stick", in_tune(stick, Hand(t, 63, loose=0.002), s, sides={"c": 0.4, "X": -0.04}, spread=0.04), -23, "beat", cut=220, top=7000, wood=0.25, hall=0.12)

    great = [(bar(b), "B", f) for b, f in ((1, 0.85), (5, 0.7), (9, 0.6), (13, 0.8), (17, 0.65), (21, 0.95), (25, 0.85), (29, 0.8), (31, 0.6), (35, 0.5), (39, 0.7), (41, 0.8), (44, 1), (45, 1), (49, 0.9), (53, 1), (57, 0.95), (61, 0.8), (64, 0.7))]
    great += groove(["O... .... .... ..o.", ".... .... ..o. .oh."], 13, 19, t, rng, level=0.8) + groove([".... ..o. o.oo OOOO"], 20, 20, t, rng) + groove(["O'..o ..O. ..o. O.o.", "O'..o ..O. ..oO ..h."], 21, 27, t, rng, level=0.9)
    great += groove(["O'..o ..O. h.oh ooOO"], 28, 28, t, rng) + groove(["O'... .... O... ....", "O'... ..o. O... o.o."], 39, 40, t, rng) + groove(["O'..o ..O. O..o ..O."], 41, 42, t, rng) + groove(["O'ooo Oooo Oooo OOOO"], 43, 43, t, rng)
    great += groove([".... .... .... O'.O'."], 44, 44, t, rng)
    great += groove(["O'..O ..o. O'..o h.o.", "O'..O ..oO O'.h. O.oo"], 45, 51, t, rng) + groove(["O'..O ..o. hhoo OOOO"], 52, 52, t, rng)
    great += groove(["O'..O ..O. o.hO ..O.", "O'..O ..O. o.hO .oOO"], 53, 59, t, rng) + groove(["O'..O ..O. hhoo OOOO"], 60, 60, t, rng)
    d.add("great drums", in_tune(great, Hand(t, 64, loose=0.004), s, sides={"o": -0.28, "h": 0.32, "O": 0.1}), -22, "beat", cut=36, hall=0.28, wood=0.05)
    d.add("boom", boom([(float(t.at(bar(b))), f) for b, f in ((1, 0.7), (21, 0.9), (44, 0.8), (45, 1), (53, 1), (61, 0.7), (64, 0.5))], s, hz=44), -34, "beat", cut=25, top=180)
    d.add("timpani", sing("timpaniRoll", phrase("A2:2", bar(20) + 2, 0.6) + phrase("A2:4", bar(43), 0.7) + phrase("A2:4", bar(44), 0.8) + phrase("A2:2", bar(52) + 2, 0.7), Hand(t, 65), s), -29, "beat", cut=60, hall=0.25, ride=((20.5, -6), (20.95, 0), (43, -8), (44.1, -1), (44.4, -6), (44.95, 2), (45, 0), (52.5, -4), (52.95, 0)))

    metal = [(bar(b), "S", f) for b, f in ((13, 0.5), (21, 0.8), (39, 0.45), (45, 1), (53, 0.8))]
    metal += [(bar(b), "C", f) for b, f in ((21, 0.7), (25, 0.5), (44, 0.6), (45, 0.9), (49, 0.6), (53, 0.95), (57, 0.85), (61, 0.55))] + [(bar(b), "y", 0.5) for b in (5, 9, 29, 31, 35)]
    metal += [(bar(b) + x, "i", 0.4) for b, x in ((1, 1.5), (3, 1.5), (31, 1.5), (33, 1.5), (35, 1.5), (37, 1.5), (62, 1.5), (64, 0))]
    d.add("cymbals", beaten(metal, Hand(t, 66), s, {"C": 0.25, "S": -0.2, "i": 0.5}), -31, "beat", cut=250, hall=0.3)
    d.add("riser", riser([(float(t.at(bar(b) - n)), float(t.at(bar(b))), f) for b, n, f in ((21, 4, 0.7), (45, 10, 1), (53, 4, 0.8))], s), -36, "beat", hall=0.2)

    seeds = [(bar(b) + i / 4, "H", (0.6 if i % 4 == 2 else 0.42 if i % 4 == 0 else 0.26) * (0.75 if b < 13 else 1)) for b in list(range(3, 30)) + list(range(41, 44)) + list(range(45, 61)) for i in range(16) if b >= 13 or i % 2 == 0 or i in (7, 15)]
    d.add("gourd", drum(seeds, Hand(t, 67, late=0.002, loose=0.003), s, {"H": 0.5}), -30, "beat", cut=600, top=11000, wood=0.12)
    bronze = [(bar(b) + x, "R", f) for b in list(range(13, 29)) + list(range(45, 61)) for x, f in ((1, 0.55), (3, 0.65))] + [(bar(b) + 2, "J", 0.7) for b in list(range(21, 29)) + list(range(45, 61))]
    d.add("sistrum", drum(bronze, Hand(t, 68, loose=0.005), s, {"R": -0.5, "J": -0.4}), -31, "beat", cut=900, top=11000, wood=0.15, hall=0.1)
    hands = [(bar(b) + 2, "C", 0.8) for b in list(range(21, 29)) + list(range(45, 53))] + [(bar(b) + x, "C", f) for b in range(53, 61) for x, f in ((1, 0.8), (3, 0.9))]
    d.add("claps", drum(hands, Hand(t, 69, late=0.003, loose=0.004), s), -28, "beat", cut=350, top=8000, wood=0.35, hall=0.14)
    return [(b, 1.0) for b, c, f in great if c in "BO"] + [(b, 0.7) for b, _, _ in kick]
