"""Games before the Temple: the temple of Ephesus and the statue at Olympia. 112 beats a minute, 4/4, on D with much C and G major.

A round dance. Everything skips to long, short, two even ones (x..x x.x.): lute, lyre, bass and drums. The first tune is three jumps, each a
step higher than the last, a landing, and at the second try a jump over the bar and a run home. It starts with the D E A of the main theme,
so that the theme, when it crowns the piece, sounds like what the dance was about. The second tune is a hymn that leaps a sixth and walks down."""
import numpy as np

from kit import RATE, count, dice, fade, put
from music_band import bass, cloud, harp, held, lyre, neighbour, oud, santur, section, solo
from music_desk import Desk, Hand, Note, Time, awake, cached, midi, moved, phrase, steps, swell
from music_drums import drum
from music_hall import DRUMS, SAMPLES, beaten, bent, boom, endless, groove, nearest, read, riser, sing, strokes, turned
from music_overture import THEME

# The runners: jump, higher, higher, land. Jump, higher, over the bar, and home.
ASK = "D4:.75 E4:.25 A4:1! A4:.75 B4:.25 A4:.5 G4:.5 | E4:.75 G4:.25 C5:1! C5:.75 D5:.25 C5:.5 A4:.5 | G4:.75 B4:.25 D5:1! D5:.75 E5:.25 D5:.5 B4:.5 | A4:2.5 r:1.5"
TELL = "D4:.75 E4:.25 A4:1! A4:.75 B4:.25 A4:.5 G4:.5 | E4:.75 G4:.25 C5:1! C5:.75 D5:.25 E5:1 | F5:1! E5:.5 C5:.5 D5:.75 B4:.25 G4:.5 E4:.5 | D4:2.5! r:1.5"
# What the clarinet has to say below the answer, in thirds, and what celli sing against the whole tune, the second time with horns.
BELOW = "A3:.75 C4:.25 D4:1! F4:.75 G4:.25 F4:.5 E4:.5 | C4:.75 E4:.25 G4:1! A4:.75 B4:.25 C5:1 | A4:1! C5:.5 A4:.5 B4:.75 G4:.25 E4:.5 C4:.5 | A3:2.5 r:1.5"
AGAINST = "F3:2 E3:1 D3:1 | C3:1.5 D3:.5 E3:2 | D3:2 B3:1 G3:1 | F3:1 G3:.5 A3:.5 C4:1 A3:1 | F3:2 E3:1 D3:1 | G3:2 A3:1 G3:1 | A3:2 G3:1 B3:1 | A3:3 r:1"
AGAIN = "F3:2 E3:1 D3:1 | G3:2 E3:1 C3:1 | G3:2 B3:1 E3:1 | F3:1 G3:.5 A3:.5 C4:1 A3:1 | F3:2 E3:1 D3:1 | E3:2 A3:1 G3:1 | A3:2 G3:1 B3:1 | A3:3 r:1"
# The hymn: a sixth up and slowly down, a sixth up from the next step, then the summit and the way home.
HYMN = "G4:1.5 G4:.5 E5:2! | D5:2.5 C5:.5 B4:1 | A4:1.5 A4:.5 F5:2! | E5:2.5 D5:.5 C5:1 | D5:1.5 E5:.5 F5:1 D5:1 | G5:2! E5:1 C5:1 | C5:1 A4:1 B4:1.5 C5:.5 | D5:4"
ALTO = "r:2 C4:.5 D4:.5 E4:1 | G4:2 D4:1 G4:1 | r:2 C4:.5 D4:.5 F4:1 | G4:2 E4:1 G4:1 | A4:2 D4:1 A4:1 | G4:1 C5:1 G4:1 E4:1 | F4:1 A4:1 G4:2 | A4:3 r:1"
# Noon: one voice between the columns.
NOON = "r:1 E4:.5 A4:.5 C5:2 | B4:1.5* A4:.5 G4:2 | r:1 A4:.5 B4:.5 C5:1 A4:1 | G4:1.5 A4:.5 E4:2 | r:1 D4:.5 F4:.5 A4:1 D5:1/ | E5:2~ D5:.5 C5:.5 A4:1 | C5:1 A4:1 B4:.5* C5:.5 G4:1 | A4:3 r:1"

RUN = ["D", "C", "G", "Am", "D", "C", "F G", "D"]
RUN2 = ["D", "Am", "G", "F", "D", "C", "F G", "D"]
RUN3 = ["D", "C", "Em", "F", "D", "Am", "F G", "D"]
FORM = [("riff", 1, 4), ("runners, reeds", 5, 12), ("runners, strings", 13, 20), ("ring", 21, 24), ("hymn", 25, 32), ("hymn, higher", 33, 40),
        ("noon", 41, 48), ("gathering", 49, 52), ("runners, everybody", 53, 60), ("the theme crowns", 61, 68), ("home", 69, 73)]
CHORDS = (["D", "D2", "C", "G"] + RUN + RUN2 + ["D", "D2", "C", "G"] + ["C", "G", "F", "C", "Dm", "Am", "F G", "D"] * 2 + ["Am", "G", "F", "C", "Dm", "Am", "F G", "D"]
          + ["D", "C", "F", "G"] + RUN3 + ["F", "C", "G", "D", "Dm", "Am", "F C", "D"] + ["F G", "D", "F G", "D", "D"])

# In these bars everything stops on the third beat, and only the drums go on.
STOPS = (24, 52)

ROOT = {"D": "D2", "Dm": "D2", "C": "C2", "G": "G1", "Am": "A1", "F": "F1", "Em": "E1"}
PAD = {"D": "D3 A3 D4 E4 A4", "Dm": "D3 A3 D4 F4 A4", "C": "C3 G3 C4 E4 G4", "G": "G2 D3 B3 D4 G4", "Am": "A2 E3 C4 E4 A4", "F": "F2 C3 A3 C4 F4", "Em": "E3 B3 D4 E4 G4"}
# The riff, sixteenths: the lute has the skip, the lyre the gaps.
RIFF = {
    "D": "D3! . . A3 D4 . E4 . D4! . . A3 D4 . C4 .", "D2": "D3! . . A3 D4 . E4 . G4! . E4 D4 C4 . A3 C4", "Dm": "D3! . . A3 D4 . F4 . D4! . . A3 C4 . A3 .",
    "C": "C3! . . G3 C4 . D4 . E4! . . C4 D4 . C4 G3", "G": "G2! . . D3 G3 . B3 . D4! . . B3 A3 . G3 A3", "Am": "A2! . . E3 A3 . C4 . E4! . . C4 B3 . A3 .",
    "F": "F3! . . C4 A3 . C4 . F3! . . C4 D4 . C4 .", "Em": "E3! . . B3 G3 . B3 . E4! . . B3 D4 . B3 .", "F G": "F3! . . C4 A3 . C4 . G3! . . D4 B3 . D4 .", "F C": "F3! . . C4 A3 . C4 . C3! . . G3 E4 . C4 .",
}
GAPS = {
    "D": ". . A4+D5 . . . E5! D5 . . A4+D5 . . . C5! A4", "D2": ". . A4+D5 . . . E5! G5 . . A4+D5 . . . E5! D5", "Dm": ". . A4+D5 . . . F5! D5 . . A4+D5 . . . C5! A4",
    "C": ". . G4+C5 . . . E5! D5 . . G4+C5 . . . D5! C5", "G": ". . G4+B4 . . . D5! B4 . . G4+B4 . . . A4! G4", "Am": ". . A4+C5 . . . E5! C5 . . A4+C5 . . . B4! A4",
    "F": ". . A4+C5 . . . D5! C5 . . A4+C5 . . . D5! A4", "Em": ". . G4+B4 . . . E5! D5 . . G4+B4 . . . B4! G4", "F G": ". . A4+C5 . . . C5! A4 . . B4+D5 . . . D5! B4", "F C": ". . A4+C5 . . . C5! A4 . . G4+C5 . . . E5! C5",
}
# Four tones for the running sixteenths of sunlight, and their order.
SUN = {"D": "D4 A4 D5 E5", "Dm": "D4 F4 A4 D5", "C": "E4 G4 C5 E5", "G": "D4 G4 B4 D5", "Am": "E4 A4 C5 E5", "F": "F4 A4 C5 D5", "Em": "E4 G4 B4 D5"}
LIGHT = (0, 2, 1, 3, 2, 1, 3, 1, 0, 2, 1, 3, 2, 3, 1, 2)
# The recorded tabla rings on E flat; here each of its strokes is let down until it sings with D.
TABLA = {"G": (("ghe4", -0.45), ("ghe8", 0), ("ghe1", -0.25)), "g": (("ghe7", 1), ("ghe3", -1.45), ("ghe2", 0.9)), "N": (("na", -1.15), ("na_o", -1.05), ("na_s", -1.3)),
         "U": (("tun1", -1.2), ("tun2", -1.23), ("tun3", -1.25)), "t": (("te1", -1.1), ("te2", -1), ("te_ne", -1.3), ("te_m", -1))}
RING = {"G": (0.42, 0), "g": (0.9, 0), "N": (0.5, -3), "U": (0.8, -3), "t": (0.25, -6)}
DRUMS |= {f"{file} on D": ([f"tabla/tabla_{file}"], tone, *RING[k], None, None) for k, files in TABLA.items() for file, tone in files}
# What the celli dig in, sixteenths, on root, fifth and third.
DIG = "R . R R 5 . R . R . R 5 3 . 5 ."


def tuned(strokes):
    """Hands the tabla's strokes to its tuned recordings, one after another."""
    turn = {}
    for beat, letter, force in sorted(strokes):
        if letter in TABLA:
            turn[letter] = turn.get(letter, -1) + 1
            letter = TABLA[letter][turn[letter] % len(TABLA[letter])][0] + " on D"
        yield beat, letter, force


def halves(first, last):
    """(bar, beat, beats, chord) for every chord between two bars."""
    for b in range(first, last + 1):
        some = CHORDS[b - 1].replace("D2", "D").split()
        for i, c in enumerate(some):
            yield b, i * 4 // len(some), 4 // len(some), c


def dance(notes):
    """Light feet: even eighths are short, long tones leave air before the next step, the skip itself stays tied."""
    return [n._replace(length=n.length * 0.72 if n.length == 0.5 else n.length - 0.11 if n.length in (1, 1.5) else n.length) for n in notes]


def walk(spans, bar, style):
    """The bass: skips on the root and its octave, and walks into the next root on the fourth beat. `spans` come from `halves`."""
    out, spans = [], list(spans)
    for i, (b, beat, n, c) in enumerate(spans):
        r = midi(ROOT[c])
        to = midi(ROOT[spans[i + 1][3]]) if i + 1 < len(spans) else 38
        way = 1 if to < r else -1
        near = neighbour(to, way)
        far = r - 5 if to == r else neighbour(near, way)
        at = bar(b) + beat
        if n == 2:
            line = ((0, r, 0.65, 0.85), (0.75, r, 0.2, 0.55), (1, r + 12, 0.38, 0.65), (1.5, near, 0.42, 0.6))
        elif style == "skip":
            line = ((0, r, 0.65, 0.9), (0.75, r, 0.2, 0.55), (1, r + 12, 0.36, 0.7), (1.5, r + 7, 0.36, 0.55), (2, r, 0.65, 0.8), (2.75, r, 0.2, 0.5), (3, far, 0.42, 0.68), (3.5, near, 0.42, 0.62))
        elif style == "walk":
            line = ((0, r, 0.85, 0.9), (1, r + 7, 0.6, 0.65), (1.75, r + 7, 0.2, 0.5), (2, r + 12, 0.8, 0.78), (3, far, 0.42, 0.68), (3.5, near, 0.42, 0.64))
        elif style == "stride":
            line = ((0, r, 1.3, 0.85), (1.5, r, 0.4, 0.55), (2, r + 7, 0.85, 0.7), (3, far, 0.45, 0.62), (3.5, near, 0.45, 0.6))
        else:
            line = ((0, r, 3.7, 0.6),)
        out += [Note(at + x, p, d, f) for x, p, d, f in line]
    return out


def bowed(notes, hand, seconds, players=3):
    """Violins that dance: a new bow for every tone. The recordings take their time to speak, so each tone is taken from where the string already sings."""
    plan = [(round(hand.when(n.beat), 5), n.pitch, round(float(hand.time.at(n.beat + n.length) - hand.time.at(n.beat)), 5), n.force) for n in sorted(notes)]
    seed = int(hand.rng.integers(1 << 30))

    def make():
        out = np.zeros((count(seconds) + count(2), 2))
        for who in range(players):
            rng, place = dice([seed, who]), who / max(players - 1, 1) * 2 - 1
            for at, pitch, length, force in plan:
                own, _, name, _ = nearest("violins", pitch, force, rng)
                ratio = 2 ** ((pitch + place * 0.06 + rng.normal(0, 0.015) - own) / 12)
                m = count(length + 0.2)
                x = bent(endless("violins", name, round((length + 0.2) * ratio * 1.03 + 0.7, 1))[count(rng.uniform(0.2, 0.3)):], ratio, m)
                u = np.arange(len(x)) / RATE
                bow = np.sin(np.pi / 2 * np.clip(u / 0.035, 0, 1)) * (1 + 0.4 * np.exp(-u / 0.07)) * np.cos(np.pi / 2 * np.clip((u - length) / 0.2, 0, 1)) ** 1.8
                put(out, turned(x * bow[:, None], place * 0.4), at + rng.uniform(0, 0.012), force ** 1.15 / players ** 0.6)
        return out[:count(seconds)]
    return awake(cached(make, "bowed", plan, seed, seconds, players, 1))


def kettles(hits, hand, seconds):
    """Kettledrums tuned to the chords. `hits` are (beat, tone, force)."""
    files = ((49.49, "Timpani3"), (54.6, "Timpani5"))
    out, skins = np.zeros((count(seconds) + count(3), 2)), {}
    for i, (beat, pitch, force) in enumerate(sorted(hits)):
        own, file = min(files, key=lambda f: abs(f[0] - pitch))
        key = (pitch, i % 2)
        if key not in skins:
            x = read(SAMPLES / f"timpani/{file}_Hit_v3_rr{i % 2 + 1}_Sum.wav")
            x = x[max(int(np.argmax(np.abs(x).max(axis=1) > np.abs(x).max() * 0.1)) - 24, 0):][:count(2.6)]
            ratio = 2 ** ((pitch - own) / 12)
            x = fade(bent(x, ratio, int(len(x) / ratio) - 4)[:count(1.5)], 0, 0.7)
            skins[key] = x / np.sqrt((x[:count(0.4)] ** 2).mean()) * 0.1
        put(out, skins[key] * hand.touch(force, 0.05) ** 1.3, hand.when(beat))
    return awake(out[:count(seconds)])


def make():
    """Puts the whole piece on the desk."""
    t = Time(112, 4, ((1, 1), (40.5, 1), (41.5, 0.965), (48, 0.965), (50, 1), (71, 1), (71.9, 0.9), (72.9, 0.84), (74, 0.84)), (0, 0.002, 0.006, 0.009))
    d = Desk("marble", t, 73, [(n, a) for n, a, _ in FORM], seed=11, hall=2.6, tail=4.0)
    d.arc, d.light, d.sparkle = ((1, 0.4), (5, 0.2), (13, -0.4), (25, 0.2), (33, 0.6), (40, 0.8), (41, -1.4), (48, -1.4), (50, -0.4), (53, 0.5), (60.9, 0.7), (61, 1.8), (68, 1.8), (69, 1.4), (73, 0.4)), 5.0, 1.6
    s, bar = d.seconds, t.bar

    # ---- the runners ----
    ask, tell = phrase(ASK, bar(5), 0.74, bar=4), phrase(TELL, bar(9), 0.78, bar=4)
    one = swell(ask, 0.6, 0.15) + swell(tell, 0.6, 0.15)
    d.tune = one
    below = phrase(BELOW, bar(9), 0.7, bar=4)
    d.log("clarinet", ask)
    d.log("aulos", tell)
    d.log("below", below)
    d.add("clarinet", sing("clarinet", dance(ask), Hand(t, 1, late=-0.04, loose=0.005), s, shake=(5.0, 0.1)), -18.5, cut=130, eq=((2600, 1.5, 0.8),), side=-0.12, hall=0.26, wood=0.08, echo=0.08)
    d.add("clarinet below", sing("clarinet", dance(below), Hand(t, 2, late=-0.04, loose=0.005), s), -26, cut=130, side=-0.3, hall=0.28, wood=0.08)
    d.add("oboe", sing("oboe", dance(tell), Hand(t, 3, loose=0.005), s, shake=(5.4, 0.12)), -22.5, cut=220, eq=((1320, -4.5, 0.9), (3000, -2.5, 0.8)), side=0.14, hall=0.28, echo=0.08)
    d.add("aulos", solo(dance(tell), Hand(t, 4, loose=0.006), s, "aulos", 71, -3, scoop=0.3), -20.5, cut=200, eq=((1320, -4, 0.9),), side=0.08, hall=0.26, wood=0.06, echo=0.08)

    two = moved(one, 8 * 4)
    high_two = [n._replace(pitch=n.pitch + 12) for n in two]
    d.log("violins", high_two)
    d.add("violins", bowed(dance(high_two), Hand(t, 5, late=-0.012, loose=0.004), s), -18, cut=230, eq=((900, 3.5, 0.6), (3400, -4, 0.6)), side=-0.15, hall=0.3)
    d.add("low violins", bowed(dance(two), Hand(t, 6, late=-0.006, loose=0.005), s) + sing("violas", dance(two), Hand(t, 51, late=-0.015, loose=0.005), s) * 0.6, -20, cut=190, eq=((3400, -4, 0.6),), side=0.1, hall=0.28)
    bite = dance(two)
    d.add("bows", strokes("spiccato", bite, Hand(t, 7, loose=0.003), s, ring=0.1, spread=0.2), -26.5, cut=200, side=-0.05, hall=0.2)
    # a flute sings with the violins: it gives their high octave its core
    d.add("violins flute", sing("flute", dance(high_two), Hand(t, 54, late=-0.01, loose=0.004), s), -23.5, cut=400, side=-0.05, hall=0.3)
    spark = high_two + [n._replace(beat=n.beat + 40 * 4) for n in high_two if n.beat < bar(20)]
    d.add("tune santur", santur(spark, Hand(t, 50, loose=0.003), s), -27.5, cut=350, eq=((3400, -3, 0.7),), side=0.12, hall=0.22)
    d.add("tune lyre", lyre(one, Hand(t, 8, loose=0.003), s), -27, cut=200, eq=((2800, 2, 0.9),), side=0.1, hall=0.2, wood=0.1)

    against = phrase(AGAINST, bar(13), 0.62, bar=4) + phrase(AGAIN, bar(53), 0.75, bar=4)
    d.log("celli", against)
    d.add("celli", sing("celli", against, Hand(t, 9, late=-0.02, loose=0.006), s), -25.5, cut=60, eq=((420, -3, 0.7),), side=0.22, hall=0.28)
    # small answers of the reeds where the strings land
    chirp = phrase("r:1.5 C5:.25 D5:.25 E5:.5 C5:.5 A4:.5 E4:.5", bar(16), 0.7) + phrase("r:1.5 A4:.25 B4:.25 D5:.5 B4:.5 A4:.5 r:.5", bar(20), 0.6)
    chirp += moved(chirp[:6], 40 * 4)
    d.log("chirp", chirp)
    d.add("chirp", sing("oboe", dance(chirp), Hand(t, 10, loose=0.004), s), -27, cut=250, eq=((1320, -4, 0.9),), side=0.3, hall=0.3, echo=0.1)

    # ---- the ring: lute and lyre alone in the middle, horns call from the steps ----
    ring = phrase("D5:.75! E5:.25 D5:.5 A4:.5 C5:.75 D5:.25 C5:.5 G4:.5 | A4:.75! C5:.25 D5:.5 E5:.5 G5:1! E5:.5 D5:.5 | E5:.75! G5:.25 E5:.5 D5:.5 C5:.75 D5:.25 C5:.5 G4:.5 | B4:.75! D5:.25 G5:.5 D5:.5 G5:1! r:1", bar(21), 0.8, bar=4)
    d.log("santur", ring)
    d.add("santur", santur(ring, Hand(t, 11, loose=0.004), s), -18.5, cut=200, side=0.18, hall=0.22, wood=0.1, echo=0.14)
    d.add("ring pizz", strokes("violinsPizz", ring, Hand(t, 12, loose=0.004), s, ring=0.3), -23, cut=180, side=-0.2, hall=0.25)
    d.add("ring flute", sing("flute", dance(ring), Hand(t, 53, loose=0.005), s, shake=(5.2, 0.12)), -22, cut=300, side=0.05, hall=0.3, echo=0.08)
    call = phrase("r:2 C4:.75 D4:.25 G4:1", bar(23), 0.8) + phrase("r:1 G3:.75 B3:.25 D4:.75 G4:.25 D4:1", bar(24), 0.9)
    d.log("call", call)
    d.add("call", sing("horns", call, Hand(t, 13, loose=0.005), s), -23.5, cut=90, side=-0.2, hall=0.45)

    # ---- the hymn ----
    hymn = phrase(HYMN, bar(25), 0.78, bar=4)
    d.log("horns", hymn)
    d.add("horns", sing("horns", [n._replace(pitch=n.pitch - 12) for n in hymn], Hand(t, 14, late=-0.012, loose=0.006), s, bite=0.85), -20.5, cut=90, eq=((2200, 2.5, 0.8),), side=-0.12, hall=0.38)
    d.add("hymn violas", sing("violas", hymn, Hand(t, 15, loose=0.006), s), -23.5, cut=190, side=0.12, hall=0.32)
    d.add("singers", solo(hymn + moved(hymn, 8 * 4), Hand(t, 16, late=0.008, loose=0.012), s, "aah", 53, -2, voices=4), -24, cut=230, hall=0.5)
    birds = phrase("r:1 B5:.25 C6:.25 D6:.5 B5:.5 G5:.5 r:1", bar(26), 0.6) + phrase("r:1 G5:.25 A5:.25 C6:.5 G5:.5 E5:.5 r:1", bar(28), 0.6) + phrase("r:1 A5:.25 B5:.25 D6:.5 B5:.5 G5:.5 A5:.25 B5:.25 D6:.5", bar(32), 0.6)
    d.log("birds", birds)
    d.add("birds", sing("flute", dance(birds), Hand(t, 17, loose=0.004), s), -26, cut=350, side=0.3, hall=0.4, echo=0.14)
    higher = moved(hymn, 8 * 4)
    higher = [n for n in higher if n.beat < bar(40)] + phrase("D5:3", bar(40), 0.8)
    d.log("trumpet", higher)
    d.add("trumpet", sing("trumpet", higher, Hand(t, 18, late=-0.02, loose=0.005), s, bite=0.8), -20.5, cut=200, top=7500, eq=((3000, -1.5, 0.8),), side=0.1, hall=0.4)
    d.add("hymn violins", sing("violins", higher + [n._replace(pitch=n.pitch + 12, force=n.force * 0.85) for n in higher if n.pitch + 12 <= 89], Hand(t, 19, late=-0.045, loose=0.005), s), -19, cut=220, eq=((900, 2.5, 0.6), (3400, -3.5, 0.6)), side=-0.12, hall=0.34)
    alto = phrase(ALTO, bar(33), 0.72, bar=4)
    d.log("alto", alto)
    d.add("alto horns", sing("horns", alto, Hand(t, 20, loose=0.006), s, bite=0.8), -26.5, cut=90, side=-0.25, hall=0.4)

    # ---- noon ----
    noon = phrase(NOON, bar(41), 0.7, bar=4)
    d.log("voice", noon)
    d.add("voice", solo(swell(noon, 0.6, 0.2), Hand(t, 21, late=0.012, loose=0.008), s, "aah", 53, -5, cents=0, trem=(5.2, 0.22), scoop=0.6), -20.5, cut=180, eq=((2800, 2, 0.8),), side=-0.04, hall=0.42, wood=0.05, echo=0.14)
    columns = {"Am": "A2 E3 A3 C4 E4 C4 A3 E3", "G": "G2 D3 G3 B3 D4 B3 G3 D3", "F": "F2 C3 F3 A3 C4 A3 F3 C3", "C": "C3 G3 C4 E4 G4 E4 C4 G3", "Dm": "D3 A3 D4 F4 A4 F4 D4 A3", "D": "D3 A3 D4 E4 A4 E4 D4 A3"}
    alone = []
    for b, beat, n, c in halves(41, 48):
        tones = columns[c].split()
        # wide waves at first, then smaller and quicker turns
        tones = tones if b < 45 else [tones[i] for i in (0, 2, 3, 4, 1, 4, 3, 2)]
        alone += steps(" ".join(tones[:n * 2]), bar(b) + beat, 0.5, 1.2, 0.55)
    echoes = phrase("r:2.5 G4:.375 B4:.125 D5:1", bar(42), 0.8) + phrase("r:2.5 A4:.375 C5:.125 E5:1", bar(48), 0.75)
    d.log("lyre", alone + echoes)
    d.add("lyre", lyre(alone + echoes, Hand(t, 22, loose=0.006), s), -21.5, cut=80, eq=((2800, 2, 0.8),), side=0.2, hall=0.28, wood=0.12, echo=0.1)

    under = phrase("r:1 A3:1 D4:1 F4:1 | E4:2 C4:1 E4:1 | F4:1 C4:1 D4:1 B3:1 | A3:3 r:1", bar(45), 0.6, bar=4)
    d.log("under", under)
    d.add("noon clarinet", sing("clarinet", under, Hand(t, 72, late=-0.01), s, bite=0.7), -26, cut=130, side=-0.25, hall=0.36)
    # the hymn, far away
    d.add("far horn", sing("horns", phrase("r:1.75 G3:.5 G3:.25 E4:1.5", bar(44), 0.55), Hand(t, 73), s, bite=0.6), -30, cut=90, side=0.35, hall=0.8)

    # ---- the gathering: the jump goes from the celli up to the violins ----
    low_jump = phrase("D3:.75 E3:.25 A3:1! A3:.75 B3:.25 D4:1 | E3:.75 G3:.25 C4:1! C4:.75 D4:.25 E4:1 | A3:.75 C4:.25 F4:1! F4:.75 E4:.25 D4:.5 C4:.5 | B3:.75 D4:.25 G4:.9!", bar(49), 0.75, bar=4)
    mid_jump = phrase("r:2 D4:.75 E4:.25 A4:1! | r:2 E4:.75 G4:.25 C5:1! | F4:.75 A4:.25 C5:1! C5:.75 D5:.25 C5:.5 A4:.5 | D4:.75 G4:.25 B4:.9!", bar(49), 0.75, bar=4)
    top_jump = phrase("r:4 | r:3 G4:.75 C5:.25 | F5:1! F5:.75 G5:.25 F5:.5 E5:.5 D5:.5 C5:.5 | D5:.75 E5:.25 G5:.9!", bar(49), 0.8, bar=4)
    d.log("celli", low_jump)
    d.log("answer", mid_jump)
    d.log("violins", top_jump)
    d.add("jump celli", sing("celli", dance(low_jump), Hand(t, 23, late=-0.02), s), -21.5, cut=60, side=0.2, hall=0.28)
    d.add("jump horns", sing("horns", dance(mid_jump), Hand(t, 24), s), -26, cut=90, side=-0.2, hall=0.36)
    d.add("jump clarinet", sing("clarinet", dance(mid_jump), Hand(t, 25, late=-0.03), s), -30, cut=140, side=-0.1, hall=0.3)
    d.add("jump violins", bowed(dance(top_jump), Hand(t, 26, late=-0.012), s, 4), -18, cut=220, eq=((900, 3, 0.6), (3400, -3, 0.6)), side=0.1, hall=0.32)
    d.add("jump flute", sing("flute", dance(top_jump), Hand(t, 57, late=-0.01), s) + sing("oboe", dance(top_jump), Hand(t, 45), s) * 0.7, -22, cut=250, eq=((1320, -2, 0.9),), side=-0.05, hall=0.3)

    # ---- everybody ----
    big = moved(one, 48 * 4)
    big = [n for n in big if n.beat < bar(60)] + phrase("D4:1.5! D4:.5 A4:.5 D5:.4", bar(60), 0.8)
    high_big = [n._replace(pitch=n.pitch + 12) for n in big]
    d.log("violins", high_big)
    d.add("tutti violins", bowed(dance(high_big), Hand(t, 27, late=-0.012, loose=0.004), s, 4), -17.5, cut=230, eq=((900, 3.5, 0.6), (3400, -4, 0.6)), side=-0.15, hall=0.3)
    d.add("tutti low violins", bowed(dance(big), Hand(t, 28, late=-0.006, loose=0.005), s) + sing("violas", dance(big), Hand(t, 52, late=-0.015, loose=0.005), s) * 0.6, -19.5, cut=190, eq=((3400, -4, 0.6),), side=0.12, hall=0.28)
    d.add("tutti bows", strokes("spiccato", dance(big), Hand(t, 29, loose=0.003), s, ring=0.1, spread=0.2), -25, cut=200, hall=0.2)
    d.add("tutti reeds", sing("oboe", dance(big), Hand(t, 30, loose=0.005), s) + sing("clarinet", dance(big), Hand(t, 31, late=-0.04, loose=0.005), s) * 1.2, -22.5, cut=200, eq=((1320, -4.5, 0.9), (3000, -2, 0.8)), side=0.2, hall=0.28)
    d.add("tutti flute", sing("flute", dance(high_big), Hand(t, 55, late=-0.01, loose=0.004), s), -21.5, cut=400, side=-0.05, hall=0.3)
    leaps = [n for n in big if n.length == 1 and n.pitch < 77]
    d.add("tutti trumpet", sing("trumpet", dance(leaps), Hand(t, 32), s), -24, cut=200, top=7500, side=-0.05, hall=0.4)
    d.add("tutti horns", sing("horns", [n for n in against if n.beat >= bar(53)], Hand(t, 33, loose=0.006), s), -30, cut=90, side=-0.22, hall=0.4)

    # ---- the theme ----
    crown = phrase(THEME.split("|", 1)[0], bar(61) - 1, 0.85) + swell(phrase(THEME.split("|", 1)[1], bar(61), 0.92, bar=4), 0.55, 0.12)
    up = [n._replace(pitch=n.pitch + 12) for n in crown]
    d.log("violins", up)
    d.add("crown violins", sing("violins", up, Hand(t, 34, late=-0.045, loose=0.005), s, players=4), -17, cut=220, eq=((900, 3, 0.6), (3400, -3.5, 0.6)), side=-0.12, hall=0.34)
    d.add("crown flute", sing("flute", up, Hand(t, 56, late=-0.01, loose=0.005), s, shake=(5.2, 0.12)), -22, cut=400, side=-0.05, hall=0.34)
    d.add("crown trumpet", sing("trumpet", crown, Hand(t, 35, late=-0.02, loose=0.005), s, bite=0.85), -20.5, cut=180, top=7500, eq=((3000, -1.5, 0.8),), side=0.12, hall=0.42)
    d.add("crown horns", sing("horns", [n._replace(pitch=n.pitch - 12) for n in crown] + [n for n in crown if n.length >= 1], Hand(t, 36, loose=0.006), s), -24.5, cut=90, side=-0.15, hall=0.4)
    d.add("crown singers", solo(crown, Hand(t, 37, late=0.008, loose=0.012), s, "aah", 53, -2, voices=4), -24, cut=230, hall=0.5)
    # over its long tones the dance goes on
    garland = phrase("r:1.5 E5:.25 G5:.25 A5:.5 G5:.5 E5:.5 G5:.5", bar(62), 0.7) + phrase("r:1 D5:.75 E5:.25 A5:1! A5:.75 B5:.25", bar(64), 0.75) + phrase("A5:.5 r:3.5", bar(65), 0.6) + phrase("r:1 D5:.75 E5:.25 A5:1! D6:1!", bar(68), 0.75)
    d.log("garland", garland)
    d.add("garland", sing("flute", dance(garland), Hand(t, 38, loose=0.004), s) + sing("oboe", dance(garland), Hand(t, 39, loose=0.004), s) * 0.7, -27, cut=300, eq=((1320, -3, 0.9),), side=0.3, hall=0.36, echo=0.08)
    root_line = phrase("F3:2 A3:1 C4:1 | G3:2 E3:1 C3:1 | B2:2 D3:1 G3:1 | A3:2 D3:1 E3:1 | F3:2 A3:1 F3:1 | E3:2 A3:1 C4:1 | A3:2 G3:1 C3:1 | D3:3 r:1", bar(61), 0.78, bar=4)
    d.log("celli", root_line)
    d.add("crown celli", sing("celli", root_line, Hand(t, 40, late=-0.02, loose=0.006), s) + sing("trombones", root_line, Hand(t, 41, loose=0.006), s, bite=0.8) * 0.8, -26, cut=60, eq=((420, -3, 0.7),), side=0.2, hall=0.3)

    # ---- home ----
    home = phrase("F5:1! E5:.5 C5:.5 D5:.75 B4:.25 G4:.5 E4:.5 | D4:.75 E4:.25 A4:1! A4:.75 C5:.25 D5:.5 E5:.5 | F5:1! E5:.5 C5:.5 D5:1 B4:.5 C5:.5 | D5:3.4! r:.6 | D5:1.6!", bar(69), 0.86, bar=4)
    d.log("violins", home)
    d.add("home violins", bowed(dance(home) + [n._replace(pitch=n.pitch + 12) for n in dance(home)], Hand(t, 42, late=-0.012, loose=0.004), s, 4), -19, cut=220, eq=((900, 3, 0.6), (3400, -3.5, 0.6)), side=-0.12, hall=0.34)
    d.add("home bows", strokes("spiccato", dance(home), Hand(t, 43, loose=0.003), s, ring=0.12), -26, cut=180, hall=0.22)
    d.add("home winds", sing("trumpet", dance(home), Hand(t, 44), s) + sing("horns", [n._replace(pitch=n.pitch - 12) for n in dance(home)], Hand(t, 71), s) + sing("oboe", dance(home), Hand(t, 46), s) * 0.6, -21.5, cut=100, top=8000, side=0.1, hall=0.42)
    last = phrase("D3+A3+D4+A4:3.4 r:.6 | D3+A3+D4+A4:1.6", bar(72), 0.85, bar=4)
    d.add("last chord", sing("trombones", last[:2] + last[4:6], Hand(t, 47), s) + sing("horns", last, Hand(t, 48), s) + sing("celli", last, Hand(t, 49), s), -23, cut=60, side=-0.05, hall=0.42)

    # ---- choir ----
    for a, b, level, force in ((25, 32, -25.5, 0.7), (33, 40, -24.5, 0.8), (53, 60, -29.5, 0.6), (61, 68, -28, 0.85), (69, 73, -27, 0.75)):
        parts = [(bk + beat / 4, n / 4, " ".join(PAD[c].split()[1:]), force) for bk, beat, n, c in halves(a, b)]
        d.add(f"choir {a}", section(held(parts, t), s, 52, late=0.03), level, cut=180, top=7000, width=1.4, hall=0.5)

    ground(d, t, s)
    percussion(d, t, s, dice(112))
    return d


def ground(d, t, s):
    """Riff, bass, celli, sunlight and pads."""
    bar = t.bar
    # ---- lute and lyre ----
    riff, gaps = [], []
    for b in [*range(1, 41), *range(49, 72)]:
        c = CHORDS[b - 1]
        if b in STOPS:
            riff += steps("G2! . . D3 G3 . B3 . G3+B3+D4! . . . . . . .", bar(b), 0.25, 0.45, 0.66)
            gaps += steps(". . G3+B3 . . . D4! B3", bar(b), 0.25, 0.4, 0.52)
            continue
        line = steps(RIFF[c], bar(b), 0.25, 0.45, 0.64)
        if b % 4 == 0:
            # at the end of a line the lute climbs into the next one
            climb = [midi(RIFF[CHORDS[b]].split()[0][:2])]
            for _ in range(4):
                climb.append(neighbour(climb[-1], -1))
            line = [n for n in line if n.beat < bar(b) + 3] + [Note(bar(b) + 3 + i / 4, p, 0.3, 0.5 + 0.06 * i) for i, p in enumerate(climb[:0:-1])]
        riff += line
        gaps += [n._replace(pitch=n.pitch - (0 if b < 5 else 12)) for n in steps(GAPS[c], bar(b), 0.25, 0.4, 0.52)]
    riff += steps("D3! . . D3 D4 . E4 . D4! . . A3 D4 . C4 . | D3+A3+D4! . . . . . . . . . . . . . . .", bar(72), 0.25, 0.5, 0.72)
    d.log("lute", riff)
    d.log("lyre", gaps)
    ahead = lambda n: n.beat < bar(5) or bar(21) <= n.beat < bar(25) or bar(49) <= n.beat < bar(53) or n.beat >= bar(72)
    d.add("lute", oud([n for n in riff if ahead(n)], Hand(t, 60, late=0.001, loose=0.004), s), -20.5, cut=85, eq=((250, -2, 0.9), (2800, 2.5, 0.9)), side=-0.3, width=0.8, hall=0.08, wood=0.18,
          ride=((20, 0), (21, -3.5), (25, -3.5), (49, -5.5), (53, -5.5), (72, -1)))
    d.add("lute below", oud([n for n in riff if not ahead(n)], Hand(t, 58, late=0.001, loose=0.004), s), -25, cut=85, eq=((250, -1.5, 0.9), (850, -5, 0.6), (2800, 3, 0.9)), side=-0.32, width=0.8, hall=0.08, wood=0.14,
          ride=((5, 1), (12.9, 1), (13, -0.5), (24, -0.5), (25, -1), (40, -1.5), (52, -1.5), (53, -3), (73, -3)))
    d.add("lyre gaps", lyre([n for n in gaps if ahead(n)], Hand(t, 61, late=0.002, loose=0.005), s), -23, cut=150, eq=((3000, 2, 0.9),), side=0.35, hall=0.14, wood=0.16, ride=((20, 0), (21, -4), (25, -4), (49, -4), (53, -4)))
    d.add("lyre below", lyre([n for n in gaps if not ahead(n)], Hand(t, 59, late=0.002, loose=0.005), s), -27.5, cut=150, eq=((800, -4, 0.6), (3000, 3, 0.9)), side=0.38, hall=0.14, wood=0.12, ride=((5, 1.5), (12.9, 1.5), (13, -1.5), (24, -1.5), (25, 0), (52, 0), (53, -1.5), (73, -1.5)))

    # ---- the bass ----
    line = walk(halves(3, 12), bar, "skip") + walk(halves(13, 23), bar, "walk") + walk(halves(25, 32), bar, "stride")
    # under the higher hymn it goes down a whole octave, step by step, in bouncing octaves
    for b, roots in zip(range(33, 41), ("C2", "B1", "A1", "G1", "F1", "E1", "F1 G1", "D2")):
        some = [midi(r) for r in roots.split()]
        for i in range(8 if b < 40 else 6):
            r = some[i * len(some) // 8]
            line.append(Note(bar(b) + i / 2, r + 12 * (i % 2), 0.42 if i % 2 == 0 else 0.3, 0.82 if i % 4 == 0 else 0.66 if i % 2 == 0 else 0.6))
    line += walk(halves(41, 48), bar, "rest") + walk(halves(49, 51), bar, "skip") + [n for b in STOPS for n in phrase("G1:.65 r:.1 G1:.2 r:.05 G2:.9", bar(b), 0.8)] + walk(halves(53, 60), bar, "skip") + walk(halves(61, 71), bar, "walk")
    line += phrase("D2:.65 r:.1 D2:.2 r:.05 D3:.4 r:.1 A2:.4 r:.1 D2:1.4 r:.6 | D2:2.5", bar(72), 0.85)
    d.log("bass", line)
    d.add("bass", bass(line, Hand(t, 62, late=0.003, loose=0.003), s), -22, cut=36, top=1000, eq=((75, 1, 0.8), (260, -2, 0.8), (700, 3.5, 0.8)), width=0.2, ride=((3, 0), (40.9, 0), (41, -3), (48.9, -3), (49, 0), (73, 0)))
    bounce = [n._replace(pitch=n.pitch + 12 if n.pitch < 41 else n.pitch) for n in line if n.beat < bar(25) or bar(33) <= n.beat < bar(41) or bar(53) <= n.beat < bar(72)]
    d.add("bass pizz", strokes("celliPizz", bounce, Hand(t, 63, loose=0.004), s, ring=0.2, spread=0.1), -25.5, cut=70, eq=((900, 2, 0.8),), side=0.12, hall=0.15, wood=0.1)

    # ---- digging bows ----
    dig = []
    for b, beat, n, c in [*halves(25, 39), *halves(53, 59), *halves(61, 71)]:
        r = midi(PAD[c].split()[0])
        tones = {"R": r, "5": r + 7 if r < 45 else r - 5, "3": r + (0 if c == "D" else 4 if c in "CFG" else 3)}
        dig += [Note(bar(b) + beat + i / 4, tones[w], 0.22, 0.74 if i % 8 == 0 else 0.6 if i % 4 in (0, 3) else 0.5) for i, w in enumerate(DIG.split()[:n * 4]) if w != "."]
    d.log("bows", dig)
    d.add("digging bows", strokes("spiccato", dig, Hand(t, 64, loose=0.003), s, ring=0.1, spread=0.3), -25, cut=80, eq=((2400, 2, 0.8),), side=0.25, hall=0.2, ride=((25, -3), (32.9, -2), (33, 0), (72, 0)))

    # ---- sunlight ----
    sun = []
    for b, beat, n, c in [*halves(25, 39), *halves(53, 59), *halves(61, 70)]:
        tones = [midi(p) for p in SUN[c].split()]
        sun += [Note(bar(b) + beat + i / 4, tones[LIGHT[i]], 0.5, 0.6 if i % 8 in (0, 3, 4, 6) else 0.4) for i in range(n * 4)]
    d.log("sun", sun)
    d.add("sunlight", santur(sun, Hand(t, 65, loose=0.004), s), -29, cut=350, side=0.4, hall=0.25, wood=0.06, ride=((25, 1.5), (32.9, 1.5), (33, 0), (53, -1), (71, 0)))
    sweeps = []
    for at, tones in ((bar(13) - 2, "D4 E4 G4 A4 C5 D5 E5 G5"), (bar(25) - 2, "G3 B3 D4 G4 A4 B4 D5 G5"), (bar(33) - 2, "D4 E4 G4 A4 C5 D5 E5 G5"), (bar(53) - 2, "G3 A3 B3 D4 E4 G4 B4 D5"), (bar(61) - 3, "D4 E4 G4 A4 C5 D5 E5 G5")):
        sweeps += [Note(at + i / 4, midi(p), 0.8, 0.45 + 0.05 * i) for i, p in enumerate(tones.split())]
    sweeps += [n for b, beat, k, c in halves(41, 48) for n in phrase("+".join(PAD[c].split()) + f":{k}", bar(b) + beat, 0.42)] + phrase("D3+A3+D4+A4+D5:4 | D2+D3+A3+D4+A4+D5:4", bar(72), 0.7)
    d.log("harp", sweeps)
    d.add("harp", harp(sweeps, Hand(t, 66, loose=0.004), s, roll=0.035), -25.5, cut=80, side=-0.3, width=1.2, hall=0.3)

    # ---- pads ----
    pads = [(b + beat / 4, n / 4, " ".join(PAD[c].split()[:4]), 0.55) for b, beat, n, c in halves(5, 73)]
    d.add("pad", cloud(held(pads, t), s, 3, open_to=1700, closed=400, rise=0.4, fall=1.0), -31, cut=120, eq=((300, -2, 0.8),), hall=0.2, ride=((5, 0), (41, 3), (48, 3), (49, 0)))
    warm = [n for b, beat, k, c in [*halves(5, 20), *halves(25, 51), *halves(53, 71)] for n in phrase("+".join(PAD[c].split()[1:4]) + f":{k}", bar(b) + beat, 0.5)]
    d.add("strings", sing("violas", warm, Hand(t, 67, loose=0.008), s, bite=0.4), -28, cut=150, width=1.3, hall=0.34, ride=((5, -2), (24, -2), (25, -1), (40, -1), (41, 0), (48, 0), (49, -2), (53, -4), (72, -4)))


def percussion(d, t, s, rng):
    """Clapping hands and a frame drum start the dance, tabla fills it, kettledrums and great drums bring the festival."""
    bar = t.bar
    ring = ["G'.kGN.tk .kGkN.t.", "G'.kGN.tk G.tkN.kk"]
    full = ["G'.tGN.tk GkGkN.tk", "G'.tGN.NN tkG.NkNt"]
    turn = ["G'.kGN.tk NkNkN.NN", "G..GG.t. UkkUkkUk"]
    tabla = groove(ring, 3, 20, t, rng, turn) + groove(full, 21, 40, t, rng, turn) + groove(["g'..kt.k. ..U.t.k.", "g'..kt.k. U..kt..."], 41, 48, t, rng, level=0.85)
    tabla += groove(ring, 49, 51, t, rng, build=0.2) + groove(["G'.kGN... NkNNtkNN"], 52, 52, t, rng) + groove(full, 53, 71, t, rng, turn, build=0.08) + groove(["G'..GN.N. G.kkNkNN", "G'..............."], 72, 73, t, rng)
    d.add("tabla", beaten(tuned(tabla), Hand(t, 80, loose=0.004), s, {f"{file} on D": side for k, side in (("N", 0.16), ("t", 0.22), ("U", 0.12)) for file, _ in TABLA[k]} | {"k": 0.08}), -22, "beat", cut=60, eq=((3500, 1.5, 0.8),), wood=0.12, hall=0.05)

    frame = groove(["D'..DT.k. ..D.T.kk", "D'..DT.k. D.kkT.k."], 1, 20, t, rng, ["D'..DT.kk DkkTTkTT"]) + groove(["D'.kDT.kk D..kT.kk", "D'.kDT.kD .kD.T.kk"], 21, 40, t, rng, ["D'.kDT.kk TkTkTTTT"])
    frame += groove(["D'..k..k. ..k.....", "D'..k..k. D.....k."], 41, 48, t, rng, level=0.75) + groove(["D'..DT.k. D.DDT.kk"], 49, 52, t, rng, build=0.25) + groove(["D'.kDT.kk D..kT.kk", "D'.kDT.kD .kD.T.kk"], 53, 71, t, rng, ["D'.kDT.kk TkTkTTTT"])
    frame += groove(["D'..DT.T. D.kkTkTT", "D'..............."], 72, 73, t, rng)
    d.add("frame drum", drum([(b, c.upper(), f) for b, c, f in frame], Hand(t, 81, loose=0.004), s, {"D": -0.06, "T": 0.12, "K": -0.22}), -23, "beat", cut=50, wood=0.2, hall=0.05)

    hands = [(bar(b) + x, "C", f) for b in [*range(1, 25), *range(33, 41), *range(49, 72)] for x, f in ((1, 0.72), (3, 0.82))]
    hands += [(bar(b) + x, "C", f) for b in (4, 12, 20, 22, 24, 32, 40, 56, 60, 68) for x, f in ((2.5, 0.6), (3.5, 0.78))] + [(bar(72) + x, "C", 0.85) for x in (1, 1.5, 3, 3.5)]
    d.add("claps", drum(hands, Hand(t, 82, late=-0.017, loose=0.005), s), -26.5, "beat", cut=350, top=8500, eq=((3600, -3, 0.8),), wood=0.35, hall=0.14, ride=((1, 0), (5, -1.5), (20.9, -1.5), (21, 0.5), (40, 0), (49, -2), (53, 1), (73, 1)))

    great = [(bar(b), "B", f) for b, f in ((1, 0.85), (5, 0.6), (13, 0.8), (21, 0.8), (25, 0.95), (29, 0.75), (33, 1), (37, 0.85), (41, 0.6), (53, 1), (57, 0.8), (61, 1), (65, 0.9), (69, 0.9), (71, 0.8), (72, 0.95), (73, 1))]
    great += groove([". . . . . . . .  . . . . o.o.", "O'....... O..o..o."], 23, 24, t, rng, ["O'..o..h. o.h.ooOO"], every=2)
    great += groove(["O'....o.. O..o....", "O'....o.. O..o..h."], 25, 32, t, rng, ["O'....o.. o.h.oohh"], level=0.9) + groove(["O'..OO.o. O..oh.o.", "O'..OO.o. ..O.h.oo"], 33, 39, t, rng, ["O'..OO.h. o.h.ooOO"])
    great += groove(["o'....... o.......", "o'..o.... o..o....", "o'..oo.o. o..oo.o.", "O'..OO... oohhooOO"], 49, 52, t, rng, build=0.5)
    great += groove(["O'....o.. O..o..o.", "O'....o.. ..O.h.oo"], 53, 60, t, rng, ["O'....o.. oohhooOO"]) + groove(["O'..OO.o. O..oh.o.", "O'..OO.o. ..O.h.oo"], 61, 71, t, rng, ["O'..OO.h. o.h.ooOO"]) + groove(["O'..OO.O. o.hhooOO", "O'..............."], 72, 73, t, rng)
    d.add("great drums", beaten(great, Hand(t, 83, loose=0.004), s, {"o": -0.25, "h": 0.3, "O": 0.1}), -24, "beat", cut=45, eq=((68, -2.5, 1), (150, 1.5, 0.8)), hall=0.28, wood=0.05)
    tones = {"D": 50, "Dm": 50, "C": 48, "G": 43, "Am": 45, "F": 41, "Em": 52}
    skins = [(bar(b) + beat + x, tones[c], f) for b, beat, n, c in [*halves(33, 40), *halves(53, 71)] for x, f in ((0, 0.8), (0.75, 0.45), (1, 0.6))[:3 if b % 2 else 1]]
    skins += [(bar(52) + x, 43 if i % 2 else 50, 0.4 + 0.07 * i) for i, x in enumerate((2, 2.5, 3, 3.25, 3.5, 3.75))] + [(bar(72) + x, p, f) for x, p, f in ((0, 50, 0.9), (0.75, 45, 0.6), (1, 50, 0.8), (1.5, 45, 0.7), (3, 45, 0.7), (3.5, 45, 0.8), (4, 50, 1))]
    d.add("kettledrums", kettles(skins, Hand(t, 84, loose=0.004), s), -25, "beat", cut=70, top=6000, hall=0.3)
    d.add("boom", boom([(float(t.at(bar(b))), f) for b, f in ((25, 0.8), (33, 0.9), (53, 0.9), (61, 1), (73, 1))], s), -35, "beat", cut=25, top=200)

    metal = [(bar(b), "S", f) for b, f in ((13, 0.4), (25, 0.7), (33, 0.8), (53, 0.8), (61, 0.9), (72, 0.7))] + [(bar(b), "C", f) for b, f in ((25, 0.6), (33, 0.8), (37, 0.5), (53, 0.8), (57, 0.5), (61, 0.9), (65, 0.65), (69, 0.7), (73, 0.9))]
    d.add("cymbals", beaten(metal, Hand(t, 85), s, {"C": 0.25, "S": -0.2}), -31, "beat", cut=250, hall=0.3)
    d.add("riser", riser([(float(t.at(bar(b) - n)), float(t.at(bar(b))), f) for b, n, f in ((25, 4, 0.7), (33, 4, 0.7), (53, 8, 1), (61, 4, 0.8))], s), -36, "beat", hall=0.2)
    # the seeds lean on the short tone of the skip
    seeds = [(bar(b) + i / 4, "H", (0.5, 0.24, 0.36, 0.62)[i % 4]) for b in [*range(5, 41), *range(49, 72)] for i in range(16) if not (b == 52 and i > 8)]
    d.add("gourd", drum(seeds, Hand(t, 86, late=0.002, loose=0.003), s, {"H": 0.5}), -31, "beat", cut=600, top=11000, wood=0.12)
    bronze = [(bar(b) + x, "J", f) for b in [*range(13, 21), *range(25, 41), *range(53, 72)] for x, f in ((0.5, 0.5), (1.5, 0.62), (2.5, 0.5), (3.5, 0.66))]
    d.add("small bronze", drum(bronze, Hand(t, 87, loose=0.004), s, {"J": -0.45}), -32, "beat", cut=900, top=11000, wood=0.15, hall=0.1)
    kick = groove(["K'..K.... K.......", "K'..K.... K..K...."], 5, 40, t, rng) + groove(["K'..K.... K..K....", "K'..K.... K..K..K."], 53, 71, t, rng)
    d.add("kick", beaten(kick, Hand(t, 88, loose=0.002), s), -25.5, "beat", cut=42, top=3500)
