"""Wonders Reborn, the main theme. It is heard at the title and on the map, and its tune comes back in every other piece.
96 beats a minute, 4/4, on D. A lute riff and tabla from the first bar, then the tune on the flute, on the strings, and at last on everything."""
from kit import dice
from music_band import bass, cloud, harp, held, oud, santur, section, solo
from music_desk import Desk, Hand, Time, moved, phrase, steps, swell
from music_drums import drum
from music_hall import beaten, boom, bowed, groove, in_tune, riser, sing, strokes

# The theme of the whole game. Three tones that climb, D E A, and the long way down again.
CALL = "A4:1.5 G4:.5 A4:1 C5:1 | A4:1.5 G4:.5 E4:2 | G4:1.5% E4:.5 G4:1 A4:1 | D4:3"
REPLY = "A4:1.5 G4:.5 A4:1 D5:1 | E5:1.5 D5:.5 C5:1 A4:1 | C5:1 A4:.5 G4:.5 F4:.5 G4:.5 E4:1 | D4:3"
THEME = f"D4:.5 E4:.5 | {CALL} D4:.5 E4:.5 | {REPLY} r:1"
THEME_CHORDS = ["Dm", "Am", "C", "Dm", "Dm", "Am", "F C", "Dm"]
# Its second half opens the sky.
SKY = "F5:2 E5:1 D5:1 | E5:2 C5:1 G4:1 | D5:1.5 E5:.5 F5:1 E5:.5 D5:.5 | C5:1 A4:3 | F5:2 E5:1 D5:1 | G5:2 E5:1 C5:1 | D5:1 A4:1 C5:1 E5:1 | D5:4"
SKY_CHORDS = ["Bb", "C", "Dm", "F", "Bb", "C", "Gm A", "Dm"]

PAD = {"Dm": "D3 A3 D4 F4", "Am": "A2 E3 A3 C4 E4", "C": "C3 G3 C4 E4", "F": "F2 C3 A3 C4 F4", "Bb": "Bb2 F3 Bb3 D4 F4", "Gm": "G2 D3 Bb3 D4", "A": "A2 E3 A3 E4"}
ROOT = {"Dm": "D2", "Am": "A1", "C": "C2", "F": "F1", "Bb": "Bb1", "Gm": "G1", "A": "A1"}
FIFTH = {"Dm": "A2", "Am": "E2", "C": "G2", "F": "C2", "Bb": "F2", "Gm": "D2", "A": "E2"}
EIGHT = {"Dm": "D3", "Am": "A2", "C": "C3", "F": "F2", "Bb": "Bb2", "Gm": "G2", "A": "A2"}
# One bar of the riff over each chord, sixteenths.
RIFF = {
    "Dm": "D3! . . A3 . D4 C4 . A3! . G3 A3 . C4 A3 G3", "Dm2": "D3! . . A3 . D4 E4 . D4! . C4 A3 . G3 F3 E3",
    "Am": "A2! . . E3 . A3 C4 . A3! . G3 E3 . G3 A3 G3", "C": "C3! . . G3 . C4 D4 . C4! . G3 A3 . G3 E3 G3",
    "F": "F3! . . C4 . A3 C4 . D4! . C4 A3 . G3 F3 G3", "Bb": "Bb2! . . F3 . Bb3 D4 . C4! . A3 F3 . A3 C4 A3",
    "F C": "F3! . . C4 . A3 C4 . C3! . . G3 . C4 G3 E3", "Gm A": "G2! . . D3 . G3 A3 . A2! . . E3 . A3 E3 G3",
}
# What the celli hammer under the great parts.
HAMMER = {"Dm": "D3! D3 A2 D3 F3! D3 A2 D3", "Am": "A2! A2 E3 A2 C3! A2 E3 A2", "C": "C3! C3 G2 C3 E3! C3 G2 C3", "F": "F2! F2 C3 F2 A2! F2 C3 F2", "Bb": "Bb2! Bb2 F3 Bb2 D3! Bb2 F3 Bb2",
          "Gm A": "G2! G2 D3 G2 A2! A2 E3 A2", "F C": "F2! F2 C3 F2 C3! C3 G2 C3"}

FORM = [("riff", 1, 4), ("theme on the flute", 5, 12), ("theme on the strings", 13, 20), ("sky", 21, 28), ("riff", 29, 32), ("night", 33, 40), ("gathering", 41, 44), ("theme, everybody", 45, 52), ("sky, everybody", 53, 60), ("last call", 61, 65)]
CHORDS = ["Dm", "Dm2"] * 2 + THEME_CHORDS * 2 + SKY_CHORDS + ["Dm", "Dm2", "C", "Dm2"] + ["Dm", "Bb", "F", "C", "Dm", "Bb", "Gm A", "Dm"] + ["Dm", "C", "Bb", "Gm A"] + THEME_CHORDS + SKY_CHORDS + ["Dm", "Bb", "C", "Dm", "Dm"]


def halves(first, last):
    """(bar, beat, beats, chord) for every chord between two bars."""
    for b in range(first, last + 1):
        some = CHORDS[b - 1].replace("Dm2", "Dm").split()
        for i, c in enumerate(some):
            yield b, i * 4 // len(some), 4 // len(some), c


def make():
    """Puts the whole piece on the desk."""
    t = Time(96, 4, ((1, 1), (32, 1), (33, 0.97), (40, 0.97), (43, 1), (60, 1), (62.5, 0.94), (64, 0.74), (66, 0.7)), (0, 0.004, 0.010, 0.006))
    d = Desk("overture", t, 65, [(n, a) for n, a, _ in FORM], seed=5, hall=2.8, tail=4.5)
    d.arc, d.light, d.sparkle = ((1, -1), (5, -0.5), (13, 0), (21, 0.6), (29, -0.3), (33, -2.2), (41, -1), (45, 0.6), (53, 1.2), (61, 0), (65, -1.5)), 5.0, 1.2
    s, bar, rng = d.seconds, t.bar, dice(96)

    # ---- the tune ----
    pick = bar(5) - 1
    one = swell(phrase(THEME.split("|", 1)[0], pick, 0.62), 0.6, 0.1) + swell(phrase(THEME.split("|", 1)[1], bar(5), 0.72, bar=4), 0.5, 0.2)
    d.tune = one
    d.log("flute", one)
    d.add("ney", solo(one, Hand(t, 1, late=0.006, loose=0.007), s, "ney", 77, -5), -22, cut=200, eq=((2600, -1.5, 0.8),), side=0.05, hall=0.3, wood=0.06, echo=0.12)
    d.add("flute", sing("flute", [n._replace(pitch=n.pitch + 12, force=n.force * 0.8) for n in one], Hand(t, 2, loose=0.005), s, shake=(5.2, 0.18)), -27, cut=350, side=0.12, hall=0.4, echo=0.1)

    two = moved(one, 8 * 4)
    d.log("violins", [n._replace(pitch=n.pitch + 12) for n in two])
    d.add("violins", bowed([n._replace(pitch=n.pitch + 12) for n in two], Hand(t, 3, loose=0.005), s, attack=0.03, bite=0.35), -20, cut=220, eq=((3200, -2, 0.7),), side=-0.15, hall=0.35)
    d.add("low violins", bowed(two, Hand(t, 4, loose=0.006), s, attack=0.03, bite=0.35), -21, cut=190, side=0.1, hall=0.3)
    low_voice = phrase("D3:2 F3:2 | E3:2 C3:2 | G3:2 E3:2 | F3:2 A3:2 | D3:1 F3:1 A3:2 | C4:2 A3:2 | A3:2 G3:2 | F3:1 E3:1 D3:2", bar(13), 0.6, bar=4)

    sky = phrase(SKY, bar(21), 0.78, bar=4)
    d.log("horns", sky)
    d.add("horns", sing("horns", [n._replace(pitch=n.pitch - 12) for n in sky], Hand(t, 5, loose=0.006), s, bite=0.8), -22, cut=90, eq=((2400, 2, 0.8),), side=-0.12, hall=0.4)
    d.add("high violins", sing("violins", sky, Hand(t, 6, loose=0.005), s), -23, cut=220, side=0.1, hall=0.35)

    night = phrase("r:.5 D4:.5 F4:.5 G4:.5 A4:2 | Bb4:1* A4:.5 G4:.5 F4:2 | r:.5 F4:.5 G4:.5 A4:.5 C5:1.5 A4:.5 | G4:1.5% E4:.5 G4:2 | r:.5 D4:.5 F4:.5 A4:.5 D5:2~ | F5:1/ E5:.5 D5:.5 C5:.5 D5:.5 Bb4:1 | A4:1.5* G4:.5 E4:.5 F4:.5 G4:.5 E4:.5 | D4:3.5 r:.5",
                   bar(33), 0.7, bar=4)
    d.log("duduk", night)
    d.add("duduk", solo(swell(night, 0.5, 0.25), Hand(t, 7, late=0.012, loose=0.01), s, "duduk", 69, -4, cents=8, trem=(4.8, 0.2), scoop=0.6), -22.5, cut=130, eq=((2800, -2, 0.8),), side=-0.06, hall=0.42, wood=0.06, echo=0.14)

    # everybody
    big = moved(one, 40 * 4)
    d.log("violins", [n._replace(pitch=n.pitch + 12) for n in big])
    d.add("tutti violins", bowed([n._replace(pitch=n.pitch + 12, force=min(n.force * 1.2, 1)) for n in big], Hand(t, 8, loose=0.005), s, players=4, attack=0.02), -17, cut=220, eq=((3200, -2, 0.7),), side=-0.12, hall=0.32)
    d.add("tutti ney", solo(big, Hand(t, 9, late=0.004, loose=0.006), s, "ney", 77, -5), -21.5, cut=250, side=0.15, hall=0.3, echo=0.08)
    d.add("tutti horns", sing("horns", [n._replace(pitch=n.pitch - 12, force=0.9) for n in big], Hand(t, 10, loose=0.006), s), -23, cut=90, side=0.12, hall=0.4)
    last = moved(sky, 32 * 4)
    d.log("violins", last)
    d.add("last violins", sing("violins", [n._replace(force=0.95) for n in last] + [n._replace(pitch=n.pitch + 12, force=0.75) for n in last if n.pitch + 12 <= 88], Hand(t, 11, loose=0.005), s, players=4), -20.5, cut=220, side=-0.1, hall=0.35)
    d.add("last horns", sing("horns", [n._replace(pitch=n.pitch - 12, force=0.95) for n in last], Hand(t, 12, loose=0.006), s), -21.5, cut=90, side=0.1, hall=0.4)
    d.add("trumpet", sing("trumpet", [n._replace(force=0.8) for n in last if n.beat >= bar(57)], Hand(t, 13, loose=0.006), s, bite=0.7), -27, cut=300, top=6500, side=0.22, hall=0.5)
    end = phrase("A4:1.5 G4:.5 A4:1 C5:1 | D5:2 A4:2 | G4:1 A4:.5 G4:.5 E4:2 | D4:4 | D4:4", bar(61), 0.6, bar=4)
    d.log("end", end)
    d.add("end horns", sing("horns", [n._replace(pitch=n.pitch - 12) for n in end], Hand(t, 14), s, bite=0.7), -24.5, cut=90, side=-0.1, hall=0.45, ride=((61, 0), (65, -5)))
    d.add("end ney", solo(end, Hand(t, 15, late=0.01), s, "ney", 77, -5), -24.5, cut=200, hall=0.4, echo=0.14, ride=((61, 0), (65, -5)))

    # ---- voices ----
    for (a, b, level, force) in ((21, 28, -25, 0.7), (45, 52, -30, 0.6), (53, 60, -23, 0.85)):
        parts = [(bk + beat / 4, n / 4, " ".join(PAD[c].split()[1:]), force) for bk, beat, n, c in halves(a, b)]
        d.add(f"choir {a}", section(held(parts, t), s, 52, late=0.03), level, cut=180, top=7000, width=1.4, hall=0.5)
    d.add("voice", solo([n._replace(force=0.7) for n in last], Hand(t, 16, late=0.01, loose=0.012), s, "aah", 53, -2, voices=4), -26, cut=250, hall=0.6)

    # ---- the riff, the bass, the hammer ----
    riff = []
    for b in list(range(1, 33)) + list(range(41, 61)):
        c = CHORDS[b - 1]
        c = "Dm2" if c == "Dm" and b % 2 == 0 else c
        riff += steps(RIFF[c], bar(b), 0.25, 0.42, 0.62)
    d.log("oud", riff)
    d.add("oud", oud(riff, Hand(t, 20, late=0.002, loose=0.005), s), -22, cut=85, eq=((250, -2, 0.9), (2800, 2, 0.9)), side=-0.28, width=0.8, hall=0.08, wood=0.18,
          ride=((1, 1.5), (4.9, 1.5), (5, -1.5), (12.9, -1.5), (13, -5), (28.9, -4.5), (29, -2.5), (32.9, -2.5), (33, -3), (41, -3), (44.9, -3), (45, -9), (52.9, -9), (53, -5), (60, -5)))
    answer = phrase("r:2 A4:.25 C5:.25 D5:.5 C5:.5 A4:.5 | r:2 E5:.25 D5:.25 C5:.5 A4:1* | r:1.5 G4:.5 A4:.25 C5:.25 D5:.5 E5:.5 G5:.5 | D5:1.5~ C5:.25 A4:.25 G4:.5 A4:.5 r:1", bar(29), 0.8, bar=4)
    d.log("santur", answer)
    d.add("santur", santur(answer, Hand(t, 21, loose=0.005), s), -18, cut=200, side=0.3, hall=0.25, wood=0.1, echo=0.2)

    low = []
    for b, beat, n, c in halves(3, 60):
        if 33 <= b <= 40:
            low += phrase(f"{ROOT[c]}:{n}", bar(b) + beat, 0.6)
            continue
        r, f, e = ROOT[c], FIFTH[c], EIGHT[c]
        line = f"{r}:.7! r:.05 {r}:.25 r:.25 {f}:.25 r:.5" if n == 2 else f"{r}:.7! r:.05 {r}:.25 r:.25 {f}:.25 r:.5 {r}:.5 {e}:.4 r:.1 {f}:.25 {r}:.25 r:.5" if b % 2 else f"{r}:.7! r:.05 {r}:.25 r:.25 {f}:.25 r:.5 {r}:.5 r:.25 {r}:.25 {f}:.5 {e}:.5"
        low += phrase(line, bar(b) + beat, 0.75)
    low += phrase("D2:4 | Bb1:4 | C2:4 | D2:8", bar(61), 0.6)
    d.log("bass", low)
    d.add("bass", bass(low, Hand(t, 22, late=0.004, loose=0.003), s), -22, cut=38, top=900, eq=((75, 1.5, 0.8), (260, -2, 0.8)), width=0.2, ride=((3, 0), (33, -3), (40.9, -3), (41, 0), (65, -2)))

    hammer = [n for a, b in ((21, 28), (41, 60)) for k in range(a, b + 1) for n in steps(HAMMER[CHORDS[k - 1].replace("Dm2", "Dm")], bar(k), 0.5, 0.4, 0.72)]
    hammer += [n._replace(beat=n.beat + 0.25, force=n.force * 0.62) for n in hammer if n.beat >= bar(41)]
    d.log("celli", hammer)
    d.add("spiccato", strokes("spiccato", hammer, Hand(t, 23, loose=0.004), s, ring=0.12, spread=0.3), -24.5, cut=70, eq=((2200, 2, 0.8),), side=0.2, hall=0.22, ride=((21, 0), (28, 0), (41, -6), (44.9, -1), (45, -6), (52.9, -6), (53, 0), (60, 0)))

    counter = low_voice + moved(low_voice, 32 * 4) + phrase("Bb2:2 D3:2 | E3:2 G3:2 | F3:2 A3:2 | C4:3 A3:1 | Bb3:2 F3:2 | G3:2 E3:2 | Bb2:2 A2:1 C#3:1 | D3:4", bar(53), 0.7, bar=4)
    d.log("celli", counter)
    d.add("celli", sing("celli", counter, Hand(t, 24, loose=0.006), s), -24.5, cut=60, side=0.18, hall=0.3)
    d.add("tuba", sing("tubas", [n for b, beat, n_, c in halves(53, 60) for n in phrase(f"{ROOT[c]}:{n_}", bar(b) + beat, 0.7)], Hand(t, 25), s), -28, cut=35, top=1500, hall=0.2)

    # ---- the ground under it ----
    pads = [(b + beat / 4, n / 4, PAD[c], 0.55) for b, beat, n, c in halves(5, 64)]
    d.add("pad", cloud(held(pads, t), s, 2, open_to=1700, closed=400, rise=0.5, fall=1.2), -31, cut=120, eq=((300, -2, 0.8),), hall=0.2, ride=((5, 0), (33, 3), (40, 3), (41, 0)))
    warm = [n for b, beat, k, c in list(halves(5, 12)) + list(halves(21, 28)) + list(halves(33, 40)) + list(halves(45, 64)) for n in phrase("+".join(PAD[c].split()[1:4]) + f":{k}", bar(b) + beat, 0.5)]
    d.add("strings", sing("violas", warm, Hand(t, 26, loose=0.008), s, bite=0.3), -27.5, cut=150, width=1.3, hall=0.35, ride=((5, -2), (21, 0), (33, 1), (45, 0), (64, -3)))
    rolls = []
    for b, beat, k, c in list(halves(33, 40)) + list(halves(61, 65)):
        a = PAD[c].split()
        line = [a[0], a[1], a[2], a[3], a[-1], a[2], a[3], a[1]][:k * 2]
        rolls += [n for i, p in enumerate(line) for n in phrase(f"{p}:1.5", bar(b) + beat + i / 2, 0.55 if i % 4 == 0 else 0.42)]
    d.log("harp", rolls)
    d.add("harp", harp(rolls, Hand(t, 27, loose=0.007), s), -25, cut=80, side=0.25, width=1.2, hall=0.3, echo=0.15)
    d.add("glockenspiel", strokes("glockenspiel", [n._replace(pitch=n.pitch + 12, force=0.45) for n in last if n.length >= 1], Hand(t, 28), s, ring=1.2), -33, cut=700, side=-0.3, hall=0.4)

    percussion(d, t, s, rng)
    return d


def percussion(d, t, s, rng):
    """Tabla and frame drum carry it, great drums mark the way, seeds and small bronze keep it moving."""
    bar = t.bar
    walk = ["G'.tkN.tk G.GkN.tk", "G'.tkN.kG .kG.N.tk"]
    full = ["G'.tkN.tk GtGkN.tk", "G'.tkN.kG tkG.NtkN"]
    turn = ["G'.tkN.kG N.NkNkNk", "G.G.N.tk UtkUtkUk"]
    light = ["g'...t.k. ..U...t.", "g'...t.k. U...t.k."]
    tabla = groove(walk, 2, 20, t, rng, turn) + groove(full, 21, 32, t, rng, turn) + groove(light, 33, 40, t, rng) + groove(full, 41, 60, t, rng, turn, build=0.1) + groove(light, 61, 63, t, rng, level=0.8)
    tabla = [x for x in tabla if x[0] >= bar(2) - 0.01] + [(bar(1) + b, c, f) for b, c, f in ((3, "N", 0.5), (3.25, "k", 0.4), (3.5, "N", 0.6), (3.75, "N", 0.7))]
    d.add("tabla", in_tune(tabla, Hand(t, 40, loose=0.004), s, {"N": -1.2, "U": -1.2, "t": -1.2}, sides={"N": 0.16, "t": 0.2, "k": 0.1, "U": 0.12}), -21.5, "beat", cut=55, eq=((3500, 1.5, 0.8),), wood=0.12, hall=0.05)

    frame = groove(["D'..kT..k D.D.T.k.", "D'..kT.k. .kD.T.kk"], 3, 20, t, rng, ["D'..kT..k D.T.TTTT"]) + groove(["D'.kkT.kk D.D.T.kk", "D'.kkT.kD .kD.T.kk"], 21, 32, t, rng, ["D'.kkT.kk DkTkTTTT"])
    frame += groove(["D'....... ..D....."], 33, 40, t, rng, level=0.8) + groove(["D'.kkT.kk D.D.T.kk", "D'.kkT.kD .kD.T.kk"], 41, 60, t, rng, ["D'.kkT.kk DkTkTTTT"])
    frame = [(b, c.upper(), f) for b, c, f in frame]
    d.add("frame drum", drum(frame, Hand(t, 41, loose=0.005), s, {"D": -0.05, "T": 0.1, "K": -0.2}), -23, "beat", cut=45, wood=0.2, hall=0.05)

    great = [(bar(b) + x, "B", f) for b, x, f in ((1, 0, 0.8), (5, 0, 0.7), (13, 0, 0.8), (17, 0, 0.6), (21, 0, 0.95), (25, 0, 0.8), (29, 0, 0.8), (33, 0, 0.7), (37, 0, 0.5), (45, 0, 1), (49, 0, 0.8), (53, 0, 1), (57, 0, 0.95), (61, 0, 0.8), (64, 0, 0.7))]
    great += groove(["O'..O..O. O...o.o.", "O'..O..O. o.h.o.O."], 21, 27, t, rng, level=0.85) + groove(["O'..O..O. O...o.o.", "O'..O..O. o.h.o.O."], 45, 59, t, rng, ["O'.o.O.o. hhooOOOO"])
    great += groove(["O'....... ........", "O'.....O. O......."], 41, 42, t, rng) + groove(["O'..o..o. o.o.o.o.", "o.o.o.o. oohhooOO"], 43, 44, t, rng, step=0.25, build=0.5) + groove(["O'.o.h.h. ooooOOOO"], 28, 28, t, rng) + groove(["O'.o.h.h. ooooOOOO"], 60, 60, t, rng)
    d.add("great drums", in_tune(great, Hand(t, 42, loose=0.004), s, {"O": -2.9, "o": -2.4}, sides={"o": -0.25, "h": 0.3, "O": 0.1}), -22.5, "beat", cut=35, hall=0.3, wood=0.05)
    d.add("boom", boom([(float(t.at(bar(b))), f) for b, f in ((1, 0.7), (21, 0.9), (45, 1), (53, 1), (61, 0.7))], s), -34, "beat", cut=25, top=200)

    metal = [(bar(b), "S", f) for b, f in ((13, 0.5), (21, 0.8), (45, 0.9), (53, 0.8))] + [(bar(b), "C", f) for b, f in ((21, 0.7), (25, 0.5), (45, 0.8), (49, 0.5), (53, 0.85), (57, 0.75), (61, 0.5))]
    d.add("cymbals", beaten(metal, Hand(t, 43), s, {"C": 0.25, "S": -0.2}), -31, "beat", cut=250, hall=0.3)
    d.add("riser", riser([(float(t.at(bar(b) - n)), float(t.at(bar(b))), f) for b, n, f in ((21, 4, 0.8), (45, 8, 1), (53, 4, 0.8))], s), -36, "beat", hall=0.2)

    seeds = [(bar(b) + i / 4, "H", (0.62 if i % 4 == 2 else 0.4 if i % 2 == 0 else 0.26)) for b in list(range(3, 33)) + list(range(41, 61)) for i in range(16)]
    d.add("gourd", drum(seeds, Hand(t, 44, late=0.003, loose=0.004), s, {"H": 0.5}), -31, "beat", cut=600, top=11000, wood=0.12)
    bronze = [(bar(b) + x, "J", f) for b in list(range(9, 33)) + list(range(41, 61)) for x, f in ((1, 0.6), (3, 0.7))]
    d.add("small bronze", drum(bronze, Hand(t, 45, loose=0.005), s, {"J": -0.45}), -31, "beat", cut=900, top=11000, wood=0.15, hall=0.1)
    hands = [(bar(b) + x, "C", f) for b in list(range(21, 29)) + list(range(45, 61)) for x, f in ((1, 0.7), (3, 0.8))]
    d.add("claps", drum(hands, Hand(t, 46, late=0.004, loose=0.005), s), -29, "beat", cut=350, top=8000, wood=0.35, hall=0.12)
    kick = groove(["K'....... K.K.....", "K'.....K. ..K....."], 5, 32, t, rng) + groove(["K'..K.... K.K.....", "K'.....K. ..K....K"], 41, 60, t, rng)
    d.add("kick", beaten(kick, Hand(t, 47, loose=0.002), s), -25, "beat", cut=38, top=3500)
