"""Lighthouse: Alexandria, where Egypt meets Greece. The greeting of `music_nile.py` and the climb of `music_marble.py` are first heard apart, then woven
into each other, then sung in long notes by horns and choir over everything, until only stars are left. 84 beats a minute, 4/4, on D."""
from kit import dice
from music_band import bass, chime, cloud, drone, harp, held, lyre, mallets, oud, section, solo
from music_desk import Desk, Hand, Time, cells, loosen, moved, only, phrase, ripple, steps, swell
from music_drums import bars, drum, pause, rhythm
from music_nile import FIRST, GREETING, SECOND

# The climb of the marble piece, five beats put into four.
CLIMB = "D4:1 G4:1.5 A4:.5 D5:1 | C5:1 A4:1.5 C5:.5 G4:1"
CLIMB_ON = "D4:1 G4:1.5 A4:.5 E5:1 | D5:1* C5:.5 A4:2.5"
CLIMB_END = "E5:1.5* D5:.5 C5:1 D5:1 | C5:1.5 A4:.5 A4:2 | E4:1 G4:1.5 A4:.5 C5:1 | A4:1 G4:3"

HOOK = {  # the lute, 3+3+2 sixteenths
    "D": "D3:.75! A3:.75 G3:.5 A3:.75 C4:.75 A3:.5", "d": "D3:.75! D4:.75 C4:.5 A3:.75 G3:.75 r:.5", "A": "A2:.75! E3:.75 G3:.5 A3:.75 C4:.75 G3:.5", "G": "G2:.75! D3:.75 G3:.5 A3:.75 D4:.75 A3:.5",
    "F": "F2:.75! C3:.75 G3:.5 A3:.75 C4:.75 A3:.5", "C": "C3:.75! G3:.75 A3:.5 G3:.75 D4:.75 C4:.5", "B": "Bb2:.75! F3:.75? A3:.5 A3:.75 D4:.75 A3:.5",
}
SHINE = {  # lyre and mallets, eighths that climb
    "D": "D4! G4 A4 . D5 A4 G4! .", "d": "D4! A4 G4 . A4 D5 . A4", "A": "E4! G4 A4 . C5 A4 E4! .", "G": "D4! G4 A4 . D5 A4 . G4", "F": "C4! G4 A4 . C5 A4 G4! .", "C": "E4! G4 D5 . C5 G4 E4! .", "B": "D4! A4 C5 . D5 A4 . D4",
}
ROOTS = {
    "D": "D2:1.25 r:.25 D2:.5 r:1 A1:.5 C2:.5", "d": "D2:1.75 r:.75 A1:.5 D2:.5/ r:.5", "A": "A1:1.25 r:.25 A1:.5 r:1 E2:.5 G1:.5", "G": "G1:1.25 r:.25 G1:.5 r:1 D2:.5 G1:.5", "F": "F1:1.25 r:.25 F1:.5 r:1 C2:.5 F2:.5/",
    "C": "C2:1.25 r:.25 C2:.5 r:1 G1:.5 C2:.5", "B": "Bb1:1.25 r:.25 Bb1:.5 r:1 F2:.5 C2:.5",
}
WIDE = {"D": "D3 A3 D4 E4", "d": "D3 A3 D4 G4", "A": "A2 E3 G3 C4", "G": "G2 D3 A3 D4", "F": "F2 C3 A3 E4", "C": "C3 G3 D4 E4", "B": "Bb2 F3 A3 D4"}
#        night    river      columns    two shores   lens   the light    stars
PLAN = "DDDDCCdd DdDdDAGdCd GGCCGCFFAG DAGdFCAGDAGd BBCCDd DFACBBFCGAdD DDDDDD"


def make():
    """Puts the whole piece on the desk."""
    t = Time(84, 4, ((1, 0.93), (9, 1), (56, 1), (59, 0.92), (65, 0.75)), (0, 0.012, 0.003, 0.014))
    d = Desk("lighthouse", t, 64, [("night sea", 1), ("river", 9), ("columns", 19), ("two shores", 29), ("lens", 41), ("the light", 47), ("stars", 59)], seed=15, hall=3.8, wood=0.6, echo=0.75)
    d.arc = ((1, -2.5), (9, -1.5), (13, -0.5), (29, 0), (40, 0), (41, -3.5), (46, -3), (47, 1), (57, 1.2), (59, -2), (64, -4))
    d.tune = phrase(FIRST, 0, bar=4) + phrase(f"{CLIMB} | {CLIMB_ON} | {CLIMB_END}", 16, bar=4)
    rng, s, bar, plan = dice(84), d.seconds, t.bar, PLAN.replace(" ", "")

    chords, i = [], 0
    while i < len(plan):
        n = 2 if plan[i:i + 2] in ("DD", "CC", "dd", "BB", "GG", "FF") else 1
        chords.append((i + 1, n, WIDE[plan[i]], 0.8 if i + 1 >= 41 else 0.6))
        i += n
    d.add("pad", cloud(held(chords, t), s, 8, open_to=1500, closed=330, rise=1.4, fall=2.6, apart=10), -29.5, cut=110, eq=((300, -2.5, 0.8),), hall=0.4,
          ride=((1, 1), (8, 0), (10, -20), (17, -14), (19, -6), (29, -2), (40, -2), (41, 2), (46, 2), (47, 0), (64, 1)))
    d.add("drone", drone(held([(1, 12, "D2 A2", 0.7), (41, 6, "D2 A2", 0.6), (59, 6, "D2 A2", 0.7)], t), s, 9), -32, cut=45, hall=0.3)
    sung = [(b, n, tones.split(" ", 1)[1], f) for b, n, tones, f in chords if 33 <= b]
    d.add("choir", section(held(sung, t), s, 52, late=0.06), -30, cut=170, top=3600, eq=((900, -2, 0.7),), width=1.5, hall=1.0, ride=((33, -7), (40, -5), (41, 0), (46, 0), (47, 1), (57, 1), (59, -3), (64, -5)))
    d.add("strings", section(held([c for c in sung if 47 <= c[0] < 59], t), s, 48, strength=0.55), -30, cut=160, top=3400, eq=((2300, -3, 0.8),), width=1.5, hall=0.6)

    hook = only(loosen(cells(HOOK, t, PLAN), rng, drop=0.1, grace=0.07), t, (9, 18), (29, 40), (47, 58))
    replies = phrase("r:2 A3:.25 C4:.25 D4:1 C4:.25 A3:.25", bar(12), 0.62) + phrase("r:1 D4:.5* C4:.25 A3:.25 G3:.5 A3:.5 C4:1 | A3:.5 G3:.5 E3:.5 G3:.5 D3:2~", bar(17), 0.66, bar=4)
    hook = [n for n in hook if not bar(17) <= n.beat < bar(19)] + replies
    d.log("oud", hook)
    d.add("oud", oud(hook, Hand(t, 101, late=0.004, loose=0.006), s), -26.5, cut=75, eq=((250, -2.5, 0.9), (3000, -4, 0.8)), side=-0.28, width=0.8, hall=0.13, wood=0.22, echo=0.07, ride=((9, 0), (18, 0), (29, -2), (40, -2), (47, -2)))
    low = only([n._replace(force=n.force * rng.uniform(0.9, 1.1)) for n in cells(ROOTS, t, PLAN)], t, (13, 40), (47, 59))
    d.log("bass", low)
    d.add("bass", bass(low, Hand(t, 102, late=0.007, loose=0.004), s), -26.5, cut=36, top=520, wood=0.08, width=0.2, ride=((13, -2), (17, 0)))

    shine = [n for i, c in enumerate(plan) for n in steps(SHINE[c], bar(i + 1), 0.5, 0.5, 0.5)]
    wooden = only(loosen(shine, rng, drop=0.15, grace=0, strong=2), t, (19, 32), (37, 40), (49, 58))
    d.log("mallets", wooden)
    d.add("mallets", mallets(wooden, Hand(t, 103, loose=0.005), s, wood=2), -28.5, cut=150, top=6000, side=0.4, width=0.8, hall=0.18, wood=0.25, echo=0.1, ride=((19, 0), (22, 0), (23, -2), (40, -2), (47, -1)))
    strings = phrase(CLIMB, bar(5), 0.5, bar=4) + [n for b, c in ((1, "D2+A2+D3+A3+E4"), (3, "D3+A3+D4+E4"), (7, "D2+A2+D3+G3+A3"), (41, "Bb1+F2+D3+A3+D4"), (43, "C2+G2+D3+E3+G4"), (45, "D2+A2+D3+A3+D4+G4")) for n in phrase(f"{c}:4", bar(b), 0.5)]
    strings += phrase("G2+D3:1 G3:.5 A3:.5 D4:1 G4:1 | r:1 A3:.5 D4:.5 G4:.5 A4:.5 D5:1", bar(19), 0.58, bar=4) + phrase("r:2.5 D5:.5 C5:.5 G4:.5", bar(22), 0.55) + phrase("r:2.5 C4:.25 D4:.25 E4:.5 G4:.5", bar(26), 0.55)
    strings += phrase(f"{CLIMB} | {CLIMB_ON}", bar(33), 0.6, bar=4) + only(loosen(moved(shine, force=0.95), rng, drop=0.25, grace=0, strong=2), t, (47, 48), (51, 56))
    strings += phrase("D3+A3+D4+E4:4 | r:1 D4:1 G4:1.5 A4:.5 | D5:4 | G3+D4+A4:4 | r:4 | D2+A2+D3+A3+D4+A4:4", bar(59), 0.45, bar=4)
    d.log("lyre", strings)
    d.add("lyre", lyre(strings, Hand(t, 104, loose=0.007), s, roll=0.04), -27, cut=80, eq=((350, -1.5, 0.8), (3200, -3, 0.8)), side=0.22, hall=0.24, wood=0.16, echo=0.14)
    waves = [n for b, lo, hi, f in ((8, 57, 86, .36), (18, 55, 84, .34), (28, 57, 86, .38), (40, 57, 88, .4), (42, 58, 82, .36), (44, 60, 84, .38), (46, 57, 91, .48), (50, 64, 88, .32), (54, 64, 88, .32), (58, 57, 91, .45), (60, 62, 86, .3), (62, 64, 93, .28)) for n in ripple(bar(b) + 1, 3, lo, hi, 0.25, rng, f)]
    d.log("harp", waves)
    d.add("harp", harp(waves, Hand(t, 105, loose=0.008), s), -30, cut=100, eq=((3200, -3, 0.8),), side=-0.2, width=1.4, hall=0.45, echo=0.2)

    far = phrase(GREETING, bar(3), 0.55, bar=4) + phrase("A4:1.5* G4:.5 A4:2 | r:4", bar(7), 0.45, bar=4)
    river = phrase("A4:2 G4:.5 A4:.5 C5:1 | A4:1.5* G4:.5 E4:2 | r:.5 D4:.5 E4:.5 G4:.5 A4:1/ G4:.5% E4:.5 | D4:3 r:1", bar(13), 0.7, bar=4)
    over = phrase(SECOND, bar(33), 0.72, bar=4)
    descant = phrase("r:2 A4:.5 C5:.5 D5:1/ | D5:1.5* C5:.5 A4:2 | r:4 | r:2 G4:.5 A4:.5 E5:1/ | D5:1.5* C5:.5 A4:2", bar(48), 0.62, bar=4) + phrase("r:1 E5:1.5* D5:.5 A4:1 | C5:1 A4:1 G4:2 | r:4 | D5:3.5~ r:.5", bar(54), 0.64, bar=4)
    ney = [n for part in (far[:7], far[7:], river[:7], river[7:], over[:7], over[7:], descant[:5], descant[5:10], descant[10:]) for n in swell(part, 0.4, 0.35)]
    d.log("ney", ney)
    d.add("ney", solo(ney, Hand(t, 106, late=0.012, loose=0.01), s, "ney", 77, -4), -24.5, cut=190, eq=((2600, -2, 0.8), (6000, -3, 0.7)), side=0.05, hall=0.45, wood=0.08, echo=0.16, ride=((1, -4), (8, -4), (12, 0), (40, 0), (47, -1.5)))

    climb = phrase(f"{CLIMB} | {CLIMB_ON}", bar(21), 0.68, bar=4) + phrase(CLIMB_END, bar(25), 0.7, bar=4) + phrase(f"{CLIMB} | {CLIMB_ON}", bar(29), 0.66, bar=4) + phrase(f"{CLIMB} | {CLIMB_ON}", bar(37), 0.7, bar=4)
    d.log("flute", climb)
    d.add("flute", solo([n for k in range(0, len(climb), 7) for n in swell(climb[k:k + 7], 0.6, 0.25)], Hand(t, 107, late=0.01, loose=0.008), s, "flute", 73, -4, cents=-4, trem=(5.3, 0.13), scoop=0.35), -25, cut=200, eq=((2600, -2.5, 0.8),), side=0.2, hall=0.34, wood=0.12, echo=0.1)
    under = phrase(FIRST, bar(29), 0.66, shift=-12, bar=4) + phrase("A3:2 G3:.5 A3:.5 C4:1 | A3:1.5* G3:.5 E3:2 | r:.5 D3:.5 E3:.5 G3:.5 A3:1/ C4:.5 D4:.5 | D4:3.5~ r:.5", bar(37), 0.7, bar=4)
    lens = phrase("r:1 D4:2 A4:1/ | C5:2 A4:2 | G4:1.5 A4:.5 E4:2 | r:1 G4:1.5* E4:.5 D4:1 | E4:2 A4:2/ | A4:4~", bar(41), 0.6, bar=4)
    d.log("duduk", under)
    d.add("duduk", solo([n for part in (under[:7], under[7:14], under[14:21], under[21:]) for n in swell(part, 0.4, 0.35)], Hand(t, 108, late=0.014, loose=0.01), s, "duduk", 69, -4, cents=8, trem=(4.7, 0.2), scoop=0.6), -25, cut=110, eq=((2800, -3, 0.8),),
          side=-0.18, hall=0.4, wood=0.1, echo=0.1)
    d.log("voice", lens)
    d.add("voice", solo(swell(lens[:7], 0.5, 0.3) + swell(lens[7:], 0.5, 0.3), Hand(t, 109, late=0.02, loose=0.012), s, "ooh", 53, -5, voices=3, trem=(5.1, 0.19), scoop=0.7, glide=0.09), -26, cut=190, hall=0.8, echo=0.16, width=1.2)

    long = "A3:4 | G3:1 A3:1 C4:2 | A3:3 G3:1 | E3:4 | A3:4 | G3:1 A3:1 D4:2/ | C4:3 A3:1 | G3:4 | r:.5 D3:1 E3:1 G3:1.5 | A3:2 G3:1 E3:1 | D3:4 | D3:3 r:1"
    grand = phrase(long, bar(47), 0.75, bar=4)
    d.log("horns", grand)
    horns = [n for part in (grand[:4], grand[4:7], grand[7:11], grand[11:14], grand[14:]) for n in swell(part, 0.5, 0.3)]
    d.add("horns", solo(horns, Hand(t, 110, late=0.01, loose=0.006), s, "ooh", 60, 4, voices=2, trem=(4.5, 0.06), scoop=0.2, glide=0.06), -25, cut=100, top=4000, eq=((350, -1.5, 0.8),), side=-0.05, width=1.2, hall=0.75, wood=0.06)
    d.add("low brass", section(held([(b, n, x, 0.8) for b, n, x in ((47, 2, "D3 A3"), (49, 1, "A2 E3"), (50, 1, "C3 G3"), (51, 2, "Bb2 F3"), (53, 1, "F2 C3"), (54, 1, "C3 G3"), (55, 1, "G2 D3"), (56, 1, "A2 E3"), (57, 2, "D3 A3"))], t), s, 57, strength=0.5, late=0.03), -32, cut=70, top=1500, hall=0.7)

    beacon = [(float(t.at(bar(b) + x)) + k * 0.05, p, f, 1.0) for b in list(range(1, 9, 2)) + [13, 17, 19, 23, 29, 33, 41, 43, 45, 47, 51, 55, 59, 61, 63] for x, f in ((0, 0.42), (2.5, 0.22)) for k, p in enumerate((74, 81, 86) if b not in (5, 19, 23, 43) else (72, 79, 86))]
    stars = moved(phrase("A5:2 G5:.5 A5:.5 C6:1 | A5:1.5 G5:.5 E5:2 | r:4 | D5:1 G5:1.5 A5:.5 D6:1", bar(60), 0.4, bar=4))
    d.log("stars", stars)
    beacon += [(float(t.at(n.beat)), n.pitch, n.force, 1.0) for n in stars] + [(float(t.at(bar(b) + x)), p, f, 1.0) for b, x, p, f in ((42, 1.5, 93, .3), (44, 3, 91, .3), (46, 1, 88, .3), (62, 1, 93, .25), (62, 3, 88, .25), (64, 1, 91, .25), (64, 2.5, 93, .22))]
    d.add("beacon", chime(beacon, s, ring=4.5), -34, hall=0.8, echo=0.4, ride=((1, 1), (8, 0), (9, -4), (40, -4), (41, 1), (46, 1), (47, -3), (58, -2), (59, 2)))
    percussion(d, t, s, rng)
    return d


def percussion(d, t, s, rng):
    """The river's frame drum and clay drum, the claps and tambourine of the marble dance, and great drums far behind them."""
    river = ["D..k..T. D..kT.k.", "D..k..T. ..D.T.kk", "D.kk..T. D..kT.t.", "D..k.kT. D.k.T.k."]
    full = ["D..kD.T. D.kkT.kk", "D.kkD.Tk ..D.T.kk", "D..kD.T. DkkkT.S.", "DkkkD.T. D.k.T.Tk"]
    turns = ["D..kD.T. T.kkTkTk", "D..kT.kk S.kkS.Tk", "D.D.T.kk TkkkTkkk"]
    skins = bars(river, 9, 18, t, rng, fills=turns[:1], every=10, ghosts="KF", chance=0.12, strong=0.72) + bars(river, 19, 28, t, rng, fills=turns[:2], every=5, ghosts="KF", chance=0.15, strong=0.72)
    skins += bars(full, 29, 40, t, rng, fills=turns, ghosts="KF", chance=0.22, strong=0.84) + rhythm("........ ....k.kk k.kkkkTk", t.bar(46) - 2, strong=0.7, soft=0.4)
    skins += bars(full, 47, 57, t, rng, fills=turns, ghosts="KF", chance=0.24, strong=0.9, soft=0.45) + rhythm("D..k..T. D.......", t.bar(58), strong=0.6)
    skins = pause(skins, t, (18, 2.5), (40, 3))
    d.add("frame drum", drum(skins, Hand(t, 111, loose=0.005), s, {"D": -0.05, "T": 0.12, "K": -0.2, "S": 0.1, "F": 0.25}), -24, "beat", cut=46, eq=((280, -2, 0.8), (3500, -2, 0.8)), wood=0.3, hall=0.07)
    talk = ["....n.mm ..n...m.", "..m...n. ..mmn.m.", "O...n.mm ..O.n.m.", "..nm..n. m...nmn."]
    clay = bars(talk, 14, 18, t, rng, ghosts="M", chance=0.1, strong=0.6) + bars(talk, 29, 40, t, rng, fills=["O...n.mm N.mnNmnm"], ghosts="M", chance=0.16) + bars(talk, 47, 57, t, rng, fills=["O...n.mm N.mnNmnm", "..n.m.n. O.OnN..."], ghosts="M", chance=0.2)
    d.add("clay drum", drum(clay, Hand(t, 112, late=0.003, loose=0.005), s, {"O": 0.05, "N": 0.42, "M": 0.32}), -27.5, "beat", cut=70, eq=((1200, -2, 0.8), (3500, -3, 0.8)), wood=0.35, hall=0.08)
    seeds = bars(["h...H... h...H..."], 11, 18, t, rng, soft=0.32, strong=0.5) + bars(["h.hhH.hh h.hhH.hh", "h.h.H.hh hhh.H.hh"], 19, 40, t, rng, soft=0.28, strong=0.52) + bars(["hhhhHhhh hhhhHhhh", "hhh.Hhhh h.hhHhhh"], 47, 57, t, rng, soft=0.28, strong=0.55)
    d.add("gourd", drum(seeds, Hand(t, 113, late=0.005, loose=0.004), s, {"H": 0.55}), -35, "beat", cut=500, top=9000, wood=0.18, ride=((11, -4), (15, 0), (57, 0)))
    ring = bars(["....j... ....J...", "....j... ..j.J..."], 19, 28, t, rng, strong=0.55, soft=0.4) + bars(["....J... ....J.j.", "..j.J... ..j.J..."], 33, 40, t, rng, strong=0.6, soft=0.35) + bars(["..j.J.j. ..j.J.j.", "....J.j. ..j.J.jj"], 47, 57, t, rng, strong=0.65, soft=0.35)
    d.add("tambourine", drum(ring, Hand(t, 114, late=0.005, loose=0.005), s, {"J": -0.5}), -36.5, "beat", cut=1500, top=9500, wood=0.2, hall=0.12)
    bronze = [(t.bar(b) + 3, "R", 0.5) for b in range(9, 19)] + [(t.bar(b) + 1, "R", 0.4) for b in range(29, 41, 2)] + [(t.bar(b), "R", 0.35) for b in (41, 43, 45, 59, 61)]
    d.add("sistrum", drum(bronze, Hand(t, 115, late=0.01, loose=0.008), s, {"R": 0.6}), -38, "beat", cut=1500, top=8500, wood=0.15, hall=0.25)
    hands = bars(["C..... C..... C...".replace(" ", "")], 21, 28, t, rng, strong=0.6) + bars(["........ ....C...", "........ ..c.C..."], 33, 40, t, rng, strong=0.7, soft=0.45) + bars(["....C... ....C...", "....C... ..c.C..."], 51, 57, t, rng, strong=0.72, soft=0.45)
    d.add("claps", drum(hands, Hand(t, 116, late=0.008, loose=0.005), s), -31.5, "beat", cut=350, top=4800, eq=((2600, -3, 0.8),), wood=0.45, hall=0.2)
    deep = [(t.bar(b), "B", f) for b, f in ((5, 0.35), (9, 0.6), (13, 0.55), (19, 0.6), (23, 0.5), (29, 0.8), (33, 0.7), (37, 0.75), (41, 0.6), (43, 0.4), (45, 0.45), (59, 0.6), (61, 0.35), (64, 0.35))]
    deep += [(t.bar(b) + x, "B", f) for b in range(47, 58) for x, f in ((0, 0.85), (1.5, 0.5), (2.5, 0.6)) if x == 0 or (b % 2 == 0)] + [(t.bar(b) + 3.5, "B", 0.45) for b in (28, 32, 36, 40)] + [(t.bar(46) + x, "B", f) for x, f in ((2, 0.4), (3, 0.5), (3.5, 0.6))]
    d.add("great drums", drum(deep, Hand(t, 117, loose=0.004), s), -27, "beat", cut=32, hall=0.32, wood=0.08)
    d.add("gong", drum([(t.bar(b), "G", f) for b, f in ((1, 0.4), (9, 0.4), (29, 0.55), (41, 0.5), (47, 0.7), (59, 0.6))], Hand(t, 118), s), -35, "beat", cut=50, hall=0.35, width=0.5)
