"""Marble: white columns in morning light. Lyre and wooden mallets, a noble horn, a double pipe that leads a dance, claps and tambourine.
92 beats a minute, 5/4; the dance counts the same ten eighths as 3+3+2+2. Centred on G, with the same five tones, B and F for colour."""
from kit import dice
from music_band import bass, chime, cloud, held, lyre, mallets, section, solo
from music_desk import Desk, Hand, Time, loosen, only, phrase, steps, swell
from music_drums import bars, drum, pause, rhythm

# The tune. Its first two bars, the climb, come back in the lighthouse.
CLIMB = "D4:1 G4:1.5 A4:.5 D5:2 | C5:1 A4:1.5 C5:.5 G4:2"
FIRST = CLIMB + " | D4:1 G4:1.5 A4:.5 E5:2 | D5:1* C5:1 A4:2.5 r:.5"
SECOND = "E5:1.5* D5:.5 C5:1 D5:2 | C5:1.5 A4:.5 G4:1 A4:2 | E4:1 G4:1.5 A4:.5 C5:1 A4:1 | G4:3.5 r:1.5"
DANCE = "D5:1! C5:.5 A4:1 G4:.5 A4:.5 C5:.5 D5:1! | C5:1 A4:.5 G4:1 E4:.5 G4:1 A4:.5 r:.5 | G4:1! A4:.5 C5:1 D5:.5 E5:.5 D5:.5 C5:1 | A4:1* G4:.5 A4:1.5 D5:1.5 r:.5"
REPLY = "D4:.5 G4:.5 A4:.5 C5:.5 A4:.5 G4:.5 A4:.5 G4:.5 E4:1 | G4:.5 A4:.5 C5:.5 D5:.5 C5:.5 A4:.5 G4:1 D4:1"

TREAD = {  # ten eighths for the mallets
    "G": "G3! D4 G4 A4 . D4 G4! . A4 D4", "g": "G3! D4 A4 G4 . D4 A4! . G4 .", "C": "C4! G4 A4 D5 . G4 E4! . G4 A4", "D": "D4! A4 D5 A4 . G4 D4! . E4 G4",
    "A": "A3! E4 G4 C5 . E4 G4! . A4 E4", "F": "F3! C4 G4 A4 . C4 G4! . A4 C5", "E": "E4! G4 D5 A4 . G4 E4! . D4 G4",
}
ROOTS = {"G": "G1:1.5 r:.5 D2:1 G2:1/ D2:1", "g": "G1:2 r:1 A1:1 r:.5 D2:.5", "C": "C2:1.5 r:.5 G2:1 E2:1 G1:1", "D": "D2:1.5 r:.5 A1:1 D2:1 C2:1", "A": "A1:1.5 r:.5 E2:1 A1:1 G1:1", "F": "F1:1.5 r:.5 C2:1 F2:1/ C2:1",
         "E": "E2:1.5 r:.5 D2:1 E2:1 r:1"}
LEAP = {"G": "G1:1 r:.5 G1:.5 r:1 D2:1 G2:.5/ D2:.5", "g": "G1:1 r:.5 D2:1 r:.5 G1:1 A1:1", "C": "C2:1 r:.5 C2:.5 r:1 G1:1 C2:.5 G1:.5", "D": "D2:1 r:.5 D2:.5 r:1 A1:1 C2:.5 D2:.5", "A": "A1:1 r:.5 A1:.5 r:1 E2:1 G1:1", "F": "F1:1 r:.5 F1:.5 r:1 C2:1 D2:1", "E": "E2:1 r:.5 E2:.5 r:1 D2:1 G1:1"}
WIDE = {"G": "G2 D3 A3 B3", "g": "G2 D3 A3 D4", "C": "C3 G3 D4 E4", "D": "D3 A3 D4 E4", "A": "A2 E3 G3 C4", "F": "F2 C3 G3 A3", "E": "E3 G3 B3 D4"}
#        dawn   columns  procession dance      shade  meeting    evening
PLAN = "gggCgD GgCDGgAD GCDACFEg GgCDGgFCDg GgCFAD GCDACFEgFC GgCgGg"


def make():
    """Puts the whole piece on the desk."""
    t = Time(92, 5, ((1, 0.9), (7, 1), (48, 1), (52, 0.93), (55, 0.78)), (0, 0.010, 0.002, 0.012))
    d = Desk("marble", t, 54, [("dawn", 1), ("columns", 7), ("procession", 15), ("dance", 23), ("shade", 33), ("meeting", 39), ("evening", 49)], seed=13, hall=2.9, wood=0.6, echo=1.0)
    d.arc = ((1, -2), (7, -1), (15, 0), (32, 0.5), (33, -3), (38, -3), (39, 0), (48, 0.8), (49, -2), (54, -4))
    d.tune = phrase(FIRST, 0, bar=5) + phrase(SECOND, 20, bar=5) + phrase(DANCE, 40, bar=5)
    rng, s, bar, plan = dice(92), d.seconds, t.bar, PLAN.replace(" ", "")

    chords = [(i + 1, 1, WIDE[c], 0.75 if 33 <= i + 1 <= 38 else 0.55) for i, c in enumerate(plan)]
    d.add("pad", cloud(held(chords, t), s, 5, open_to=1800, closed=380, rise=1.1, fall=2.0, apart=8), -30, cut=130, eq=((300, -2, 0.8),), hall=0.35,
          ride=((1, 1), (6, 0), (7.5, -18), (12, -14), (15, -1), (22, -1), (23.5, -12), (31, -8), (32, -4), (33, 2), (38, 2), (39, 0), (49, 0), (54, 0)))
    strings = [(b, n, tones.split(" ", 1)[1], f) for b, n, tones, f in chords if 33 <= b <= 48]
    d.add("strings", section(held(strings, t), s, 49, strength=0.5, late=0.05), -30, cut=170, top=3200, eq=((2300, -3, 0.8),), width=1.4, hall=0.6, ride=((33, 1), (38, 1), (39, -3), (44, -1), (48, -2)))

    tread = [n for i, c in enumerate(plan) if 7 <= i + 1 <= 48 for n in steps(TREAD[c], bar(i + 1), 0.5, 0.5, 0.5)]
    tread = only(loosen(tread, rng, drop=0.13, grace=0.0, strong=5), t, (7, 20), (25, 28), (31, 32), (39, 46))
    d.log("mallets", tread)
    d.add("mallets", mallets(tread, Hand(t, 61, loose=0.005), s, wood=2), -27.5, cut=120, top=6000, eq=((350, -2, 0.8),), side=-0.35, width=0.8, hall=0.16, wood=0.28, echo=0.07, ride=((7, -2), (9, 0), (15, -2), (22, -2), (39, -2)))
    walk = [n._replace(force=n.force * rng.uniform(0.9, 1.1)) for i, c in enumerate(plan) for n in phrase((LEAP if 23 <= i + 1 <= 32 or 43 <= i + 1 <= 46 else ROOTS)[c], bar(i + 1), 0.6)]
    walk = only(walk, t, (9, 32), (39, 50))
    d.log("bass", walk)
    d.add("bass", bass(walk, Hand(t, 62, late=0.006, loose=0.004), s), -27, cut=36, top=520, wood=0.08, width=0.2, ride=((9, -4), (13, 0), (48, 0), (50, -5)))

    dawn = "G2+D3:1.5 A3:.5 B3:.5? D4:1.5 G4:1 | r:.5 A3:.5 D4:.5 G4:1 A4:2.5 | G2+D3:1 G3:.5 A3:.5 D4:1 r:2 | C3+G3:1.5 D4:.5 E4:1 G4:2 | r:1 D4:.5 G4:.5 A4:1 D5:2? | D3+A3:1 D4:.5 E4:.5 G4:.5 A4:.5 D5:2"
    rolls = [n for b in range(9, 23) if b % 2 for n in phrase(f"r:3 {['D4+G4+A4', 'G4+C5+D5', 'E4+G4+D5'][int(rng.integers(3))]}:1 {['D5', 'G4', 'E5'][int(rng.integers(3))]}:1?", bar(b), 0.5)]
    trim = {15: "r:3 D3:.5 G3:.5 D4:1", 16: "r:3 G3:.5 A3:.5 C4:1", 17: "r:3 E4:.5 D4:.5 A3:1", 18: "r:3.5 E4:.5* D4:.5 C4:.5", 20: "r:3 C4:.5 A3:.5 G3:1", 22: "r:1.5 D3:.5 G3:.5 A3:.5 D4:.5 G4:.5 A4:1"}
    trims = [n for b, x in trim.items() for n in phrase(x, bar(b), 0.55)]
    reply = phrase(REPLY, bar(27), 0.7, bar=5) + phrase(REPLY, bar(27), 0.45, shift=-12, bar=5) + phrase("r:.5 G4:.5 A4:.5 D5:.5 C5:.5 A4:.5 G4:1 A4:1 | C5:.5 A4:.5 G4:.5 E4:.5 G4:.5 A4:.5 G4:.5 D4:1.5", bar(31), 0.65, bar=5)
    counter = phrase("r:2 G4:.5 A4:.5 D5:1.5 C5:.5 | r:2 E4:.5 G4:.5 A4:2 | r:2 A4:.5 D5:.5 E5:1.5* D5:.5 | r:1 G4:.5 C5:.5 A4:1 G4:1 E4:1", bar(43), 0.55, bar=5)
    evening = phrase(CLIMB + " | G2+D3+A3:2 D4:.5 G4:.5 A4:2? | D4:1 G4:1.5 A4:.5 D5:2 | C5:1.5? A4:.5 G4:3 | G2+D3+G3+D4+A4:5", bar(49), 0.55, bar=5)
    plucks = phrase(dawn, bar(1), 0.55, bar=5) + rolls + trims + reply + counter + evening + [n for b, x in ((33, "G2+D3+A3+B3+D4"), (35, "C3+G3+D4+E4"), (37, "A2+E3+G3+C4")) for n in phrase(f"{x}:5", bar(b), 0.5)]
    d.log("lyre", plucks)
    d.add("lyre", lyre(plucks, Hand(t, 63, loose=0.007), s, roll=0.035), -26, cut=90, eq=((350, -1.5, 0.8), (3200, -3, 0.8)), side=0.25, hall=0.2, wood=0.2, echo=0.12)

    call = phrase("r:5 | r:1 D4:1 G4:3 | D4:1 G4:1.5 A4:.5 D5:2 | C5:1? A4:3 r:1", bar(2), 0.5, bar=5)
    shade = phrase("G3:2 D4:3 | C4:2 A3:1 G3:2 | E4:2 D4:1 G4:2 | F4:1? E4:.5 C4:.5 A3:3 | G3:1 C4:1.5 E4:.5 D4:2 | D4:4 r:1", bar(33), 0.68, bar=5)
    noble = phrase(FIRST, bar(39), 0.62, bar=5, shift=-12) + phrase("C4:2 G4:3 | C4:1 F4:1? G4:1 E4:2 | C4:2 D4:1 E4:2 | D4:4 r:1", bar(43), 0.6, bar=5)
    horn = [n for part in (call, shade[:9], shade[9:], noble[:13], noble[13:]) for n in swell(part, 0.55, 0.35)]
    d.log("horn", horn)
    d.add("horn", solo(horn, Hand(t, 64, late=0.012, loose=0.008), s, "ooh", 60, 3, trem=(4.6, 0.07), scoop=0.25, glide=0.06), -26.5, cut=110, top=3800, eq=((350, -1.5, 0.8),), side=-0.12, hall=0.6, wood=0.08, ride=((1, -3), (6, -3), (33, 1), (39, 0)))

    lead = swell(phrase(FIRST, bar(15), 0.7, bar=5), 0.6, 0.3) + swell(phrase(SECOND, bar(19), 0.72, bar=5), 0.3, 0.35)
    late = swell(phrase("r:3 G4:.5 A4:.5 D5:1 | E5:2/ D5:1 C5:1 A4:1 | r:5 | r:2 D5:1 E5:.5% D5:.5 A4:1", bar(39), 0.55, bar=5), 0.5, 0.3)
    top = swell(phrase(SECOND, bar(43), 0.74, bar=5), 0.3, 0.3) + swell(phrase("r:1 D5:1.5 C5:.5 A4:2 | G4:1.5 A4:.5 D4:3", bar(51), 0.42, bar=5), 0.4, 0.4)
    d.log("flute", lead + late + top)
    d.add("flute", solo(lead + late + top, Hand(t, 65, late=0.012, loose=0.008), s, "flute", 73, -4, cents=-4, trem=(5.3, 0.13), scoop=0.35), -24, cut=200, eq=((2600, -2.5, 0.8),), side=0.08, hall=0.34, wood=0.12, echo=0.1)

    pipes = phrase(DANCE, bar(23), 0.72, bar=5) + phrase("E5:1! D5:.5 C5:1 A4:.5 C5:.5 D5:.5 A4:1 | G4:1 A4:.5 G4:1 E4:.5 G4:1.5 r:.5 | r:5 | r:5", bar(29), 0.74, bar=5)
    under = phrase("G3:5 | A3:5 | G3:5 | D4:4 r:1", bar(23), 0.45, bar=5) + phrase("C4:5 | G3:4.5 r:.5", bar(29), 0.45, bar=5)
    d.log("pipes", pipes + under)
    d.add("pipes", solo(swell(pipes, 0.6, 0.2), Hand(t, 66, late=0.004, loose=0.006), s, "aulos", 68, -4, trem=(5.6, 0.1), scoop=0.3, glide=0.03), -25, cut=220, top=5500, eq=((1250, -2, 0.9), (2900, -4, 0.7)), side=-0.2, hall=0.22, wood=0.25, echo=0.06)
    d.add("low pipe", solo(under, Hand(t, 67, late=0.01), s, "aulos", trem=(4.5, 0.03), scoop=0.2), -33, cut=150, top=2500, side=-0.3, hall=0.25, wood=0.25)

    glints = [(float(t.at(bar(b) + x)), p, f, 1.0) for b, x, p, f in ((2, 3, 86, .4), (4, 4, 91, .35), (6, 2, 86, .4), (15, 0, 91, .3), (23, 0, 86, .3), (33, 0, 91, .45), (34, 3, 86, .4), (35, 3, 88, .4), (36, 2, 93, .35), (37, 4, 86, .45), (38, 2, 91, .4), (39, 0, 86, .35), (50, 4, 86, .35), (52, 4, 91, .35), (54, 1, 86, .35), (54, 3, 91, .3))]
    d.add("glints", chime(glints, s), -38, hall=0.7, echo=0.3)
    percussion(d, t, s, rng)
    return d


def percussion(d, t, s, rng):
    """Frame drum, tambourine, small sticks and a circle of clapping dancers. Twenty steps to a bar."""
    walk = ["D...t.k.T... D...t.k.", "D...k.t.T.k. D...T...", "D.....k.T... D.k.t...", "D...t.k.T... D.t.T.kk"]
    skip = ["D...k. T...k. D...T.k.", "D.k.t. T...kk D...T...", "D...k. T.k.t. D.k.T.k.", "D..kk. T...k. D.kkT..."]
    turns = ["D...k. T.kkT. D.T.TkTk", "D.k.t. T.kkkk S...D.kk"]
    skins = bars(walk, 7, 10, t, rng, strong=0.55, soft=0.32) + bars(walk, 11, 21, t, rng, ghosts="KF", chance=0.1, strong=0.7, soft=0.38) + rhythm("D...k.t.T.k. DkT.TkTk", t.bar(22), strong=0.75)
    skins += bars(skip, 23, 32, t, rng, fills=turns, every=5, ghosts="KF", chance=0.18, strong=0.85, soft=0.42) + [(t.bar(b), "D", 0.4) for b in (33, 35, 37)] + rhythm("........ ....k.t.T.kk", t.bar(38), strong=0.6, soft=0.36)
    skins += bars(walk, 39, 42, t, rng, ghosts="KF", chance=0.18, strong=0.75) + bars(skip, 43, 48, t, rng, fills=turns, every=6, ghosts="KF", chance=0.2, strong=0.85) + bars(["D........... D......."], 49, 51, t, rng, strong=0.45)
    skins = pause(skins, t, (14, 3), (48, 3))
    d.add("frame drum", drum(skins, Hand(t, 71, loose=0.005), s, {"D": 0, "T": 0.15, "K": -0.15, "S": 0.1, "F": 0.25}), -24, "beat", cut=48, eq=((280, -2, 0.8), (3500, -2, 0.8)), wood=0.32, hall=0.06)
    ring = bars(["......j. ....j.......", "....j... ..j...j....."], 11, 22, t, rng, soft=0.4) + bars(["j...j.J...j.j...J...", "j...j.J...j.j.j.J.j."], 23, 32, t, rng, strong=0.6, soft=0.34) + bars(["....j...J.......J..."], 39, 42, t, rng, strong=0.45, soft=0.3)
    ring += bars(["j...j.J...j.j...J...", "j...j.J.j.j.j...J.j."], 43, 48, t, rng, strong=0.6, soft=0.34) + [(t.bar(b), "J", 0.4) for b in (33, 36, 49)]
    d.add("tambourine", drum(ring, Hand(t, 72, late=0.004, loose=0.005), s, {"J": 0.5}), -36, "beat", cut=1500, top=9500, wood=0.2, hall=0.1)
    seeds = bars(["h...h...h...h...h..."], 9, 22, t, rng, soft=0.36) + bars(["H.h.h.H.h.h.H.h.H.h."], 25, 32, t, rng, strong=0.5, soft=0.28) + bars(["h.h.H.h.h.h.H.h.h.h."], 39, 48, t, rng, strong=0.45, soft=0.28)
    d.add("gourd", drum(seeds, Hand(t, 73, late=0.005, loose=0.004), s, {"H": -0.55}), -36, "beat", cut=600, top=9000, wood=0.15)
    hands = bars(["C.....C.....C...C..."], 23, 26, t, rng, strong=0.7) + bars(["C.....C.....C...C...", "C.....C.....C...C.c."], 29, 32, t, rng, strong=0.78, soft=0.5) + bars(["........C.......C...", "........C......cC..."], 43, 48, t, rng, strong=0.66, soft=0.4)
    d.add("claps", drum(hands, Hand(t, 74, late=0.006, loose=0.005), s), -30, "beat", cut=350, top=5000, eq=((2600, -3, 0.8),), wood=0.45, hall=0.15)
    sticks = bars(["..w...w.....w.....w.", "w.......w...w..w...."], 13, 22, t, rng, soft=0.34) + bars(["w...w.w...w.w...w.w."], 27, 32, t, rng, soft=0.36)
    d.add("sticks", drum(sticks, Hand(t, 75, loose=0.005), s, {"W": 0.65}), -37, "beat", cut=300, top=5000, wood=0.35, hall=0.12, echo=0.1)
    deep = [(t.bar(b), "B", f) for b, f in ((7, 0.4), (11, 0.5), (15, 0.7), (19, 0.6), (23, 0.8), (27, 0.65), (31, 0.6), (33, 0.55), (35, 0.4), (37, 0.45), (39, 0.75), (43, 0.8), (47, 0.7), (49, 0.5), (54, 0.35))] + [(t.bar(b) + 4, "B", 0.45) for b in (14, 22, 32, 38, 42)]
    d.add("deep drum", drum(deep, Hand(t, 76, loose=0.003), s), -29.5, "beat", cut=32, hall=0.25)
