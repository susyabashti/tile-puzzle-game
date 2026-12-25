"""The reward of the game: what is heard when runes of one kind meet. Each kind has a voice of its own, each voice knows several little figures,
and every step of a chain is higher and bigger. See CATALOGUE.md.

`python3 matches.py` makes them all, `python3 matches.py sun moon` only those named.
A file holds the takes of all eleven steps, one step after the other, and its sheet says how many belong to each.
"""
from runes import *

TAKES = (6, 5, 4, 3, 3, 2, 2, 2, 2, 2, 2)  # the first steps are heard hundreds of times
TUBULAR, KALIMBA = 14, 108


def match_level(step):
    """How loud a match is, in LUFS: -17.5 at first, and a fifth of a decibel more with every step up to the eighth."""
    return -17.5 + 0.2 * min(step, 8)


def struck(kind, p, seconds, nth=0, top=127):
    """A recorded stroke, or the same an octave lower where the instrument ends."""
    return recorded(kind, p if p <= top else p - 12, nth, seconds)


def whistle(p, seconds, rng, depth=0.003, speed=5.6):
    """A tone that breathes and sways, a little apart on both sides. Stereo."""
    t = clock(seconds)
    out = np.zeros((len(t), 2))
    for side, off in ((-0.8, -0.8), (0.8, 0.8)):
        turn = 2 * np.pi * np.cumsum((hz(p) + off) * (1 + depth * np.sin(2 * np.pi * speed * t + side + rng.uniform(0, 1)) * np.minimum(1, t / 0.15))) / RATE
        out += pan(np.sin(turn) + 0.22 * np.sin(2 * turn) + 0.07 * np.sin(3 * turn), side)
    return out


# ---- the six voices ----
# A voice plays one note: `p` is its pitch, `s` how long it may ring, `last` whether it is the tone of the match. It answers with layers of a stack.

def sun(p, s, rng, last, side, up, nth):
    """Gold and brass: a hammered string, a trumpet and a thin gold bell in one stroke."""
    trumpet = struck("trumpet", p, min(s, 0.75 if last else 0.22), 0, 86)
    trumpet = shaped(low(trumpet, 6500, 1), (0, 0), (0.12, -1), (0.3, -8), (0.75, -34)) if last else shaped(trumpet, (0, 0), (0.1, -3), (0.22, -24))
    return [(hall.turned(trumpet, 0.5 * side), -21.5 if last else -24, 0), (santur(hz(p), min(s, 1.1), 0.9 if last else 0.5, rng, 1.2 - 0.4 * up), -21.5, 0, side),
            (ting(hz(p + 12 if p < 86 else p), min(s, 0.8), 0.55, rng, 1.2), -22 - 2 * up, 0, -side)]


def eye(p, s, rng, last, side, up, nth):
    """Water and glass: a drop closes over the tone, and a glass goes on singing it."""
    q = p + 12 if p < 76 else p
    out = [(bubble(hz(q), rng.uniform(0.3, 0.45), 0.34 if last else 0.2, min(s, 0.5), 0.022), -20.5, 0, side), (glass(hz(p), min(s, 1.2), 1.2 if last else 0.5, rng, 1.3 - 0.7 * up, 0.0007), -22, 0, -side),
           (struck("marimba", p, min(s, 0.6), nth, 93), -25, 0)]
    if last:
        out += [(shaped(whistle(p + 12 if p < 80 else p, s, rng, 0.004), (0, -20), (0.04, -4), (0.14, 0), (0.45, -9), (s, -40)), -23, 0),
                (bubble(hz(p), 0.25, 0.4, min(s, 0.6), 0.03), -22.5, 0, 0)]
    return out


def scarab(p, s, rng, last, side, up, nth):
    """Polished wood and beetle shell: a marimba, a thumb piano and a tiny rattle of plates."""
    k = 5
    plates = snaps(0.05, np.sort(rng.uniform(0, 0.012, k)), rng.choice((1760, 2349, 4699, 5274, 7040), k) * rng.uniform(0.99, 1.01, k), rng.uniform(0.3, 1, k), rng, 9)
    return [(hall.turned(struck("marimba", p, min(s, 0.9), nth, 96), 0.6 * side), -19.5, 0), (thumbs(p)[:count(min(s, 0.8))], -22.5, 0, side),
            (struck("marimba", p + 12, min(s, 0.6), 0, 96), -24, 0.002), (plates, -27, 0, -side), (ting(hz(p + 12 if p < 86 else p), min(s, 0.7), 0.4 if last else 0.2, rng, 0.8), -23.5 - 2 * up, 0, -side)]


def ankh(p, s, rng, last, side, up, nth):
    """Bronze: a bowl that beats, a temple bell and a voice inside."""
    beat = 1 + 0.28 * np.sin(2 * np.pi * rng.uniform(5.5, 7) * clock(min(s, 1.6)) + rng.uniform(0, 6))
    metal = bowl(hz(p), min(s, 1.6), 1.6 if last else 0.7, rng, 2.2 - 1.2 * up, 0.0005)
    out = [(metal * beat, -21, 0, 0.35 * side), (metal * (2 - beat), -21, 0.002, -0.35 * side), (chimes(p)[:count(min(s, 1.4))], -22 if last else -24, 0, -0.5 * side)]
    if last:
        out += [(ting(hz(p + 24 if p < 76 else p + 12), min(s, 1), 0.9, rng, 1.0), -23 - 2 * up, 0, 0.4), (bowl(hz(p - 12), min(s, 1.6), 1.5, rng, 1.6, 0.001), -24, 0, 0),
                (breathed(OOH, (p - 12 if p > 74 else p,), s, (0, -20), (0.05, -3), (0.16, 0), (0.45, -8), (s, -42)), -24.5, 0)]
    return out


def lotus(p, s, rng, last, side, up, nth):
    """A harp, with plucked strings beside it, and a flute that takes the tone over."""
    out = [(hall.turned(struck("harp", p, s, nth), 0.7 * side), -19.5, 0), (santur(hz(p), min(s, 0.8), 0.7, rng, 0.8), -25, 0, -side), (ting(hz(p + 12 if p < 86 else p), min(s, 0.7), 0.5, rng, 0.6), -24 - 2 * up, 0.003, -side)]
    if last:
        flute = struck("flute", p, min(s, 1.0), 0, 93)
        out += [(hall.turned(shaped(flute, (0, -6), (0.06, 0), (0.3, -4), (0.7, -16), (1.0, -36)), -0.3 * side), -22, 0), (struck("harp", p - 12, s, nth), -24, 0.004)]
    return out


def moon(p, s, rng, last, side, up, nth):
    """Cold glass: a celesta, a tone that stands still and shivers, and frost."""
    q = p + 12 if p < 80 else p
    out = [(low(cold(q)[:count(min(s, 1.2))], 7500, 1), -22, 0, 0.6 * side), (ting(hz(q), min(s, 1.0), 0.8 if last else 0.4, rng, 1.5), -21, 0, -0.6 * side), (glass(hz(p), min(s, 1.3), 1.3 if last else 0.5, rng, 1.6 - 0.8 * up, 0.0006), -23, 0, side)]
    if last:
        out += [(shaped(whistle(q, s, rng, 0.0015, 7), (0, -14), (0.02, -2), (0.1, 0), (0.45, -11), (s, -42)), -23.5, 0),
                (breathed(OOH, (p if p < 78 else p - 12, p + 7 if p < 72 else p), s, (0, -22), (0.07, -3), (0.2, 0), (0.5, -7), (s, -40)), -25.5, 0)]
    return out


@lru_cache(maxsize=None)
def cold(p):
    return stroke(CELESTA, p, 100)


@lru_cache(maxsize=None)
def chimes(p):
    return low(stroke(TUBULAR, p if p < 80 else p - 12, 100, 1.6), 8000, 1)


@lru_cache(maxsize=None)
def thumbs(p):
    return stroke(KALIMBA, p if p <= 86 else p - 12, 104)


# ---- the figures ----
# How a voice runs up to the tone while the stone still holds, and how it answers when the stone has burst: steps on the ladder of five tones, with 0 for the tone itself.
# An answer is (when, step, how loud): beats of 0.095 s after the tone. The tone is always the longest and the loudest note.

FIGURES = {
    "sun": [((-3, -1, 0), ((1, 0, -7), (2, 0, -5), (3, 3, -3))), ((0, 0, 0), ((2, 2, -5), (3, 3, -3))), ((-5, -3, -1, 0), ((2, 5, -4),)), ((-2, 0), ((1, 1, -6), (2, 2, -5), (3, 5, -3))),
            ((-5, 0), ((1.5, -2, -6), (3, 3, -4))), ((2, 1, 0), ((1, 1, -6), (2, 2, -5), (3, 3, -4), (4, 5, -4)))],
    "eye": [((4, 2, 0), ((1.4, 3, -4), (2.6, 5, -5), (3.6, 3, -8))), ((-3, 0), ((1, 2, -5), (2.2, 4, -5), (3.8, 2, -8))), ((3, 5, 0), ((1.6, 5, -4), (3.2, 5, -8), (4.8, 5, -12))), ((5, 3, 2, 0), ((2, 1, -5), (3.2, 3, -5))),
            ((-2, 1, 0), ((1.2, 5, -5), (2.0, 4, -6), (2.8, 3, -7), (3.6, 2, -8))), ((0,), ((0.9, 2, -4), (1.9, 3, -5), (3.0, 5, -6), (4.2, 7, -8)))],
    "scarab": [((-1, 0, -1, 0), ((1, 1, -5), (1.5, 0, -7), (2, 1, -6), (2.5, 3, -4))), ((-4, -3, -2, -1, 0), ((1, 2, -5), (2, 4, -5))), ((0, -2, 0), ((0.75, -2, -6), (1.5, 0, -5), (2.25, 2, -5), (3, 5, -5))),
               ((-3, -1, -2, 0), ((1, 3, -5), (1.5, 2, -6), (2, 1, -6), (2.5, 2, -6), (3, 3, -5))), ((2, 0, 1, 0), ((0.8, -1, -6), (1.6, 0, -6), (2.4, 2, -5), (2.9, 3, -5))),
               ((-5, 0), ((0.7, 0, -7), (1.4, 0, -7), (2.1, 2, -6), (2.8, 2, -7), (3.5, 5, -5)))],
    "ankh": [((-5, 0), ((3, -5, -3),)), ((-2, 0), ((2.8, 3, -4),)), ((-3, -2, 0), ((3.2, 0, -4), (4.6, 0, -9))), ((0,), ((1.6, 2, -5), (3.2, 5, -5))), ((-5, -2, 0), ((3, 2, -5), (4.4, 0, -6))), ((3, 0), ((2.6, -2, -4), (4, 0, -6)))],
    "lotus": [((-6, -4, -2, 0), ((1, 2, -4), (2, 4, -5), (3, 6, -6))), ((-3, -1, 0), ((1, 3, -4), (2, 2, -5), (3, 5, -5), (4, 3, -8))), ((-5, -3, 0), ((1.5, 5, -4), (2.4, 3, -5), (3.3, 2, -6), (4.2, 0, -6))),
              ((-2, -1, 1, 0), ((1.3, 2, -5), (2.6, 3, -5), (3.9, 5, -6))), ((5, 3, 2, 0), ((1, 3, -5), (1.8, 5, -4), (3.2, 7, -7))), ((-5, 0), ((0.8, 1, -6), (1.6, 3, -5), (2.4, 1, -6), (3.2, 5, -5)))],
    "moon": [((5, 0), ((2, 3, -4), (3.5, 5, -6))), ((0,), ((1.2, 5, -4), (2.4, 3, -5), (3.6, 7, -8))), ((2, 0), ((1.8, 2, -4), (3.6, 4, -6))), ((-5, 0), ((1, 5, -5), (2, 4, -6), (3, 2, -6), (4, 0, -7))),
             ((3, 4, 0), ((2.2, 6, -5), (3.4, 5, -6))), ((-2, 0), ((1.5, 1, -5), (2.5, 5, -5), (4, 5, -9)))],
}
VOICES = {"sun": sun, "eye": eye, "scarab": scarab, "ankh": ankh, "lotus": lotus, "moon": moon}


# ---- what each kind brings along ----

def company(kind, s, rng, up, pitch, side):
    """Whatever is not a note: fire, water, wings, a heartbeat, petals or frost, and the sparks that scatter. Layers of a stack."""
    kin = [q for q in LADDER if q >= 86 and (q - pitch) % 12 in (0, 5, 7)]
    tones = HIGH + 2 * [q for q in kin if q <= 98 or q >= 108] + 3 * [q for q in HIGH if (q - pitch) % 12 == 0]
    thick = line(s - 0.06, (0, 40 + 30 * up), (0.25, 34 + 34 * up), (0.5, 14 + 26 * up), (s * 0.75, 4 + 9 * up), (s - 0.06, 0))

    def sparks(rate, pitches, length, loud, sides=1.0):
        return shaped(motes(s - 0.06, rng, thick * rate, pitches, sides, length), (0, -5), (0.1, 0), (s * 0.45, 0), (s, -14)), loud + 0.5 * up, 0.06

    if kind == "sun":
        trembling = flutter(s, rng, 26, 0.5)[:, None]
        flame = shaped(gust(s, rng, 0.7, (0, 420), (0.1, 1900), (0.3, 1200), (s, 400)) * trembling, (0, -14), (0.09, 0), (0.22, -4), (0.5, -20), (s, -46))
        gold = shaped(embers(s, rng, line(s, (0, 300), (0.12, 520), (0.5, 90), (s, 0)), line(s, (0, 2100), (s, 1400))), (0, -6), (0.1, 0), (s, -20))
        return [(flame, -26, 0), (gold, -28, 0.02), sparks(1, tones, 0.34, -17)]
    if kind == "eye":
        drops = np.zeros((count(s), 2))
        for at in 0.1 + (s * 0.6) * np.sort(rng.beta(1.2, 2.2, 16 + int(14 * up))):
            put(drops, pan(bubble(hz(rng.choice(tones)) * rng.uniform(0.99, 1.01), 0.3, 0.09, 0.14, 0.012), rng.uniform(-1, 1)), at, rng.uniform(0.3, 1))
        splash = shaped(gust(0.35, rng, 0.6, (0, 1300), (0.09, 6200), (0.35, 5000)), (0, -8), (0.09, 0), (0.14, -5), (0.35, -44))
        return [(drops, -20, 0), (splash, -26.5, 0), sparks(0.5, tones, 0.4, -20)]
    if kind == "scarab":
        wings, at, speed = np.zeros((count(s), 2)), 0.03, rng.uniform(26, 32)
        while at < min(s - 0.1, 0.7 + 0.3 * up):
            u, n = at / (0.8 + 0.3 * up), count(0.024)
            puff = (band(noise(0.024, rng), 900, 2300) + 0.9 * band(noise(0.024, rng), 4800, 8500)) * np.sin(np.linspace(0, np.pi, n)) ** 2
            put(wings, pan(puff, np.clip(side * (2 * u - 1) + rng.normal(0, 0.15), -1, 1)), at, max(0.0, 1 - u) ** 0.8 * rng.uniform(0.7, 1.2) * min(1, at / 0.09))
            at += rng.normal(1, 0.08) / (speed * (1 + 0.6 * u))
        return [(wings, -23.5, 0), (knock(rng.uniform(560, 680), 0.1, rng, 0.05, 0.0005), -28, 0), sparks(1.1, tones, 0.2, -18.5)]
    if kind == "ankh":
        late = 0.31 + rng.uniform(-0.01, 0.02)
        first, second = (drive(thump(0.35, 150, 72 + 8 * k, 0.025, 0.24, 0.003), 2.2) + 0.5 * skin(118 + 14 * k, 0.35, 0.16, rng, 0.3, 0.003) for k in (0, 1))
        return [(first, -27, 0, 0), (second, -28, late, 0), (gong(hz(50), s, 1.3, rng, 0.08, 1800, 40), -28, 0.09, 0), sparks(0.55, [q for q in tones if q < 100], 0.55, -19.5)]
    if kind == "lotus":
        petals = rng.integers(12, 17)
        fall = snaps(s, np.sort(0.08 + rng.beta(1.1, 2.2, petals) * s * 0.6), rng.uniform(1200, 2400, petals), rng.uniform(0.3, 1, petals), rng, 3, rng.uniform(-1, 1, petals))
        breath = shaped(gust(s, rng, 0.25, (0, 880), (0.12, 1760), (s, 1175)) * flutter(s, rng, 11, 0.25)[:, None], (0, -14), (0.1, 0), (0.45, -16), (s, -44))
        return [(fall, -28, 0), (breath, -26, 0), sparks(0.7, tones, 0.42, -19)]
    freezing = 0.06 + np.sort(rng.beta(1, 2.2, 30)) * s * 0.55
    frost = snaps(s, freezing, hz(rng.choice((110, 112, 115, 117), 30)) * rng.uniform(0.98, 1.02, 30), rng.uniform(0.3, 1, 30), rng, 26, np.clip(rng.normal(0, 0.3, 30) + np.linspace(-1, 1, 30) * side, -1, 1))
    return [(frost, -27, 0), sparks(0.75, [q for q in tones if q > 86], 0.6, -18.5)]


SHELF = {"sun": 8.5, "eye": 9.0, "scarab": 8.0, "ankh": 9.0, "lotus": 10.5, "moon": 7.5}  # how much light each voice needs to stand beside the stone


def match(kind, step, take):
    """Runes of one kind meet. The voice of that kind runs up to the tone of the step in a tenth of a second, just before the stone gives way, and answers with
    a little figure of its own once the stone has burst, while air and light open to both sides over a warm push. Each step of the chain is higher, wider and
    brings somebody new: voices from the third match on, a deep drum from the fourth, bronze, horns and a rising sweep from the sixth, a cymbal and a whole
    choir from the ninth."""
    pitch, up = FIVE[step], step / 10
    rng = dice(5000 + 100 * list(VOICES).index(kind) + 1000 * step + take)
    home, s, side = LADDER.index(pitch), 1.1 + 0.65 * up, -1 if take % 2 else 1
    run, answer = FIGURES[kind][(take + step) % 6]
    if step >= 3 and len(run) < 4:  # the higher, the longer the run
        run = tuple(k + run[0] for k in ((-2, -1) if run[0] <= 0 else (2, 1)))[:4 - len(run)] + run
    over, beat = rng.uniform(0.092, 0.108) + 0.012 * min(step, 5) / 5, 0.095 * rng.uniform(0.94, 1.08)
    if len(run) == 1:
        over = 0.03
    layers = []

    def sing(k, at, soft, last=False, place=0.0, nth=0):
        p = LADDER[home + k]
        while p > 98:
            p -= 12
        for x, loud, late, *where in VOICES[kind](p, s - at - 0.01, rng, last, place, up, nth):
            layers.append((x, loud + soft, at + late, *where))

    # the strike, at once
    clear = pitch + (24 if step < 5 else 12)
    edge = shaped(band(noise(0.05, rng), 4800, 9500) + 0.7 * band(noise(0.05, rng), 700, 2100), (0, 0), (0.05, -40))
    layers += [(ting(hz(clear), 0.8, 0.5, rng, 1.3), -21, 0, 0.12 * side), (widen(fade(edge, 0.0015, 0.01), rng, 0.6, 0.006), -28, 0), (knock(rng.uniform(850, 1150), 0.06, rng, 0.03, 0.0007), -30, 0),
               (recording(("triangle/hit1", "triangle/hit2")[take % 2], 0.6, 5200), -34 - 2 * up, 0)]

    # the figure
    for i, k in enumerate(run):
        last = i == len(run) - 1
        sing(k, over * (i / max(len(run) - 1, 1)) ** 0.9 if len(run) > 1 else over, 0.5 if last else -5 + (2 if i == 0 else 0), last, side * (-0.75 + 0.9 * i / max(len(run) - 1, 1)), take % 2 if last else 0)
    for i, (when, k, soft) in enumerate(answer):
        sing(k, over + beat * when, soft + 2, False, side * (0.75 if i % 2 else -0.45) * (1 if i else 0.6), (take + i) % 2)

    # air and light, opening
    opens = 0.10 + 0.05 * up
    rush = gust(0.62 + 0.5 * up, rng, 0.6, (0, 500), (opens, 2000), (0.5, 1100), (1.2, 800))
    layers += [(shaped(rush, (0, -16), (opens * 0.6, 0), (opens * 1.6, -3), (0.5 + 0.35 * up, -34), (1.2, -60)), -27.5 + 2 * up, 0),
               (shaped(gust(0.6 + 0.5 * up, rng, 0.35, (0, 5200), (opens * 1.5, 8200), (1.2, 7000)), (0, -10), (opens, 0), (0.45 + 0.4 * up, -30), (1.2, -60)), -30 + 1.5 * up, 0),
               (shaped(shine(s, rng, [q for q in HIGH + [110, 112, 115] if (q - pitch) % 12 in (0, 2, 5, 7)], 11), (0, -12), (opens + 0.06, 0), (0.4, -5), (s * 0.8, -30), (s, -60)), -20.5 - 0.5 * up, 0)]

    # the push
    layers.append((drive(thump(0.3, 175 + 25 * up, 88 - 14 * up, 0.022, 0.2 + 0.12 * up, 0.003), 1.6), -25.5 + 1.5 * up, 0))
    layers += company(kind, s, rng, up, pitch, side)
    layers.append((gleam(s, rng, line(s, (0, 90), (0.14, 240 + 260 * up), (0.5, 60 + 90 * up), (s, 0)), 1.0), -33 + 2 * up, 0))

    # whoever joins later in the chain
    fifth = (57, 62, 69, 74) if pitch % 12 in (2, 9) else (55, 62, 67, 74) if pitch % 12 == 7 else (57, 64, 69, 76) if pitch % 12 == 4 else (55, 60, 67, 72)
    if step >= 2:  # a breath of voices
        grown = min(step - 2, 6) / 6
        layers.append((breathed(AAH, fifth[1:] if step < 6 else fifth, s, (0, -24), (0.09, -2), (0.16, 0), (0.42 + 0.35 * grown, -9), (s, -44)), -26 + 3.5 * grown, 0.01))
    if step >= 3:  # weight
        layers += [(recording(DEEP[take % 3], 0.9, 35, 900), -25 + 3 * up, 0), (thump(0.5, 120, 55, 0.03, 0.42), -27 + 3 * up, 0)]
    if step >= 5:  # bronze and horns glow, and light sweeps up
        glow = min(step - 5, 4) / 4
        layers += [(breathed(BRASS, fifth[:3], s, (0, -20), (0.1, 0), (0.3, -4), (0.7, -20), (s, -50)), -25 + 2.5 * glow, 0.005),
                   (breathed(HORN, fifth[:2], s, (0, -20), (0.11, 0), (0.45, -5), (s, -44)), -25 + 2 * glow, 0.005),
                   (gong(hz(fifth[1] - 12), s, 1.5, rng, 0.05, 2400, 50), -26 + glow, 0, 0.1),
                   (shaped(gust(0.75, rng, 0.4, (0, 600), (0.55, 2300), (0.75, 7500)), (0, -20), (0.42, 0), (0.75, -36)), -27.5 + 2 * glow, 0.03)]
    if step >= 8:  # everybody
        layers += [(shaped(recording(("cymbal/crash1", "cymbal/crash2")[take % 2], 1.7, 4800), (0, -8), (0.05, 0), (0.8, -14), (1.7, -40)), -31 + step - 8, 0),
                   (breathed(TREMOLO, (74, 81, 86), s, (0, -20), (0.14, 0), (0.7, -6), (s, -40)), -27 + 0.5 * (step - 8), 0.02),
                   (breathed(AAH, (62, 69, 74, 81), s, (0, -20), (0.16, 0), (0.8, -7), (s, -40)), -23.5 + 0.5 * (step - 8), 0.02)]
    x = stack(s, *layers, wide=True)
    x = ring_in(x, room(0.55 + 0.5 * up, dice(990 + take), bright=7000, dark=0.6), 0.16)[:count(s)]
    x = shelf(x, 1500, SHELF[kind] * (1 - 0.5 * up))
    x = drive(x * db(-16 - loudness(x)), 0.9)
    x = shaped(x, (0, 0), (s * 0.55, 0), (s, -14))
    return finish(narrow_lows(x), match_level(step), 0.0008, 0.3, ease=6 + 2 * up, ceiling=0.72)


def make(job):
    return match(*job)


if __name__ == "__main__":
    kinds = sys.argv[1:] or list(VOICES)
    with Pool(3) as pool:
        for kind in kinds:
            takes = pool.map(make, [(kind, step, k) for step, n in enumerate(TAKES) for k in range(n)], chunksize=1)
            kit.save("match_" + kind, takes, steps=TAKES)
            print(f"match_{kind:8} {len(takes)} takes  first {kit.measure(takes[0])}")
