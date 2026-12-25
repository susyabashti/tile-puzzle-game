"""Nile: sunrise over Giza. A lute hook that walks like a camel, a breathy flute that greets the sun, harp, frame drum and sistrum.
76 beats a minute, 4/4, the five tones on D with a little F and B for colour."""
from kit import dice
from music_band import bass, cloud, drone, harp, held, mallets, oud, section, solo
from music_desk import Desk, Hand, Time, cells, loosen, moved, phrase, swell
from music_drums import bars, drum, pause, rhythm

# The tune. Its first two bars, the greeting, come back in the lighthouse.
GREETING = "A4:2 G4:.5 A4:.5 C5:1 | A4:1.5* G4:.5 E4:2"
FIRST = GREETING + " | r:.5 D4:.5 E4:.5 G4:.5 A4:1/ G4:.5 E4:.5 | D4:3 r:1"
SECOND = "A4:2 G4:.5 A4:.5 D5:1/ | C5:1.5* A4:.5 G4:2 | r:.5 A4:.5 G4:.5% F4:.5 E4:1 C4:1 | D4:3 r:1"

WALK = {
    "D": "D3:.75 A3:.25 r:.5 G3:.5 A3:.5 r:.5 C4:.5 A3:.5", "d": "G3:.75 E3:.25 r:.5 G3:.5 A3:1 r:.5 C3:.5",
    "A": "A2:.75 E3:.25 r:.5 G3:.5 A3:.5 r:.5 C4:.5 A3:.5", "a": "E3:.75 G3:.25 r:.5 E3:.5 D3:1 r:.5 E3:.5",
    "C": "C3:.75 G3:.25 r:.5 A3:.5 G3:.5 r:.5 D4:.5 C4:.5", "c": "A3:.75 G3:.25 r:.5 E3:.5 G3:1 r:.5 C3:.5",
    "G": "G2:.75 D3:.25 r:.5 G3:.5 A3:.5 r:.5 D4:.5 A3:.5", "g": "D3:.75 G3:.25 r:.5 A3:.5 G3:1 r:.5 E3:.5",
    "F": "F2:.75 C3:.25 r:.5 A3:.5 G3:.5 r:.5 C4:.5 A3:.5", "f": "C3:.75 A3:.25 r:.5 G3:.5 E3:1 r:.5 C3:.5",
}
ROOTS = {"D": "D2:1.5 r:1 A1:.5 D2:.5 r:.5", "d": "D2:1.75 r:.75 C2:.5 r:.5 C2:.5", "A": "A1:1.5 r:1 E2:.5 A1:.5 r:.5", "a": "A1:1.75 r:.75 G1:.5 A1:1",
         "C": "C2:1.5 r:1 G2:.5 C2:.5 r:.5", "c": "C2:1.75 r:.75 A1:.5 r:.5 C2:.5", "G": "G1:1.5 r:1 D2:.5 G2:.5/ r:.5", "g": "G1:1.75 r:.75 A1:.5 r:.5 C2:.5",
         "F": "F1:1.5 r:1 C2:.5 F2:.5/ r:.5", "f": "F1:1.75 r:.75 G1:.5 A1:1"}

CHORDS = [
    (1, 4, "D3 A3 D4 E4", 0.5), (5, 2, "C3 G3 D4 E4", 0.55), (7, 2, "D3 A3 D4 G4", 0.55),
    (9, 2, "D3 A3 C4 E4", 0.5), (11, 2, "A2 E3 G3 C4", 0.5), (13, 2, "C3 G3 D4 E4", 0.55), (15, 2, "D3 A3 D4 G4", 0.5),
    (17, 1, "D3 A3 D4 E4", 0.55), (18, 1, "A2 E3 G3 C4", 0.55), (19, 1, "G2 D3 A3 B3", 0.55), (20, 1, "D3 A3 D4 E4", 0.55),
    (21, 2, "F2 C3 A3 E4", 0.7), (23, 1, "C3 G3 C4 E4", 0.6), (24, 1, "D3 A3 D4 G4", 0.55),
    (25, 2, "G2 D3 A3 D4", 0.6), (27, 2, "A2 E3 G3 C4", 0.6), (29, 2, "F2 C3 A3 E4", 0.7), (31, 2, "D3 A3 C4 G4", 0.6),
    (33, 2, "D3 A3 D4 E4", 0.8), (35, 2, "Bb2 F3 A3 D4", 0.8), (37, 2, "C3 G3 D4 E4", 0.85), (39, 2, "D3 A3 D4 G4", 0.8),
    (41, 1, "D3 A3 D4 E4", 0.6), (42, 1, "A2 E3 G3 C4", 0.6), (43, 1, "G2 D3 A3 B3", 0.6), (44, 1, "D3 A3 D4 E4", 0.6),
    (45, 2, "F2 C3 A3 E4", 0.75), (47, 1, "C3 G3 C4 E4", 0.7), (48, 1, "D3 A3 D4 G4", 0.65),
    (49, 2, "G2 D3 A3 D4", 0.7), (51, 1, "F2 C3 A3 E4", 0.7), (52, 1, "C3 G3 D4 E4", 0.65), (53, 5, "D3 A3 D4 E4", 0.5),
]
WALKS = "........DdAaCcDd" + "DAGdFfCd" + "GgAaFfDd" + "........" + "DAGdFfCd" + "GgFCDdD."


def make():
    """Puts the whole piece on the desk."""
    t = Time(76, 4, ((1, 0.93), (7, 1), (52, 1), (55, 0.93), (58, 0.8)), (0, 0.012, 0.004, 0.016))
    d = Desk("nile", t, 57, [("sunrise", 1), ("walk", 9), ("greeting", 17), ("answer", 25), ("stillness", 33), ("return", 41), ("wide", 49), ("away", 53)], seed=11)
    d.arc = ((1, -2.5), (8, -2), (11, -1), (17, 0), (32, 0), (33, -3), (40, -3), (41, 0.5), (52, 0.8), (53, -1.5), (57, -4))
    rng, s, bar = dice(76), d.seconds, t.bar

    d.add("drone", drone(held([(1, 16, "D2 A2", 0.7), (17, 16, "D2 A2", 0.35), (33, 8, "D2 A2 D3", 0.8), (41, 17, "D2 A2", 0.4)], t), s, 1), -32, cut=45, hall=0.3, ride=((9, 0), (17, -4), (25, -14), (32, -14), (33, 0), (40, 0), (42, -9), (52, -9), (53, -2)))
    d.add("pad", cloud(held(CHORDS, t), s, 2, open_to=1500, closed=330), -29.5, cut=110, eq=((300, -2.5, 0.8),), hall=0.35,
          ride=((1, 0), (8, 0), (9.5, -22), (15, -16), (17, -1), (32, 0), (33, 1), (41, -1), (45, 1), (53, 0)))
    choir = [c for c in CHORDS if c[0] >= 29]
    d.add("choir", section(held([(b, n, tones.split(" ", 1)[1], f) for b, n, tones, f in choir], t), s, 53, late=0.1), -31, cut=170, top=2600, width=1.5, hall=0.9,
          ride=((29, -5), (33, 0), (40, 0), (42, -5), (49, -2), (53, -4), (57, -9)))

    walk = loosen(cells(WALK, t, WALKS), rng)
    d.log("oud", walk)
    d.add("oud", oud(walk, Hand(t, 21, late=0.004, loose=0.007), s), -25.5, cut=75, eq=((250, -2.5, 0.9), (3000, -4, 0.8)), side=-0.22, width=0.8, hall=0.12, wood=0.22, echo=0.08,
          ride=((9, -3), (11, 0), (25, 0), (41, 0), (53, 0), (56, -8)))
    low = cells(ROOTS, t, WALKS)
    d.log("bass", low)
    d.add("bass", bass([n._replace(force=n.force * rng.uniform(0.9, 1.1)) for n in low], Hand(t, 22, late=0.008, loose=0.004), s), -27, cut=38, top=480, wood=0.08, width=0.2, ride=((9, -4), (13, 0), (53, 0), (56, -6)))

    rolls = [(1, "D2+A2+D3+A3+D4+E4"), (3, "D3+A3+E4+G4"), (5, "C2+G2+E3+D4+G4"), (7, "D2+A2+D3+G3+A3+D4"), (8, "A3+D4+E4+A4"), (33, "D2+A2+D3+A3+D4+E4"), (35, "Bb1+F2+D3+A3+D4"),
             (37, "C2+G2+D3+G3+E4"), (39, "D2+A2+D3+G3+D4+A4"), (57, "D2+A2+D3+A3+D4+A4+D5")]
    strings = [n for b, c in rolls for n in phrase(f"{c}:4", bar(b), 0.55)]
    drops = ["r:2.5 D5:.5 C5:.5 A4:.5", "r:1.5 G4:.5 A4:.5 D5:1.5?", "r:.5 E4:.5 G4:.5 D5:1.5 A4:1?", "r:2 A4:.25 C5:.25 D5:.5 A4:1?", "r:3 E5:.5? D5:.5?"]
    for b in [10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 30, 32, 42, 44, 46, 48, 50, 52, 54, 55]:
        strings += phrase(drops[int(rng.integers(len(drops)))], bar(b), 0.5)
    ripple = "D4:.25 E4:.25 G4:.25 A4:.25 C5:.25 D5:.25 E5:.25 G5:.25? r:2"
    strings += [n for b in (16, 40, 48) for n in phrase(ripple, bar(b) + 2, 0.4)]
    d.log("harp", strings)
    d.add("harp", harp(strings, Hand(t, 23, late=0.006, loose=0.009), s, roll=0.05), -28, cut=70, eq=((350, -1.5, 0.8), (3200, -3, 0.8)), side=0.25, width=1.2, hall=0.3, wood=0.1, echo=0.22)

    ticks = []
    for b in list(range(25, 33)) + list(range(45, 53)):
        three = ["A4 r G4 A4 r D5 r A4", "G4 r A4 C5 r A4 r E4", "D4 r A4 G4 r E4 r A4", "E4 r G4 A4 r C5 r D5"][int(rng.integers(4))]
        ticks += [n for i, w in enumerate(three.split()) if w != "r" for n in phrase(f"{w}:.5", bar(b) + i / 2, 0.5 if i % 3 == 0 else 0.38)]
    d.log("mallets", ticks)
    d.add("mallets", mallets(ticks, Hand(t, 24, loose=0.005), s), -31, cut=160, top=5000, side=0.45, hall=0.22, wood=0.25, echo=0.2, ride=((25, -6), (27, 0), (52, 0), (53, -4)))

    calls = swell(phrase("r:1 A4:2.5 G4:.25 A4:.25 | C5:1.5/ A4:.5 G4:1.5 r:.5", bar(3), 0.62, bar=4), 0.4, 0.4) + swell(phrase("r:.5 E4:.5 G4:.5 A4:2* G4:.5% | E4:1.5 C4:.5 D4:2", bar(6), 0.6, bar=4), 0.4, 0.4)
    first, second = phrase(FIRST, bar(17), 0.72, bar=4), phrase(SECOND, bar(21), 0.76, bar=4)
    replies = phrase("r:2 D5:.5 C5:.25 D5:.25 A4:1~", bar(26), 0.55) + phrase("r:1.5 G4:.5 A4:.5% G4:.5 E4:1", bar(28), 0.55) + phrase("r:1 C5:1.5* A4:.5 G4:1", bar(30), 0.6) + phrase("r:2 E4:.5 G4:.5 A4:1", bar(32), 0.5)
    again = phrase("A4:2 G4:.5 A4:.5 C5:1 | A4:1.5% G4:.5 E4:2 | r:.5 D4:.5 E4:.5 G4:.5 A4:1/ C5:.5 D5:.5 | D5:2.5~ r:1.5", bar(41), 0.76, bar=4)
    top = phrase("E5:1.5/ D5:.5 C5:.5 A4:.5 D5:1 | C5:1.5* A4:.5 G4:2 | r:.5 A4:.5 G4:.5% F4:.5 E4:1 C4:1 | D4:3 r:1", bar(45), 0.8, bar=4)
    wide = phrase("r:1 G4:.5 A4:.5 D5:2/ | C5:.5 A4:.5 G4:1.5* A4:1.5 | r:1 E4:.5 G4:.5 E4:.5 D4:1.5", bar(50), 0.7, bar=4)
    end = moved(phrase(GREETING, bar(54), 0.45), force=0.9)
    tune = calls + swell(first, 0.4) + swell(second, 0.3) + replies + swell(again, 0.4) + swell(top, 0.2) + swell(wide, 0.35) + swell(end, 0.2, 0.4)
    d.log("ney", tune)
    d.tune = first + second
    d.add("ney", solo(tune, Hand(t, 25, late=0.012, loose=0.01), s, "ney", 77, -4), -23.5, cut=190, eq=((2600, -2, 0.8), (6000, -3, 0.7)), side=0.06, hall=0.42, wood=0.08, echo=0.16)

    slow = phrase("r:1 A3:2.5/ G3:.5 | A3:1 C4:.5* D4:2.5 | F4:1.5 D4:.5% C4:.5 A3:1.5 | r:1 G3:.5 A3:.5 C4:.5 D4:1.5 | E4:2.5* D4:.5 C4:1 | D4:1.5% C4:.5 A3:1 G3:1 | A3:1 F#3:.25 G3:.25 A3:2.5~ | D3:0.5 E3:.5 G3:.5 A3:2.5",
                  bar(33), 0.7, bar=4)
    second_voice = phrase("r:4 | r:2 C4:.5 A3:.5 G3:1 | r:.5 G3:.5 A3:.5 B3:.5 D4:1 r:1 | r:1 D4:.5 E4:.5 G4:1 E4:1 | A3:2 C4:1 A3:1 | A3:1.5 G3:.5 E3:2 | r:1 E3:.5 D3:.5 C4:1 G3:1 | A3:3 r:1", bar(41), 0.6, bar=4)
    d.log("duduk", slow + second_voice)
    d.add("duduk", solo(swell(slow, 0.5) + swell(second_voice, 0.5), Hand(t, 26, late=0.015, loose=0.01), s, "duduk", 69, -4, cents=8, trem=(4.7, 0.22), scoop=0.7), -25, cut=120,
          eq=((2800, -3, 0.8),), side=-0.12, hall=0.45, wood=0.08, echo=0.12, ride=((33, 1), (40, 1), (41, -3), (57, -3)))
    percussion(d, t, s, rng)
    return d


def percussion(d, t, s, rng):
    """Frame drum, clay drum, gourd, sistrum and hands."""
    calm = ["D.....k. ..t...k.", "D...t... D...t.k.", "D.....t. ..k.t..."]
    walk = ["D.t.k.T. D.k.T.k.", "D.D.k.T. D...T.kk", "D.t...T. D.kkT.k.", "D..kk.T. D.k.t.T.", "D.t.k.T. ..D.T.k."]
    full = ["D.tkk.T. D.k.T.kk", "D.D.k.T. DkkkT.k.", "D.tkkkT. D.k.TkS.", "D..kD.T. D.kkT.kk"]
    turns = ["D.t.k.T. DkTkTkkk", "D.D.k.T. T.kkS.D.", "D.t.T.t. kktkTkkk"]
    skins = bars(calm, 5, 8, t, rng, ghosts="FK", chance=0.08, soft=0.36, strong=0.6) + bars(walk, 9, 16, t, rng, fills=turns, every=8, ghosts="KF", chance=0.18, strong=0.75)
    skins += bars(walk, 17, 24, t, rng, fills=turns, ghosts="KF", chance=0.2) + bars(full, 25, 32, t, rng, fills=turns, ghosts="KF", chance=0.2)
    skins += bars(["D....... ........", "D......k ........"], 33, 39, t, rng, strong=0.45, soft=0.3) + rhythm("....k.k. t.kkT.Tk", t.bar(40), soft=0.4, strong=0.65)
    skins += bars(full, 41, 52, t, rng, fills=turns, ghosts="KF", chance=0.25) + bars(calm, 53, 56, t, rng, ghosts="F", chance=0.1, strong=0.55, soft=0.32)
    skins = pause(skins, t, (24, 3), (52, 2))
    d.add("frame drum", drum(skins, Hand(t, 31, loose=0.006), s, {"D": -0.05, "T": 0.12, "K": -0.18, "S": 0.1, "F": 0.2}), -23, "beat", cut=45, eq=((280, -2, 0.8), (3500, -2, 0.8)), wood=0.3, hall=0.07)

    talk = ["....n.m. ..n...mm", "..m...n. ....nmn.", "......nm n...m...", "..n.m... ..mmn.m."]
    clay = bars(talk, 25, 32, t, rng, fills=["O...n.mm N.mnNmnm"], ghosts="M", chance=0.12) + bars(talk, 41, 52, t, rng, fills=["O...n.mm N.mnNmnm", "..n.m.n. O.OnN..."], ghosts="M", chance=0.16)
    d.add("clay drum", drum(clay, Hand(t, 32, late=0.003, loose=0.005), s, {"O": 0.1, "N": 0.42, "M": 0.3}), -28, "beat", cut=70, eq=((1200, -2, 0.8), (3500, -3, 0.8)), wood=0.35, hall=0.08)

    seeds = bars(["h...H... h...H..."], 9, 12, t, rng, soft=0.3, strong=0.5) + bars(["h.h.H.h. h.h.H.h.", "h.h.H.hh h.h.H.h."], 13, 32, t, rng, soft=0.32, strong=0.58)
    seeds += bars(["h.hhH.hh h.hhH.hh", "h.h.H.hh hhh.H.hh", "h.hhH.h. h.hhHhhh"], 41, 52, t, rng, soft=0.3, strong=0.58) + bars(["h...H... h...H..."], 53, 55, t, rng, soft=0.25, strong=0.4)
    d.add("gourd", drum(seeds, Hand(t, 33, late=0.006, loose=0.005), s, {"H": 0.55}), -34, "beat", cut=500, top=9000, wood=0.2, ride=((9, -5), (13, 0), (52, 0), (56, -5)))

    bronze = [(t.bar(b) + beat, "R", f) for b in range(3, 57) for beat, f in ((1, 0.35), (3, 0.6)) if not 33 <= b <= 40 and (b > 8 or beat == 3) and (beat == 3 or rng.random() < 0.5)]
    bronze += [(t.bar(b) + 3.5, "R", 0.3) for b in range(12, 52, 4)] + [(t.bar(b), "R", 0.35) for b in (33, 35, 37, 39)]
    d.add("sistrum", drum(bronze, Hand(t, 34, late=0.01, loose=0.008), s, {"R": -0.55}), -37, "beat", cut=1500, top=8500, wood=0.15, hall=0.25)

    hands = [(t.bar(b) + beat, "C", f) for b in range(45, 53) for beat, f in ((1.5, 0.5), (3, 0.75))]
    d.add("claps", drum(hands, Hand(t, 35, late=0.012, loose=0.006), s), -33, "beat", cut=350, top=4500, eq=((2500, -3, 0.8),), wood=0.4, hall=0.15)

    deep = [(t.bar(b), "B", f) for b, f in ((5, 0.4), (7, 0.4), (9, 0.6), (13, 0.5), (17, 0.75), (21, 0.65), (25, 0.75), (29, 0.6), (33, 0.55), (35, 0.4), (37, 0.45), (39, 0.4), (41, 0.85), (45, 0.8), (49, 0.8), (53, 0.55), (57, 0.45))]
    deep += [(t.bar(b) + 3.5, "B", 0.4) for b in (16, 24, 32, 44, 48)]
    d.add("deep drum", drum(deep, Hand(t, 36, loose=0.003), s), -29, "beat", cut=32, hall=0.25, wood=0.1)
    d.add("gong", drum([(t.bar(1), "G", 0.4), (t.bar(17), "G", 0.5), (t.bar(33), "G", 0.55), (t.bar(41), "G", 0.6), (t.bar(57), "G", 0.4)], Hand(t, 37), s), -36, "beat", cut=50, hall=0.3, width=0.5)
