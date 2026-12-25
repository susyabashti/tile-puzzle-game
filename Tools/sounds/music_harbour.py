"""Harbour: evening by the sea, boats rock at the quay. Guitar and lyre, a singing bass, a far voice with a longing tune, slow strings.
6/8 at 46 dotted quarters a minute, a beat is an eighth. On D with the same five tones, F, Bb and B in the harmony."""
from kit import dice
from music_band import bass, chime, cloud, drone, guitar, harp, held, lyre, mallets, section, solo
from music_desk import Desk, Hand, Time, cells, loosen, only, phrase, ripple, steps, swell
from music_drums import bars, drum, pause

LONGING = "r:5 D4:1 | C5:4/ A4:1 G4:1 | A4:5 D4:1 | C5:3 D5:2* A4:1 | G4:5 E4:1 | G4:3 A4:2 C5:1 | A4:3* G4:2 E4:1 | D4:5 r:1"
HOME = "r:5 A4:1 | D5:4/ C5:1 A4:1 | C5:5 A4:1 | G4:3 A4:1 C5:2 | A4:5 G4:1 | E4:3 G4:2 A4:1 | G4:2.5% F4:.5? E4:1 C4:2 | D4:5 r:1"

ROCK = {  # the guitar, up and down with the swell
    "D": "D3! A3 E4 D4 A3 E4", "d": "D3! A3 D4 G4 D4 A3", "F": "F2! C3 A3 E4 A3 C3", "C": "C3! G3 D4 E4 D4 G3", "G": "G2! D3 A3 B3? A3 D3", "B": "Bb2! F3 A3 D4 A3 F3?", "A": "A2! E3 G3 C4 G3 E3", "a": "A2! E3 A3 D4 A3 E3",
}
ROOTS = {"D": "D2:3 A1:2 D2:1", "d": "D2:4 r:1 C2:1", "F": "F1:3 C2:2 F1:1", "C": "C2:3 G1:2 C2:1", "G": "G1:3 D2:2/ G1:1", "B": "Bb1:3 F1:2 Bb1:1", "A": "A1:3 E2:2/ A1:1", "a": "A1:4 r:1 C2:1"}
WIDE = {"D": "D3 A3 C4 E4", "d": "D3 A3 D4 G4", "F": "F2 C3 A3 E4", "C": "C3 G3 D4 E4", "G": "G2 D3 A3 D4", "B": "Bb2 F3 A3 D4", "A": "A2 E3 G3 C4", "a": "A2 E3 A3 D4"}
#        dusk     oars     longing           lanterns deep     home         night
PLAN = "DDFFCCdd DdFCDdAa DDFCGBAd DDFCABGd FCDdFCAa BBCCDDaa DDFCGBAdFCBA DdFCDD"


def make():
    """Puts the whole piece on the desk."""
    t = Time(138, 6, ((1, 0.93), (9, 1), (60, 1), (64, 0.92), (67, 0.78)), (0, 0.006), unit=0.5)
    d = Desk("harbour", t, 66, [("dusk", 1), ("oars", 9), ("longing", 17), ("answer", 25), ("lanterns", 33), ("deep water", 41), ("home", 49), ("night", 61)], seed=14, hall=3.6, wood=0.5, echo=1.5)
    d.arc = ((1, -2), (9, -1.5), (17, 0), (40, 0), (41, -2.5), (48, -2.5), (50, 0.5), (60, 0.5), (61, -2), (66, -4))
    d.tune = phrase(LONGING, 0, bar=6) + phrase(HOME, 48, bar=6)
    rng, s, bar, plan = dice(46), d.seconds, t.bar, PLAN.replace(" ", "")

    chords, i = [], 0
    while i < len(plan):
        n = 2 if plan[i:i + 2] in ("DD", "FF", "CC", "dd", "BB", "aa", "Dd", "Aa") else 1
        chords.append((i + 1, n, WIDE[plan[i]], 0.8 if i < 8 or 40 <= i < 60 else 0.6))
        i += n
    d.add("pad", cloud(held(chords, t), s, 6, open_to=1400, closed=330, rise=1.8, fall=2.8, apart=10), -29, cut=110, eq=((300, -2.5, 0.8),), hall=0.4,
          ride=((1, 1), (8, 0), (10, -16), (15, -12), (17, -2), (32, -2), (34, -9), (39, -8), (40.5, -2), (41, 2), (48, 2), (49, 0), (66, 1)))
    slow = [(b, n, tones.split(" ", 1)[1], f) for b, n, tones, f in chords if b < 9 or 25 <= b <= 32 or 41 <= b]
    d.add("strings", section(held(slow, t), s, 49, strength=0.5, late=0.05), -29, cut=150, top=3000, eq=((2300, -3, 0.8),), width=1.5, hall=0.7, ride=((1, 0), (8, -1), (25, -5), (32, -4), (41, 0), (48, 0), (49, -1), (57, 1), (61, -3), (66, -4)))
    d.add("drone", drone(held([(1, 9, "D2 A2", 0.6), (41, 8, "D2 A2", 0.5), (61, 6, "D2 A2", 0.6)], t), s, 7), -33, cut=45, hall=0.3)

    rock = [n for i, c in enumerate(plan) for n in steps(ROCK[c], bar(i + 1), 1, 1.6, 0.55)]
    rock = only(loosen(rock, rng, drop=0.14, grace=0.03, strong=3, keep=2), t, (5, 40), (49, 64))
    rock += [n for b, c in ((41, "Bb2+F3+A3+D4"), (43, "C3+G3+D4+E4"), (45, "D3+A3+D4+E4"), (47, "A2+E3+A3+D4"), (66, "D2+A2+D3+A3+D4+E4")) for n in phrase(f"{c}:6", bar(b), 0.5)]
    d.log("guitar", rock)
    d.add("guitar", guitar(rock, Hand(t, 81, loose=0.009), s, roll=0.04), -26, cut=80, eq=((250, -2.5, 0.9), (3000, -3, 0.8)), side=-0.3, hall=0.18, wood=0.2, echo=0.05, ride=((5, -3), (9, 0), (17, -2), (33, -1), (40, -1), (49, -1.5), (61, 0), (64, -3)))
    low = only([n._replace(force=n.force * rng.uniform(0.88, 1.1)) for n in cells(ROOTS, t, PLAN)], t, (9, 40), (49, 63))
    low += phrase("r:2 A2:1 C3:1 D3:2/ | r:6", bar(40), 0.6) + phrase("r:3 D2:3/ | r:6 | r:3 C2:3 | r:6 | r:3 D2:2 A2:1/ | G2:3 r:3 | A1:6 | r:3 A1:1 C2:1 A1:1", bar(41), 0.5, bar=6)
    d.log("bass", low)
    d.add("bass", bass(low, Hand(t, 82, late=0.012, loose=0.006), s), -26, cut=36, top=600, wood=0.08, hall=0.06, width=0.2, ride=((9, -3), (13, 0), (61, 0), (63, -4)))

    pairs = {  # lyre in thirds and fourths, answering the voice
        10: "r:2 E4+G4:1 A4+C5:3", 12: "r:3 G4+C5:1 E4+G4:2", 14: "r:2 A4+C5:1 G4+C5:1 E4+G4:2", 16: "r:1 E4+G4:1 G4+A4:1 A4+D5:3", 19: "r:2 E4+G4:1 A4+C5:1 r:2", 21: "r:3 D4+G4:1 E4+A4:2", 24: "r:2 A4+D5:1 G4+C5:1 E4+A4:2",
        33: "A4+C5:3 G4+C5:2 E4+A4:1", 34: "E4+G4:3 r:1 D4+G4:1 E4+A4:1", 35: "A4+D5:2.5* G4+C5:.5 E4+A4:3", 36: "r:3 D4+G4:1 E4+A4:1 G4+C5:1", 37: "A4+C5:2 C5+E5:2 A4+D5:1 G4+C5:1", 38: "E4+G4:4 G4+C5:1 A4+D5:1", 39: "G4+C5:2 E4+A4:1 E4+G4:3", 40: "D4+A4:5",
        51: "r:2 E4+G4:1 A4+C5:3?", 53: "r:3 D4+G4:1 E4+A4:2", 56: "r:2 A4+D5:1 G4+C5:1 E4+A4:2", 58: "r:1 G4+C5:1 E4+G4:4", 61: "r:2 E4+G4:1 A4+C5:3?", 63: "r:3 G4+C5:1 E4+A4:2?", 65: "r:3 A4+D5:3?"}
    both = [n for b, x in pairs.items() for n in phrase(x, bar(b), 0.58 if 33 <= b <= 40 else 0.5)]
    opening = phrase("r:6 | D3+A3+E4:6 | r:6 | F2+C3+A3+E4:6", bar(1), 0.5, bar=6)
    d.log("lyre", both + opening)
    d.add("lyre", lyre(both + opening, Hand(t, 83, late=0.006, loose=0.009), s, roll=0.03), -27, cut=100, eq=((350, -1.5, 0.8), (3200, -3, 0.8)), side=0.35, hall=0.28, wood=0.14, echo=0.22, ride=((1, 0), (32, 0), (33, 2), (40, 2), (41, 0)))

    first, second = phrase(LONGING, bar(17), 0.7, bar=6), phrase(HOME, bar(25), 0.66, bar=6)
    hint = phrase("r:3 D4:1 C5:2/ | A4:4 r:2 | r:6 | r:2 G4:1 A4:3 | G4:2 E4:4", bar(4), 0.5, bar=6)
    deep = phrase("r:2 A3:1 D4:3/ | F4:2? D4:4 | E4:3 D4:1 C4:2 | G3:4 r:2 | r:2 D4:1 G4:3/ | A4:3 G4:1 E4:2 | D4:4 E4:1 D4:1 | A3:5 D4:1", bar(41), 0.62, bar=6)
    back = phrase(LONGING.split("|", 1)[1] + " | r:5 A4:1", bar(49), 0.74, bar=6)[:-1]
    rise = phrase("r:5 G4:1 | C5:3 D5:2 E5:1 | D5:4* C5:1 A4:1 | D5:3 C5:1 A4:2 | G4:2 E4:1 A4:3~", bar(56), 0.74, bar=6)
    farewell = phrase("r:5 D4:1 | C5:4/ A4:1 G4:1 | A4:3 G4:1 E4:2 | D4:5 r:1", bar(61), 0.48, bar=6)
    song = [n for part in (hint, first[:7], first[7:], deep[:9], deep[9:], back[:7], back[7:], rise, farewell) for n in swell(part, 0.45, 0.35)]
    d.log("voice", song)
    d.add("voice", solo(song, Hand(t, 84, late=0.02, loose=0.012), s, "aah", 53, -4, voices=2, trem=(5.1, 0.2), scoop=0.7, glide=0.09), -24, cut=190, top=5000, eq=((1100, -2, 0.8), (2800, -3, 0.8)), side=0.0, hall=0.7, echo=0.16, ride=((1, -2), (9, 0), (41, 0), (60, 0), (61, -2)))
    pipe = [n for part in (second[:7], second[7:]) for n in swell(part, 0.45, 0.35)] + swell(phrase("r:3 A3:1 D4:2 | E4:3 D4:3 | r:6 | C4:3 D4:1 E4:2 | D4:3 A3:3 | r:3 E4:1 G4:2 | E4:6", bar(50), 0.5, bar=6), 0.5, 0.3)
    d.log("pipe", pipe)
    d.add("pipe", solo(pipe, Hand(t, 85, late=0.015, loose=0.01), s, "duduk", 69, -5, cents=8, trem=(4.8, 0.17), scoop=0.5), -25, cut=150, eq=((2800, -3, 0.8),), side=0.15, hall=0.42, wood=0.1, echo=0.12, ride=((25, 1), (32, 1), (49, -3), (60, -3)))

    waves = [n for b, lo, hi, f in ((3, 62, 86, .34), (7, 57, 81, .36), (16, 62, 84, .32), (32, 57, 86, .36), (40, 62, 86, .36), (42, 58, 82, .4), (44, 60, 84, .4), (46, 62, 86, .4), (48, 57, 86, .42), (56, 67, 88, .3), (60, 62, 86, .38), (64, 62, 86, .3)) for n in ripple(bar(b), 6, lo, hi, 1 / 3, rng, f)]
    d.log("harp", waves)
    d.add("harp", harp(waves, Hand(t, 86, loose=0.009), s), -31, cut=100, eq=((3200, -3, 0.8),), side=-0.15, width=1.4, hall=0.45, echo=0.2)
    lamps = [n for b in list(range(33, 41)) + list(range(57, 61)) for n in steps(["D5 . . A4 . C5", ". G4 . D5 . .", "A4 . D5 . . E5", ". C5 . A4 . ."][int(rng.integers(4))], bar(b), 1, 1, 0.42)]
    d.log("mallets", lamps)
    d.add("mallets", mallets(lamps, Hand(t, 87, loose=0.007), s, wood=4), -32, cut=200, top=6000, side=0.55, hall=0.3, wood=0.2, echo=0.25)
    lights = [(float(t.at(bar(b) + x)), p, f, 1.0) for b, x, p, f in ((1, 2, 86, .35), (2, 4, 93, .3), (6, 1, 88, .3), (8, 3, 86, .35), (33, 0, 93, .3), (41, 1, 86, .4), (42, 4, 93, .4), (43, 2, 88, .4), (44, 5, 91, .35), (45, 3, 86, .4), (47, 0, 93, .4), (48, 2, 88, .4), (62, 4, 86, .35), (64, 2, 93, .3), (66, 2, 86, .35), (66, 5, 88, .3))]
    d.add("lamps", chime(lights, s, ring=4.5), -38, hall=0.8, echo=0.35)
    percussion(d, t, s, rng)
    return d


def percussion(d, t, s, rng):
    """A great soft drum like a hull against the quay, a frame drum, and a gourd that breathes with the waves. Twelve steps to a bar."""
    rowing = ["D.....t.k...", "D.....T...k.", "D...k.t.....", "D.....t.k.k."]
    fuller = ["D...k.T.k.t.", "D.k...T...kk", "D.....T.k.D.", "D.t.k.T.t.k."]
    turns = ["D.k.t.T.kkTk", "D...k.T.D.Tk"]
    skins = bars(rowing, 9, 24, t, rng, 0.5, ghosts="F", chance=0.07, strong=0.6, soft=0.36) + bars(rowing + fuller[:1], 25, 32, t, rng, 0.5, fills=turns, every=8, ghosts="FK", chance=0.1, strong=0.66, soft=0.38)
    skins += bars(fuller, 33, 40, t, rng, 0.5, fills=turns, every=8, ghosts="FK", chance=0.12, strong=0.66, soft=0.4) + bars(fuller, 49, 60, t, rng, 0.5, fills=turns, ghosts="FK", chance=0.16, strong=0.78, soft=0.42)
    skins += bars(["D.....t.....", "D..........."], 61, 65, t, rng, 0.5, strong=0.45, soft=0.28)
    skins = pause(skins, t, (16, 3), (60, 3))
    d.add("frame drum", drum(skins, Hand(t, 91, loose=0.006), s, {"D": -0.05, "T": 0.15, "K": -0.2, "F": 0.25}), -24.5, "beat", cut=46, eq=((280, -2, 0.8), (3500, -2, 0.8)), wood=0.28, hall=0.12)
    hull = [(t.bar(b), "B", 0.62 if (b - 1) % 4 == 0 else 0.42) for b in range(5, 65) if b % 2 or 49 <= b <= 60] + [(t.bar(b) + 5, "B", 0.36) for b in (8, 16, 24, 32, 40, 48, 52, 56, 60)]
    d.add("great drum", drum(hull, Hand(t, 92, loose=0.006), s), -27.5, "beat", cut=32, hall=0.3, wood=0.06, ride=((5, -4), (9, 0), (40, 0), (41, -4), (48, -4), (49, 0), (61, -3)))
    tide = [(t.bar(b) + x, "H", f) for b in range(9, 64) if not 41 <= b <= 48 for x, f in ((0, 0.5), (1, 0.24), (2, 0.3), (3, 0.42), (4, 0.24), (5, 0.34)) if rng.random() < 0.9]
    tide += [(t.bar(b) + x + 0.5, "H", 0.2) for b in range(49, 61) for x in range(6) if rng.random() < 0.7]
    d.add("gourd", drum(tide, Hand(t, 93, late=0.005, loose=0.007), s, {"H": 0.5}), -35.5, "beat", cut=500, top=8500, wood=0.18, hall=0.05, ride=((9, -5), (14, 0), (60, 0), (64, -8)))
    pots = bars(["......p.....", "....p.....p.", "........p..."], 17, 40, t, rng, 0.5, soft=0.4) + bars(["....p...p.p.", "..p...p.....", "........p.p."], 49, 60, t, rng, 0.5, soft=0.42)
    d.add("pot", drum(pots, Hand(t, 94, loose=0.008), s, {"P": -0.45}), -31, "beat", cut=70, wood=0.2, hall=0.2, echo=0.12)
    metal = [(t.bar(b) + x, "J", f) for b, x, f in [(b, 3, 0.4) for b in range(33, 41, 2)] + [(b, 3, 0.5) for b in range(49, 61)] + [(b, 5, 0.32) for b in range(50, 61, 2)] + [(17, 0, 0.4), (25, 0, 0.4), (41, 0, 0.4), (61, 0, 0.4)]]
    d.add("cymbals", drum(metal, Hand(t, 95, late=0.006), s, {"J": -0.5}), -39, "beat", cut=1500, top=9000, wood=0.12, hall=0.25)
    d.add("gong", drum([(t.bar(b), "G", f) for b, f in ((1, 0.4), (17, 0.4), (41, 0.55), (49, 0.5), (66, 0.4))], Hand(t, 96), s), -36, "beat", cut=50, hall=0.35, width=0.5)
