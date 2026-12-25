"""Terraces: the gardens of Babylon, water running from step to step. Two hammered dulcimers that interlock, a reed that sings a work song,
clay drum, clay pot and harp runs. 7/8 as 3+2+2, a beat is an eighth, 93 quarters a minute. Centred on A, with the same five tones, F and B for colour."""
from kit import dice
from music_band import bass, cloud, drone, harp, held, mallets, oud, santur, section, solo
from music_desk import Desk, Hand, Time, cells, loosen, only, phrase, ripple, swell
from music_drums import bars, drum, pause, rhythm

SONG = "E4:1 A4:2 A4:2 G4:2 | A4:3 C5:2 A4:2 | G4:1 A4:2* G4:2 E4:2 | D4:5 r:2 | E4:1 A4:2 A4:2 B4:2? | C5:3/ D5:2 C5:2 | A4:3% G4:2 E4:2 | A4:5~ r:2"
RISE = "E5:3/ D5:2 C5:2 | A4:3 C5:2 D5:2 | C5:1 A4:2* G4:2 A4:2 | E4:5 r:2 | D4:1 E4:2 G4:2 A4:2 | C5:3 A4:2 G4:2 | E4:1 G4:2* E4:2 D4:2 | A3:5 r:2"

LEFT = {  # steady eighths, the first of three strokes is the lowest
    "A": "A3:1 E4:1 A4:1 G4:1 E4:1 D4:1 E4:1", "a": "A3:1 E4:1 G4:1 A4:1 E4:1 G4:1 D4:1",
    "G": "G3:1 D4:1 A4:1 G4:1 D4:1 E4:1 D4:1", "g": "G3:1 D4:1 E4:1 G4:1 A4:1 G4:1 D4:1",
    "D": "D4:1 A3:1 D4:1 E4:1 G4:1 A4:1 G4:1", "d": "D4:1 G4:1 A4:1 E4:1 D4:1 A3:1 D4:1",
    "F": "F3:1 C4:1 A4:1 G4:1 C4:1 E4:1 C4:1", "f": "F3:1 C4:1 E4:1 A4:1 G4:1 E4:1 C4:1",
    "C": "C4:1 G4:1 E4:1 D4:1 G4:1 C4:1 E4:1", "E": "E3:1 D4:1 G4:1 E4:1 D4:1 G4:1 A4:1",
}
RIGHT = {  # the gaps between them
    "A": "r:.5 C5:.5 r:.5 D5:.5 r:1 r:.5 C5:.5 r:1 A4:.5 C5:.5 r:1", "a": "r:1.5 E5:.5 r:.5 D5:.5 r:.5 C5:.5 r:1 r:.5 A4:.5 r:1",
    "G": "r:.5 D5:.5 r:.5 C5:.5 r:1 r:.5 D5:.5 r:1 A4:.5 G4:.5 r:1", "g": "r:1.5 D5:.5 r:.5 A4:.5 r:.5 D5:.5 r:1 r:.5 G4:.5 r:1",
    "D": "r:.5 A4:.5 r:.5 D5:.5 r:1 r:.5 E5:.5 r:1 D5:.5 A4:.5 r:1", "d": "r:1.5 C5:.5 r:.5 D5:.5 r:.5 A4:.5 r:1 r:.5 G4:.5 r:1",
    "F": "r:.5 C5:.5 r:.5 E5:.5 r:1 r:.5 C5:.5 r:1 A4:.5 G4:.5 r:1", "f": "r:1.5 C5:.5 r:.5 A4:.5 r:.5 E5:.5 r:1 r:.5 C5:.5 r:1",
    "C": "r:.5 E5:.5 r:.5 D5:.5 r:1 r:.5 C5:.5 r:1 G4:.5 A4:.5 r:1", "E": "r:.5 D5:.5 r:.5 A4:.5 r:1 r:.5 D5:.5 r:1 E5:.5 D5:.5 r:1",
}
ROOTS = {"A": "A1:2.5 r:.5 E2:1.5 r:.5 A1:1 G1:1", "a": "A1:2.5 r:1.5 G1:1 A1:1 r:1", "G": "G1:2.5 r:.5 D2:1.5 r:.5 G1:1 A1:1", "g": "G1:2.5 r:1.5 D2:1 E2:1 r:1",
         "D": "D2:2.5 r:.5 A1:1.5 r:.5 D2:1 C2:1", "d": "D2:2.5 r:1.5 C2:1 D2:1 r:1", "F": "F1:2.5 r:.5 C2:1.5 r:.5 F1:1 G1:1", "f": "F1:2.5 r:1.5 C2:1 G1:1 r:1",
         "C": "C2:2.5 r:.5 G2:1.5/ r:.5 C2:1 B1:1", "E": "E2:2.5 r:.5 D2:1.5 r:.5 E2:1 G1:1"}
#        water    looms        song             garden   weaving          height   water
PLAN = "........ AaAaGgDdAaGg AaDdAaGgFfAaCEAa ........ AaDdAaGgFfAaCEAa FfGgAaDd AaAa...."
WIDE = {"A": "A2 E3 A3 C4", "G": "G2 D3 A3 D4", "D": "D3 A3 D4 E4", "F": "F2 C3 A3 E4", "C": "C3 G3 D4 E4", "E": "E3 G3 B3 D4"}


def make():
    """Puts the whole piece on the desk."""
    t = Time(186, 7, ((1, 0.95), (9, 1), (68, 1), (73, 0.92), (77, 0.8)), (0, 0.009), unit=0.5)
    d = Desk("terraces", t, 76, [("water", 1), ("looms", 9), ("song", 21), ("garden", 37), ("weaving", 45), ("height", 61), ("water", 69)], seed=12, hall=2.8, wood=0.45, echo=1.5)
    d.arc = ((1, -2), (9, -1.5), (21, 0), (36, 0), (37, -3), (44, -3), (45, 0), (61, 0.8), (68, 0.5), (70, -2), (76, -4))
    d.tune = phrase(SONG, 0, bar=7) + phrase(RISE, 56, bar=7)
    rng, s, bar, plan = dice(93), d.seconds, t.bar, PLAN.replace(" ", "")

    chords = [(1, 4, "A2 E3 B3 C4", 0.55), (5, 2, "G2 D3 A3 D4", 0.55), (7, 2, "D3 A3 D4 E4", 0.5), (37, 2, "F2 C3 A3 E4", 0.8), (39, 2, "G2 D3 A3 B3", 0.75), (41, 2, "A2 E3 A3 C4", 0.75), (43, 2, "D3 A3 D4 G4", 0.8), (73, 4, "A2 E3 A3 D4", 0.5)]
    chords += [(i + 1, 1 if plan[i + 1:i + 2].upper() != c else 2, WIDE[c], 0.6 if i < 60 else 0.75) for i, c in enumerate(plan) if c.isupper()]
    chords.sort()
    d.add("pad", cloud(held(chords, t), s, 3, open_to=1500, closed=360, apart=11), -29, cut=110, eq=((300, -2.5, 0.8),), hall=0.35,
          ride=((1, 1), (8, 0), (10, -20), (15, -16), (20, -5), (21, -1), (36, 0), (37, 2), (44, 2), (45.5, -16), (51, -14), (53, -2), (61, 1), (69, 0), (76, 0)))
    d.add("drone", drone(held([(1, 10, "A1 E2", 0.6), (37, 8, "A1 E2 A2", 0.7), (69, 8, "A1 E2", 0.6)], t), s, 4), -32, cut=45, hall=0.3)
    choir = [(b, n, tones.split(" ", 1)[1], f) for b, n, tones, f in chords if 37 <= b < 45 or 61 <= b < 73]
    d.add("choir", section(held(choir, t), s, 52, late=0.08), -31.5, cut=180, top=3400, eq=((900, -2, 0.7),), width=1.5, hall=0.9, ride=((37, -3), (45, -3), (61, 0), (69, -4), (73, -8)))

    left = loosen(cells(LEFT, t, PLAN), rng, drop=0.12, grace=0.03, strong=7)
    right = loosen(cells(RIGHT, t, PLAN), rng, drop=0.16, grace=0.02, strong=7)
    left, right = only(left, t, (9, 58), (61, 72)), only(right, t, (13, 28), (33, 58), (61, 68))
    more = [n for b in range(5, 9) for n in phrase(["A3:3 E4:4", "r:3 G4:2 A4:2?", "G3:3 D4:4", "r:3 E4:2 D4:2?"][b - 5], bar(b), 0.45)]
    d.log("santur 1", left + more)
    d.log("santur 2", right)
    d.add("santur 1", santur(left + more, Hand(t, 41, loose=0.005), s), -27, cut=130, eq=((420, -2, 0.8), (3000, -3, 0.7)), side=-0.45, width=0.7, hall=0.14, wood=0.2, echo=0.06,
          ride=((5, -4), (9, 0), (21, -2.5), (36, -2.5), (45, -1.5), (61, 0), (69, -2), (73, -5)))
    d.add("santur 2", santur(right, Hand(t, 42, late=0.004, loose=0.005), s), -29.5, cut=200, eq=((3000, -4, 0.7),), side=0.45, width=0.7, hall=0.16, wood=0.2, echo=0.1,
          ride=((13, -4), (15, 0), (21, -2.5), (36, -2.5), (45, -1.5), (61, 0)))
    low = cells(ROOTS, t, PLAN)
    low = [n._replace(force=n.force * rng.uniform(0.9, 1.1)) for n in low if n.beat >= bar(11)]
    d.log("bass", low)
    d.add("bass", bass(low, Hand(t, 43, late=0.007, loose=0.004), s), -26.5, cut=36, top=480, wood=0.08, width=0.2, ride=((11, -5), (15, 0), (69, 0), (72, -5)))

    water = [n for b, beats, lo, hi, f in ((1, 6, 57, 81, .42), (3, 7, 52, 76, .4), (5, 5, 62, 86, .42), (7, 6, 57, 79, .4), (12, 7, 62, 86, .34), (20, 6, 57, 84, .42), (24, 3, 69, 84, .3), (28, 3, 67, 84, .32),
                                       (36, 6, 57, 84, .42), (37, 7, 53, 81, .45), (39, 7, 55, 79, .42), (41, 7, 57, 84, .45), (43, 7, 50, 81, .45), (44, 6, 57, 86, .5), (48, 3, 69, 86, .3), (52, 3, 67, 84, .34),
                                       (60, 7, 57, 86, .45), (64, 4, 67, 86, .36), (68, 6, 57, 84, .4), (70, 6, 62, 84, .36), (72, 7, 57, 81, .36), (74, 6, 57, 79, .3)) for n in ripple(bar(b) + 7 - beats, beats, lo, hi, 1 / 3, rng, f)]
    water += [n for b, c in ((1, "A2+E3+A3+C4+E4"), (5, "G2+D3+A3+D4"), (37, "F2+C3+A3+C4+E4"), (41, "A2+E3+A3+D4+E4"), (61, "F2+C3+A3+E4+G4"), (69, "A2+E3+A3+C4+E4"), (76, "A2+E3+A3+D4+E4+A4")) for n in phrase(f"{c}:7", bar(b), 0.5)]
    d.log("harp", water)
    d.add("harp", harp(water, Hand(t, 44, loose=0.008), s, roll=0.045), -28, cut=80, eq=((350, -1.5, 0.8), (3200, -3, 0.8)), side=0.2, width=1.4, hall=0.35, echo=0.2)
    drops = [n for b in list(range(1, 21)) + list(range(37, 45)) + list(range(69, 76)) if rng.random() < 0.75 for n in phrase(f"r:{rng.integers(1, 5)} {['D5', 'E5', 'G5', 'A5', 'C5'][int(rng.integers(5))]}:.5 {['A4', 'C5', 'D5'][int(rng.integers(3))]}:1?", bar(b), 0.42)]
    d.log("drops", drops)
    d.add("drops", mallets(drops, Hand(t, 45, loose=0.012), s, wood=6), -34, cut=250, side=-0.3, hall=0.4, echo=0.5)

    first, second = phrase(SONG, bar(21), 0.72, bar=7), only(phrase(RISE, bar(29), 0.76, bar=7), t, (33, 36))
    third = phrase("E4:1 A4:2 A4:2 C5:2 | D5:3/ E5:2 D5:2 | C5:1 D5:2* A4:2 G4:2 | A4:5~ r:2", bar(53), 0.74, bar=7)
    peak = phrase("C5:1 E5:2 E5:2 D5:2 | C5:3 A4:4 | D5:1 E5:2* D5:2 A4:2 | G4:5 r:2 | E4:1 A4:2 A4:2 G4:2 | A4:3 C5:2 E5:2/ | D5:1 C5:2* A4:2 G4:2 | A4:7~", bar(61), 0.82, bar=7)
    last = phrase("r:3 E4:1 A4:3 | G4:3 E4:4 | r:7 | D4:3 E4:2 A3:2 | A3:5 r:2", bar(70), 0.5, bar=7)
    tune = [n for part in (first[:15], first[15:], second, third, peak[:13], peak[13:], last) for n in swell(part, 0.5, 0.35)]
    d.log("reed", tune)
    d.add("reed", solo(tune, Hand(t, 46, late=0.014, loose=0.009), s, "duduk", 69, -4, cents=8, trem=(4.9, 0.2), scoop=0.6), -23.5, cut=170, eq=((2700, -3, 0.8),), side=-0.05, hall=0.36, wood=0.12, echo=0.14)

    over = phrase("r:3 C5:4/ | B4:1? A4:6 | r:2 D5:3/ C5:2 | B4:2? A4:2 G4:3 | r:1 E5:4/ D5:2 | C5:2* A4:5 | G4:2 A4:2 D5:3 | A4:7", bar(37), 0.66, bar=7)
    over += phrase("r:3 E4:4/ | E4:3 G4:4", bar(47), 0.5, bar=7) + phrase("E5:3/ D5:2 C5:2 | A4:3 C5:2 D5:2 | C5:1 A4:2* G4:2 A4:2 | E4:7", bar(57), 0.7, bar=7)
    over += phrase("A4:7 | A4:3 E4:4 | B4:3? A4:4 | D4:7 | C5:7 | A4:3 E4:4 | G4:3 E4:4 | E4:7", bar(61), 0.55, bar=7)
    d.log("voice", over)
    d.add("voice", solo(swell(over, 0.5, 0.3), Hand(t, 47, late=0.02, loose=0.012), s, "ooh", 53, -5, voices=3, trem=(5.2, 0.2), scoop=0.8), -26, cut=200, eq=((2800, -3, 0.8),), side=0.1, width=1.3, hall=0.8, echo=0.15, ride=((37, 1), (44, 1), (46, -3), (52, -3), (57, 1), (60, 1), (61, -2), (69, -2)))
    answers = phrase("r:5 A3:.5 C4:.5 D4:1 | r:7", bar(24), 0.6) + only(phrase(RISE, bar(29), 0.8, shift=-12, bar=7), t, (29, 32)) + phrase("r:5 A3:.5 G3:.5 E3:1", bar(36), 0.6)
    answers += only(phrase(SONG, bar(49), 0.78, shift=-12, bar=7), t, (49, 52)) + phrase("r:5 G3:.5 A3:.5 C4:1", bar(52), 0.6) + phrase("r:4 E4:.5 D4:.5 C4:.5 D4:.5 E4:1", bar(56), 0.66) + phrase("r:5 G4:.5 E4:.5 D4:1", bar(64), 0.62)
    d.log("lute", answers)
    d.add("lute", oud(answers, Hand(t, 48, loose=0.007), s), -25.5, cut=80, eq=((3000, -3, 0.8),), side=0.3, hall=0.16, wood=0.25, echo=0.16)
    percussion(d, t, s, rng)
    return d


def percussion(d, t, s, rng):
    """Clay drum in front, a clay pot, a deep frame drum, gourds and a few cymbals. Fourteen steps to a bar."""
    light = ["O.....n. ..n...", "O.....n. ..n.m.", "O...m.n. ..n..."]
    main = ["O.n.n.O. ..N.m.", "O.nmn.O. ..N...", "O...n.O. m.N.mm", "O.n.nmO. n.N.m.", "O.m.n.O. ..NmO."]
    turns = ["O.n.nmO. NmNmNm", "O.nmn.O. O.NmNN", "O.n.n.mm N.mnNm"]
    clay = bars(light, 13, 20, t, rng, 0.5, ghosts="M", chance=0.08, strong=0.7, soft=0.38) + bars(main, 21, 36, t, rng, 0.5, fills=turns, ghosts="M", chance=0.14, strong=0.78, soft=0.4)
    clay += bars(main, 45, 68, t, rng, 0.5, fills=turns, ghosts="MF", chance=0.2, strong=0.84, soft=0.42) + bars(light, 69, 73, t, rng, 0.5, strong=0.55, soft=0.3)
    clay = pause(clay, t, (20, 5), (60, 0))
    d.add("clay drum", drum(clay, Hand(t, 51, loose=0.005), s, {"O": 0.0, "N": 0.2, "M": -0.15, "F": 0.25}), -24, "beat", cut=60, eq=((1100, -2, 0.8), (3500, -3, 0.8)), wood=0.32, hall=0.06, ride=((13, -4), (17, 0)))
    skins = bars(["D............. ", "D.......k....."], 9, 20, t, rng, 0.5, strong=0.55, soft=0.3) + bars(["D.....D...t...", "D.....D...t.k.", "D.........t..."], 21, 36, t, rng, 0.5, strong=0.62, soft=0.36)
    skins += bars(["D.....D...T.k.", "D...k.D...T...", "D.k...D.k.T.kk"], 45, 68, t, rng, 0.5, strong=0.7, soft=0.36) + bars(["D............. "], 69, 75, t, rng, 0.5, strong=0.45)
    d.add("frame drum", drum(skins, Hand(t, 52, loose=0.005), s, {"D": 0, "T": -0.35, "K": -0.45}), -26, "beat", cut=45, eq=((280, -2, 0.8),), wood=0.25, hall=0.1)
    pots = bars(["..p...... .p..", "....p......p.p", "..p...p......."], 13, 20, t, rng, 0.5, soft=0.4) + bars(["P.....p...p...", "P...p.....p.p.", "P.....p.p....."], 37, 43, t, rng, 0.5, strong=0.55, soft=0.36) + rhythm("P.....ppP.pppp", t.bar(44), 0.5, 0.6, 0.45)
    pots += bars(["....p.......p.", "..p......p....", ".............."], 45, 68, t, rng, 0.5, soft=0.38)
    d.add("pot", drum(pots, Hand(t, 53, loose=0.007), s, {"P": -0.3}), -29, "beat", cut=60, wood=0.2, hall=0.22, echo=0.12)
    seeds = bars(["H.h.h.H.h.H.h.", "H.h.hhH.h.H.h.", "H.h.h.H.hhH.hh"], 21, 36, t, rng, 0.5, strong=0.5, soft=0.3) + bars(["h.....h...h..."], 37, 44, t, rng, 0.5, soft=0.3) + bars(["HhhhhhHhhhHhhh", "H.hhh.HhhhH.hh", "HhhhhhHhh.Hhhh"], 45, 68, t, rng, 0.5, strong=0.52, soft=0.28)
    d.add("gourd", drum(seeds, Hand(t, 54, late=0.004, loose=0.004), s, {"H": 0.6}), -35, "beat", cut=500, top=9000, wood=0.15, ride=((21, -5), (24, 0), (68, 0)))
    metal = bars(["..........j...", "......j......."], 25, 36, t, rng, 0.5, soft=0.45) + bars(["......j...J...", "......j...J.j.", "..j...j...J..."], 53, 68, t, rng, 0.5, strong=0.62, soft=0.36) + [(t.bar(b), "J", 0.4) for b in (37, 41, 69)]
    d.add("cymbals", drum(metal, Hand(t, 55, late=0.006, loose=0.006), s, {"J": -0.6}), -39, "beat", cut=1500, top=9000, wood=0.12, hall=0.15)
    deep = [(t.bar(b), "B", f) for b, f in ((9, 0.4), (13, 0.5), (21, 0.7), (25, 0.5), (29, 0.65), (33, 0.5), (37, 0.5), (41, 0.4), (45, 0.75), (49, 0.55), (53, 0.7), (57, 0.55), (61, 0.85), (65, 0.75), (69, 0.5))] + [(t.bar(b) + 5, "B", 0.42) for b in (20, 36, 44, 52, 60, 64)]
    d.add("deep drum", drum(deep, Hand(t, 56, loose=0.003), s), -29.5, "beat", cut=32, hall=0.25)
    d.add("gong", drum([(t.bar(b), "G", f) for b, f in ((21, 0.4), (37, 0.5), (61, 0.55), (76, 0.35))], Hand(t, 57), s), -37, "beat", cut=50, hall=0.3, width=0.5)
