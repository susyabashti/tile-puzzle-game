"""The temple of Artemis at Ephesus: a forest of slender Ionic columns on a high marble platform, carved drums at their feet, the huntress in the gable and her golden image glowing inside.
The seven levels, from the ground up (the names of the meshes begin with the level):
  1 platform: steps, stair, paving            2 front columns in two rows, with the sculpted drums
  3 cella: walls, bronze doors, the goddess   4 the columns along the sides and the back, ceiling
  5 entablature: fasciae, key, frieze of stags, dentils, cornice
  6 gable and roof: sculptures, tiles         7 gold: acroteria, Victories, lion heads, stags by the stair, altar, fires and lamps
The figures come from ephesus_figures.py (made once, kept in cache/ephesus_figures.npz)."""
from orn import *
from ephesus_figures import figures
def rosette(o, c, r, turn=0., n=8):
    q = Pile(); q.ball((0, 0, .1 * r), (r * .26, r * .26, r * .18), 6); t = np.array([.18, .45, .78, 1.]); w = np.array([.05, .15, .19, .03]) * (8 / n) ** .6
    for i in range(n):  # petals with a ridge: two long roofs
        a = i * 2 * PI / n; d = np.array([math.sin(a), math.cos(a), 0]); u = np.array([d[1], -d[0], 0]); z = np.array([.06, .17, .16, .03]) * r; m = d * r * t[:, None] + np.outer(z, [0, 0, 1]); k = np.concatenate([m, (d * r * t[:, None]) + np.outer(w * r, u), (d * r * t[:, None]) - np.outer(w * r, u)]); q.add(k, [[j, 4 + j, 5 + j, j + 1] for j in range(3)] + [[j + 1, 9 + j, 8 + j, j] for j in range(3)])
    return o.moved(q, c, turn)
def palmette(o, c, s, turn=0., n=9, thick=.10):
    big = s > .8; q = Pile(); m, k_ = (9, 7) if big else (5, 4); sc = (34, 6) if big else (12, 4)
    for i in range(n):
        a = (i - (n - 1) / 2) / (n - 1) * 2.6; L = s * (.80 - .28 * abs(a) / 1.3); t = np.linspace(0, 1, m); bend = .22 * np.sign(a) * t ** 2 * L * abs(a); x = np.sin(a) * L * t + bend * math.cos(a); y = np.cos(a) * L * t + .16 * s - bend * math.sin(a); r = s * .078 * (8 / n) ** .5 * np.sin(PI * np.clip(t * .8 + .22, 0, 1)) ** .8 * (1.1 - .1 * abs(a)); q.tube(np.stack([x, y, s * .10 * np.sin(PI * t) + s * .05 * t], -1), np.maximum(r, .003), k_, side=(0, 0, 1), flat=.6)
    for h in (-1, 1): k = np.linspace(0, (4.2 if big else 2.6) * PI, sc[0]); rr = s * .17 * np.exp(-.17 * k); q.tube(np.stack([h * (.19 * s - rr * np.cos(k)), .12 * s + rr * np.sin(k), np.full(sc[0], .03 * s)], -1), np.maximum(rr * .22, s * .014), sc[1])
    q.ball((0, .14 * s, .06 * s), s * .09, 12 if big else 6); return o.moved(q, c, turn)
def meander(o, a, b, y, h, n=None, t=.02, normal=None):
    """A Greek key: flat bars without bevels (front and edges only)."""
    a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); d = (b - a) / L; nn = np.array([-d[1], d[0]]) if normal is None else np.array(normal, float); n = n or max(1, round(L / (h * 1.15))); w = L / n; e = h / 7.; u = w / 7.; A3 = lambda p, yy, k: [p[0] + nn[0] * k, yy, p[1] + nn[1] * k]; rt = np.array([nn[1], -nn[0]]) @ d > 0
    def bar(x0, x1, y0, y1):
        q = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; q = q if rt else q[::-1]; o.add([A3(a + d * x, y + yy, k) for k in (-.002, t) for x, yy in q], [[4, 5, 6, 7]] + [[i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i] for i in range(4)])
    bar(0, L, 0, e)
    for i in range(n): x = i * w; bar(x + u * .3, x + u * 1.3, e, h); bar(x + u * 1.3, x + u * 5.8, h - e, h); bar(x + u * 4.8, x + u * 5.8, e * 2.1, h - e); bar(x + u * 2.6, x + u * 4.8, e * 2.1, e * 3.1); bar(x + u * 2.6, x + u * 3.6, e * 3.1, e * 4.6)
Y0, H = 1.40, 5.80; YE = Y0 + H; R = .265  # floor, height of the columns, radius at the foot
XS = (1.10, 2.13, 3.10, 4.02); ZS = (1.80, .80, -.20, -1.18, -2.16, -3.14, -4.12)
ZF = ZS[0]; ZB = ZS[-1]; X1 = XS[-1]; HW = X1 + .36; FZ = ZF + .36; BZ = ZB - .36  # edge of the beam
CX, CF, CB = 2.45, -.50, -3.45  # cella: half width, front, back
YC = YE + 1.525; PH = 2.12; OUT = .46; GW = HW + OUT  # top of the cornice, height of the gable
def ivory(): return stuff('statue marble', (.93, .86, .75), .36, 0., bump=.06, fine=.02, hollow=.85, hollowsize=.10, sss=.10, coat=.2, dirt=(.46, .27, .13), tone=.06)
def skin(): return stuff('statue ivory', (.90, .72, .53), .32, 0., bump=.04, fine=.02, hollow=.8, hollowsize=.08, sss=.12, coat=.3, dirt=(.46, .22, .10), tone=.05)
def goldcloth(): return stuff('gold cloth', (1., .64, .20), .25, 1., bump=.10, fine=.02, hollow=.85, hollowsize=.10, dirt=(.34, .12, .03), tone=.1)
def white(): return stuff('temple marble', (.93, .875, .78), .33, 0., 'marble_01', 2.4, .6, .08, .02, .75, .30, worn=(.98, .95, .89), sss=.05, coat=.15, rounded=.010, dirt=(.52, .33, .17), tone=.09)
NIGHT = [0.]
class Kit:
    """The piles of one level: k.stone, k.gold ..."""
    def __init__(o, level): o.level = level; o.p = {}
    def __getattr__(o, n):
        if n.startswith('_') or n in ('p', 'level'): raise AttributeError(n)
        return o.p.setdefault(n, Pile())
    def make(o, name, **angle):
        m = dict(stone=white, gold=GOLD, lapis=LAPIS, crimson=CRIMSON, bronze=BRONZE, oldgold=OLDGOLD, ivory=ivory, dark=lambda: stuff('dark stone', (.045, .060, .105), .22, tex='marble_01', size=2., texmix=.8, coat=.5), rose=lambda: stuff('rose stone', (.50, .20, .13), .28, tex='marble_01', size=1.6, texmix=.7, coat=.4, hollow=.6), tile=lambda: stuff('roof marble', (.84, .76, .64), .42, 0., 'marble_01', 1.4, .6, .15, .02, .85, .12, worn=(.95, .91, .84), dirt=(.42, .25, .13), tone=.16), coal=EBONY)
        return {k: q.make(f'{o.level} {name} {k}', m[k](), angle=angle.get(k, 35)) for k, q in o.p.items() if q.n}
def turned(t): return np.array([[math.cos(t), 0, math.sin(t)], [0, 1, 0], [-math.sin(t), 0, math.cos(t)]])
# ---------------------------------------------------------------- columns
def spiral(o, c, r, hand, z, w, turns=2.1, n=28, lead=None):
    """A gilded band that runs in from the top of the cushion and rolls up. lead: how far from the middle it starts."""
    a = np.linspace(0, turns * 2 * PI, n); k = r * np.exp(-.20 * a); x, y = c[0] + hand * k * np.sin(a), c[1] + k * np.cos(a); ww = np.maximum(w * k / r, w * .28)
    if lead is not None: x = np.r_[np.linspace(0, c[0], 7)[:-1], x]; y = np.r_[c[1] + r - lead * np.cos(np.linspace(0, PI / 2, 7))[:-1] , y]; ww = np.r_[np.full(6, w), ww]
    o.tube(np.stack([x, y, np.full(len(x), z)], -1), ww, 5, flat=1.)
def capital(k, H, q):
    """Top of the shaft at H - cap; q = its radius there. Necking of lapis with gold palmettes, egg and dart, cushion, two gilded volutes each way."""
    cap = q * 2.05; b = H - cap; k.gold.lathe([(q * 1.0, b - .02), (q * 1.10, b + .012), (q * 1.0, b + .04)], n=30, cap=False); k.lapis.lathe([(q * 1.02, b + .03), (q * 1.05, b + .17)], n=30, cap=False); k.gold.lathe([(q * 1.04, b + .155), (q * 1.13, b + .178), (q * 1.04, b + .20)], n=30, cap=False)
    for i in range(12): a = i * PI / 6; p = Pile(); [p.tube(np.array([[0, 0, 0], [s * .022, .045, .006], [s * .034, .085 - abs(s) * .016, .010]]), [.007, .012, .003], 4, side=(0, 0, 1), flat=.6) for s in (-1, 0, 1)]; k.gold.moved(p, (q * 1.045 * math.sin(a), b + .050, q * 1.045 * math.cos(a)), a)
    k.stone.lathe([(q * 1.04, b + .19), (q * 1.10, b + .21), (q * 1.34, b + .29), (q * 1.36, b + .325), (q * 1.1, b + .34)], n=30, cap=False)
    for i in range(18): a = i * PI / 9; k.ivory.ball((q * 1.27 * math.sin(a), b + .262, q * 1.27 * math.cos(a)), (q * .135, q * .21, q * .135), 6); a += PI / 18; k.gold.tube([(q * 1.34 * math.sin(a), b + .305, q * 1.34 * math.cos(a)), (q * 1.17 * math.sin(a), b + .215, q * 1.17 * math.cos(a))], [.011, .004], 5)
    vy, vr, vx, zd = b + .262, .168, .262, q * 1.16; top = vy + vr
    k.stone.box((0, top - .045, 0), (vx * 2, .085, zd * 2 - .01), .01)
    for s in (-1, 1):  # bolster: a roll drawn in at its middle, with gold straps
        t = np.linspace(-1, 1, 11); o = Pile().lathe([(vr * (.72 + .24 * abs(x) ** 1.6), x * zd) for x in t], n=22); M = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float); k.stone.moved(o, (s * vx, vy, 0), M)
        for z in (-.10, .10): o = Pile().lathe([(vr * .76 + .05 * abs(z), -.011), (vr * .82 + .05 * abs(z), 0), (vr * .76 + .05 * abs(z), .011)], n=22, cap=False); k.gold.moved(o, (s * vx, vy, z * zd * 1.0), M)
        for f in (-1, 1): spiral(k.gold, (s * vx, vy), vr, s, f * zd, .021, lead=.022); k.gold.ball((s * vx, vy, f * (zd + .004)), (.027, .027, .018), 10)
    k.stone.box((0, H - .035, 0), (q * 2.95, .07, q * 2.75), .012); k.gold.box((0, H - .078, 0), (q * 2.80, .018, q * 2.60), .004)
    for f in (-1, 1): rosette(k.gold, (0, top - .040, f * (zd - .002)), .034, 0 if f > 0 else PI, 6)
def column(level, name, carved):
    k = Kit(level); q = R * .84; b0 = 1.36 if carved else .33
    k.stone.box((0, .055, 0), (R * 2.75, .11, R * 2.75), .012)
    if carved: k.stone.lathe([(R * 1.20, .11), (R * 1.34, .14), (R * 1.34, .175), (R * 1.20, .205)], n=30, cap=False); k.gold.lathe([(R * 1.19, .195), (R * 1.27, .215), (R * 1.19, .235)], n=30, cap=False)
    else: k.stone.lathe([(R * 1.22, .11), (R * 1.36, .145), (R * 1.36, .175), (R * 1.18, .205), (R * 1.13, .225), (R * 1.16, .25), (R * 1.25, .27), (R * 1.25, .295), (R * 1.08, .32), (R, .335)], n=30, cap=False); k.gold.lathe([(R * 1.13, .205), (R * 1.19, .222), (R * 1.13, .24)], n=30, cap=False)
    cap = q * 2.05; top = H - cap; n = 20; hs = np.linspace(0, 1, 4); k.stone.lathe([(R * (1 - .16 * x ** 1.35), b0 + (top - b0) * x) for x in hs], n=n * 6, flute=flutes(n, .125, False), cap=False)
    capital(k, H, q); return k.make(name)
def drum():
    """The carved drum: seven figures in high relief on lapis, between gilded mouldings."""
    k = Kit('2'); b, t = .215, 1.36; k.lapis.lathe([(R * .99, b), (R * .99, t - .10)], n=32, cap=False); k.gold.lathe([(R * 1.0, t - .135), (R * 1.12, t - .115), (R * 1.0, t - .095)], n=30, cap=False); k.stone.lathe([(R * 1.0, t - .10), (R * 1.16, t - .07), (R * 1.16, t - .035), (R * 1.0, t)], n=30, cap=False); k.gold.lathe([(R * .99, t - .02), (R * 1.07, t), (R * .97, t + .02)], n=30, cap=False)
    F = figures(); who = ['maiden', 'priest', 'basket', 'maiden', 'basket', 'priest', 'maiden']; h = .97
    for i, w in enumerate(who):
        a = i * 2 * PI / 7; hh = max(v[:, 1].max() for k_, (v, f) in F[w].items() if k_ != 'gold'); s = h * (.90 if w == 'basket' else .95 if w == 'maiden' else 1.) / hh * .97
        for part, (v, f) in F[w].items():
            u = v * s; u = u * [1.05, 1, .85]; (k.gold if part in ('gold', 'hair') else k.ivory).moved(Pile().add(u, f), (R * .985 * math.sin(a), b + .015, R * .985 * math.cos(a)), a)
    return k.make('drum', ivory=70, gold=60)
def columns():
    front = [(s * x, z) for z in ZS[:2] for x in XS for s in (-1, 1)]; sides = [(s * X1, z) for z in ZS[2:] for s in (-1, 1)] + [(s * XS[2], z) for z in ZS[2:-1] for s in (-1, 1)] + [(s * x, ZB) for x in XS[:3] for s in (-1, 1)]; rng = np.random.default_rng(3)
    for o in column('2', 'column', True).values(): copies(o, [((x, Y0, z), 0, 1) for x, z in front])
    for o in drum().values(): copies(o, [((x, Y0, z), 2 * PI / 7 * rng.integers(7) + .12, 1) for x, z in front])
    for o in column('4', 'column', False).values(): copies(o, [((x, Y0, z), 0, 1) for x, z in sides])
# ---------------------------------------------------------------- platform
def platform():
    k = Kit('1'); rng = np.random.default_rng(2); n = 5; h = Y0 / n; W0, F0, B0 = X1 + R * 1.38 + .10, ZF + R * 1.38 + .10, ZB - R * 1.38 - .10; STW = 2.02
    for i in range(n):
        o = (n - 1 - i) * .135; w, f, b = W0 + o, F0 + o, B0 - o; y = (i + .5) * h
        for a, c, inn in (((-w, f), (w, f), (0, -1)), ((-w, b), (w, b), (0, 1)), ((-w, b), (-w, f), (1, 0)), ((w, b), (w, f), (-1, 0))):
            a, c, inn = np.array(a), np.array(c), np.array(inn, float); L = np.linalg.norm(c - a); m = round(L / .95); cut = np.r_[0, (np.arange(1, m) + (.25 if i % 2 else -.25) + rng.uniform(-.08, .08, m - 1)) / m, 1] * L; d = (c - a) / L; t = math.atan2(-d[1], d[0])
            for u, v in zip(cut, cut[1:]): p = a + d * (u + v) / 2 + inn * .25; k.stone.box((p[0], y, p[1]), (v - u - .010, h - .006, .5), .014, t)
        if i == n - 1: path = [(-w, f), (w, f), (w, b), (-w, b)]
    k.gold.sweep([(0, 0), (.022, .006), (.022, .030), (0, .036)], [(x, Y0 - h * .55, z) for x, z in path], True)
    k.stone.box((0, Y0 - .10, (F0 + B0) / 2), (W0 * 2 - .6, .16, F0 - B0 - .6)); nx, nz = 13, 9  # paving, dark and light
    for i in range(nx):
        for j in range(nz): sx, sz = (W0 * 2 - .9) / nx, (F0 - B0 - .9) / nz; (k.stone if (i + j) % 2 else k.dark).box((-W0 + .45 + (i + .5) * sx, Y0 - .012, B0 + .45 + (j + .5) * sz), (sx - .008, .03, sz - .008), .004)
    # the stair, between cheeks that carry the stags
    m = 10; zt = F0 + .02; tr = .178
    for i in range(m): y = Y0 * (i + 1) / (m + 0); z0 = zt + (m - i) * tr; k.stone.box((0, y - Y0 / m / 2, (z0 + zt - .4) / 2), (STW * 2, Y0 / m - .004, z0 - zt + .4), .010); k.gold.box((0, y - .030, z0 + .002), (STW * 2 - .06, .012, .010), .003)
    zs = zt + m * tr; cw = .78; lines = [(z_, y_) for i in range(m) for z_, y_ in ((zt + (i + 1) * tr, Y0 * (m - i) / m), (zt + (i + 1) * tr, Y0 * (m - i - 1) / m))]  # a crimson runner down the stair, edged with gold
    lines = [(CF + .25, Y0)] + lines; P = [(x, y_ + .012, z_ + .012) for z_, y_ in lines for x in (-cw, cw)]; k.crimson.add(P, [[2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1] for i in range(len(lines) - 1)]); [k.gold.add([(x * s, y_ + .016, z_ + .016) for z_, y_ in lines for x in ((cw - .09, cw - .03) if s > 0 else (cw - .03, cw - .09))], [[2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1] for i in range(len(lines) - 1)]) for s in (-1, 1)]; [k.gold.moved(Pile().box((0, 0, 0), (.13, .006, .13), 0, PI / 4), (x, Y0 * (m - i) / m + .016, zt + (i + .5) * tr)) for i in range(m) for x in (-.42, 0, .42)]
    for s in (-1, 1):
        x = s * (STW + .36); k.stone.box((x, .11, (zs + F0) / 2 + .10), (.84, .22, zs - F0 + .30), .02); k.stone.box((x, .46, (zs + F0) / 2 + .08), (.70, .50, zs - F0 + .12), .015); k.stone.box((x, .745, (zs + F0) / 2 + .10), (.82, .09, zs - F0 + .28), .02); zc = zs + .145; meander(k.gold, (x - .28, zc), (x + .28, zc), .38, .17, 3, .016, (0, 1)); k.gold.box((x, .695, (zs + F0) / 2 + .09), (.75, .018, zs - F0 + .18), .004)
        for a, b_ in (((x + s * .352, F0 + .62), (x + s * .352, zs + .1)),): meander(k.gold, a, b_, .38, .17, 6, .016, (s, 0))
    # walk of marble towards the stair
    k.make('platform'); return zs
# ---------------------------------------------------------------- cella
def sheetbox(pile, x0, x1, y0, y1, z, t): pile.box(((x0 + x1) / 2, (y0 + y1) / 2, z), (abs(x1 - x0), y1 - y0, t), .006)
def cella():
    k = Kit('3'); DW, DH = .86, 4.10; top = YE - .02; yb = Y0 + .95; z = CF; w = .20
    for x0, x1, y0, y1 in ((-CX, -DW, Y0, top), (DW, CX, Y0, top), (-DW, DW, Y0 + DH, top)): sheetbox(k.crimson, x0, x1, y0, y1, z - w / 2, w)
    for s in (-1, 1): k.crimson.box((s * (CX - w / 2), (Y0 + top) / 2, (CF + CB) / 2), (w, top - Y0, CF - CB - .02), .0)
    k.crimson.box((0, (Y0 + top) / 2, CB + w / 2), (CX * 2, top - Y0, w))
    for s in (-1, 1):  # orthostats of dark stone, a gold key over them, lapis above with stars
        x0, x1 = s * (DW + .24), s * CX; c, L = (x0 + x1) / 2, abs(x1 - x0); k.dark.box((c, Y0 + .44, z + .03), (L, .88, .08), .012); k.gold.box((c, Y0 + .90, z + .035), (L, .045, .10), .01); a, b = sorted((x0, x1)); meander(k.gold, (a + .02, z + .01), (b - .02, z + .01), Y0 + 1.0, .20, None, .022, (0, 1)); k.gold.box((c, Y0 + 1.25, z + .012), (L, .03, .04), .006)
        k.lapis.box((c, top - .55, z + .012), (L, 1.0, .03)); k.gold.box((c, top - 1.07, z + .02), (L, .04, .06), .008); [rosette(k.gold, (c + i * .30, top - .82 + j * .28, z + .03), .075) for i in (-1.5, -.5, .5, 1.5) for j in (0, 1)]
        shield(k.gold, k.lapis, (c, Y0 + 2.45, z + .01), .46)
        for i in range(10): k.gold.ball((c - L / 2 + .08, Y0 + 1.45 + i * .25, z + .01), .022, 6), k.gold.ball((c + L / 2 - .08, Y0 + 1.45 + i * .25, z + .01), .022, 6)
        # the same on the long sides, seen between the columns
        zc, Lz = (CF + CB) / 2, CF - CB; xs = s * (CX + .03); k.dark.box((xs, Y0 + .44, zc), (.08, .88, Lz), .012); k.gold.box((xs, Y0 + .90, zc), (.11, .045, Lz + .04), .01); meander(k.gold, (s * (CX + .01), CB + .05), (s * (CX + .01), CF - .05), Y0 + 1.0, .20, None, .022, (s, 0)); k.lapis.box((s * (CX + .012), top - .55, zc), (.03, 1.0, Lz)); k.gold.box((s * (CX + .02), top - 1.07, zc), (.06, .04, Lz), .008); [rosette(k.gold, (s * (CX + .03), top - .55, zc + i * .36), .11, s * PI / 2) for i in np.arange(-3.5, 4)]; [shield(k.gold, k.lapis, (s * (CX + .01), Y0 + 2.45, zc + i), .40, s * PI / 2) for i in (-1, 0, 1)]
    zb = CB - .03; k.dark.box((0, Y0 + .44, zb), (CX * 2, .88, .08), .012); k.gold.box((0, Y0 + .90, zb), (CX * 2 + .04, .045, .11), .01); meander(k.gold, (-CX + .05, CB - .01), (CX - .05, CB - .01), Y0 + 1.0, .20, None, .022, (0, -1)); k.lapis.box((0, top - .55, CB - .012), (CX * 2, 1.0, .03)); k.gold.box((0, top - 1.07, CB - .02), (CX * 2, .04, .06), .008); [rosette(k.gold, (x, top - .55, CB - .03), .11, PI) for x in np.linspace(-2.1, 2.1, 9)]; [shield(k.gold, k.lapis, (x, Y0 + 2.6, CB - .01), .5, PI) for x in (-1.3, 1.3)]
    # door frame: three steps of marble with gold, rosettes, a cornice on scrolls
    for i, (o, d) in enumerate(((.24, .10), (.16, .14), (.07, .18))):
        for s in (-1, 1): k.stone.box((s * (DW + o / 2), Y0 + (DH + o) / 2, z + d / 2 - .02), (o, DH + o, d), .008)
        k.stone.box((0, Y0 + DH + o / 2, z + d / 2 - .02), (DW * 2, o, d), .008)
    for s in (-1, 1): [rosette(k.gold, (s * (DW + .20), y, z + .085), .034, 0, 6) for y in np.linspace(Y0 + .12, Y0 + DH + .2, 26)]; k.gold.box((s * (DW + .012), Y0 + DH / 2, z + .165), (.024, DH, .012), .003)
    [rosette(k.gold, (x, Y0 + DH + .20, z + .085), .034, 0, 6) for x in np.linspace(-DW - .04, DW + .04, 12)]; yc = Y0 + DH + .26; k.lapis.box((0, yc + .11, z + .06), (2.2, .22, .16)); [palmette(k.gold, (x, yc + .015, z + .15), .20) for x in np.linspace(-.92, .92, 8)]; k.stone.sweep(cornice(.24, .16), [(1.14, yc + .22, z - .01), (1.14, yc + .22, z + .14), (-1.14, yc + .22, z + .14), (-1.14, yc + .22, z - .01)][::-1]); k.stone.box((0, yc + .30, z + .06), (2.28, .16, .16)); k.gold.box((0, yc + .385, z + .385), (2.76, .025, .03), .006)
    # inside: floor, gilded back wall with a great sun, two lamps on stands
    k.lapis.box((0, (Y0 + top) / 2, CB + w + .02), (CX * 2 - .4, top - Y0, .03)); k.dark.box((0, Y0 + .005, (CF + CB) / 2), (CX * 2 - .4, .02, CF - CB - .4)); hc = np.array([0, Y0 + 3.20, CB + w + .06])
    for i in range(36): a = i * PI / 18; L = 1.15 if i % 2 == 0 else .92; t = np.linspace(.50, L, 5); k.gold.tube(np.stack([t * math.sin(a), hc[1] + t * math.cos(a), np.full(5, hc[2])], -1), .05 * (1 - (t - .5) / (L - .5)) ** .8 + .005, 6, side=(0, 0, 1), flat=.5)
    for r_, w_ in ((.50, .05), (1.20, .035)): a = np.linspace(0, 2 * PI, 61); k.gold.tube(np.stack([r_ * np.sin(a), hc[1] + r_ * np.cos(a), np.full(61, hc[2])], -1), w_, 7)
    k.make('cella'); doors(DW, DH); goddess((0, Y0, -1.55))
def doors(DW, DH):
    """Two leaves of bronze, wide open, each with five panels: wreaths, stars, lions' heads."""
    k = Kit('3'); t = .07; fr = .09
    b = k.bronze; b.box((DW / 2, DH / 2, 0), (DW, DH, t * .5)); rows = np.linspace(.0, DH, 6)
    for f in (-1, 1):
        for x in (fr / 2, DW - fr / 2): b.box((x, DH / 2, f * t * .32), (fr, DH, t * .5), .010)
        for y in rows: y = np.clip(y, fr / 2, DH - fr / 2); b.box((DW / 2, y, f * t * .32), (DW, fr, t * .5), .010); [k.gold.ball((x, y, f * t * .58), .020, 8) for x in np.linspace(.05, DW - .05, 7)]
        for i, (a, c) in enumerate(zip(rows, rows[1:])):
            m = ((DW) / 2, (a + c) / 2, f * t * .28); k.lapis.box((m[0], m[1], f * t * .27), (DW - fr * 2 - .03, c - a - fr - .05, .012), .002); tt = 0 if f > 0 else PI; rosette(k.gold, m, .22 if i % 2 else .16, tt, 12 if i % 2 else 8)
            if i % 2 == 0: q = np.linspace(0, 2 * PI, 33); k.gold.tube(np.stack([m[0] + .225 * np.sin(q), m[1] + .225 * np.cos(q), np.full(33, m[2])], -1), .020, 6)
            for sx in (-1, 1):
                for sy in (-1, 1): k.gold.ball((m[0] + sx * .255, m[1] + sy * .27, m[2]), (.028, .028, .014), 8)
    o = k.make('door'); ang = math.radians(112)
    for x in o.values(): copies(x, [((-DW - .02, Y0 + .02, CF + .17), -ang, 1), ((DW + .02, Y0 + .02, CF + .17), 0, 1)]); q = [y for y in bpy.data.objects if y.data == x.data]; place(q[-1] if q[-1] is not x else q[0], (DW + .02, Y0 + .02, CF + .17), turned(ang) @ np.diag([-1., 1, 1]), 1)
def goddess(at):
    """Artemis of Ephesus: gold, a tall crown with a city on it, a veil like a disc, rows of golden fruit, a sheath with beasts in bands, two hinds at her side."""
    k = Kit('3'); F = figures()['cult']; s = 1.58; base = .62; g = k.gold; mk = F['mark'][0]; ey, ch, nk, hd = mk * s + [0, base, 0]
    k.stone.box((0, .10, 0), (1.56, .20, 1.40), .015); k.dark.box((0, .34, 0), (1.34, .30, 1.20), .01); k.stone.box((0, .535, 0), (1.46, .10, 1.32), .015); g.box((0, .21, 0), (1.44, .03, 1.28), .006); g.box((0, .48, 0), (1.40, .025, 1.26), .006); meander(g, (-.60, .60), (.60, .60), .25, .18, 7, .02, (0, 1))
    for p in ('skin', 'hair'): 
        v, f = F[p]; v = v * s + [0, base, 0]; keep = (v[f][:, :, 1].min(1) > base + s * .95) | (v[f][:, :, 1].max(1) < base + s * .16); g.add(v, f[keep])
    v, f = F['cloth']; v = v * s + [0, base, 0]; g.add(v, f[v[f][:, :, 1].min(1) > base + s * .95]); foot = base + .10; yw = ch[1] - .10
    n = 6; ys = np.linspace(foot, yw, n + 1); rr = lambda y: np.interp((y - foot) / (yw - foot), [0, .12, .5, .85, 1], [.285, .235, .265, .30, .26]); z = lambda y: 0.
    g.lathe([(rr(y) * (1.10 if y < foot + .05 else 1), y) for y in np.linspace(foot, yw, 15)], n=36); g.lathe([(.30, base), (.36, base + .03), (.30, foot + .03)], n=36)
    for a, c in zip(ys, ys[1:]):  # bands, and in every field a beast's head or a bee
        g.lathe([(rr(a), a - .018), (rr(a) + .035, a), (rr(a), a + .018)], n=36, cap=False); m = (a + c) / 2
        for i in range(-3, 4): t = i * .44; r0 = rr(m) + .004; c0 = np.array([r0 * math.sin(t), m, r0 * math.cos(t)]); (rosette(g, c0, .065, t, 6) if i % 2 else [g.moved(Pile().ball((0, .0, .02), (.040, .050, .040), 10).ball((0, -.035, .055), (.022, .024, .03), 8).ball((-.045, .045, .01), (.018, .032, .012), 6).ball((.045, .045, .01), (.018, .032, .012), 6), c0, t)]); t += .22; g.box((rr(m) * math.sin(t), m, rr(m) * math.cos(t)), (.016, c - a, .03), .003, t)
    for j, (y, m, r0, sz) in enumerate(((yw + .36, 7, .225, .052), (yw + .25, 8, .262, .060), (yw + .13, 9, .285, .064), (yw + .01, 8, .285, .060))):  # the fruit
        for i in range(m): t = (i - (m - 1) / 2) * .30; g.ball((r0 * 1.02 * math.sin(t), y, r0 * .92 * math.cos(t) + .01), (sz * .86, sz * 1.22, sz), 10)
    for r0, y, w in ((.17, nk[1] + .00, .020), (.215, nk[1] - .06, .016)): a = np.linspace(-2., 2., 23); g.tube(np.stack([r0 * np.sin(a), y - .05 * np.cos(a / 2) ** 2, r0 * .8 * np.cos(a) + .01], -1), w, 7)
    # veil and crown
    hc = ey + [0, .03, -.16]; a = np.linspace(-2.35, 2.35, 48); 
    for i in range(23): t = -2.2 + i * .2; p = np.array([math.sin(t), math.cos(t), 0]); g.tube(np.array([hc + p * .17, hc + p * .30 + [0, 0, -.02], hc + p * (.42 if i % 2 else .46)]), [.020, .026, .008], 6, side=(0, 0, 1), flat=.6)
    for r0, w in ((.40, .022), (.19, .02)): g.tube(np.stack([hc[0] + r0 * np.sin(a), hc[1] + r0 * np.cos(a), np.full(48, hc[2])], -1), w, 7)
    cy = ey[1] + .11; c = (0, 0, ey[2] - .12); g.lathe([(.150, cy), (.172, cy + .02), (.158, cy + .05), (.166, cy + .16), (.190, cy + .18), (.168, cy + .21), (.178, cy + .32), (.205, cy + .345), (.18, cy + .37), (.05, cy + .37)], c, 28); [g.box((.178 * math.sin(t), cy + .405, c[2] + .178 * math.cos(t)), (.036, .09, .03), .005, t) for t in np.arange(12) * PI / 6]; [rosette(g, (.160 * math.sin(t), cy + .105, c[2] + .160 * math.cos(t)), .042, t, 6) for t in np.arange(10) * PI / 5]; g.box((0, cy + .44, c[2]), (.14, .12, .10), .01); g.add([(-.09, cy + .50, c[2] + .07), (.09, cy + .50, c[2] + .07), (0, cy + .58, c[2] + .07), (-.09, cy + .50, c[2] - .07), (.09, cy + .50, c[2] - .07), (0, cy + .58, c[2] - .07)], [[0, 1, 2], [5, 4, 3], [0, 2, 5, 3], [1, 4, 5, 2], [0, 3, 4, 1]])
    for sx in (-1, 1): h = np.array([sx * hd[0] * 1.03, 0, hd[2] + .10]); g.tube([h + [0, base, 0], h + [0, hd[1] * .6 + base * .4, 0], h + [0, hd[1] - .05, 0]], [.018, .013, .013], 7); [g.ball(h + [0, y, 0], .034, 8) for y in np.linspace(base + .03, hd[1] - .05, 8)]
    o = k.make('goddess', gold=50); [place(x, at, 0, 1) for x in o.values()]
def lights():
    """What burns in the temple, by day and by night: the goddess' hall, hanging lamps between the columns, fires before the steps."""
    for p, w, s in (((0, Y0 + 3.6, -.72), 90, .22), ((-.95, Y0 + 1.5, -.95), 55, .2), ((.95, Y0 + 1.5, -.95), 55, .2), ((0, Y0 + 4.9, -2.1), 60, .3)): lamp(p, w, (1., .80, .50), s)
# ---------------------------------------------------------------- entablature
def ring_path(o): return [(-HW - o, FZ + o), (HW + o, FZ + o), (HW + o, BZ - o), (-HW - o, BZ - o)]
SIDES = lambda o=0.: [((-HW - o, FZ + o), (HW + o, FZ + o), (0, 1)), ((HW + o, FZ + o), (HW + o, BZ - o), (1, 0)), ((HW + o, BZ - o), (-HW - o, BZ - o), (0, -1)), ((-HW - o, BZ - o), (-HW - o, FZ + o), (-1, 0))]
def along(a, b, pitch, end=.0):
    a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); n = max(1, round((L - 2 * end) / pitch)); return [a + (b - a) * ((end + (i + .5) * (L - 2 * end) / n) / L) for i in range(n)], (L - 2 * end) / n
def entablature():
    k = Kit('5'); y = YE
    def tier(pile, y0, h, off):  # a hollow rectangle of beams
        for s in (-1, 1): pile.box((s * (HW - .30), y0 + h / 2, (FZ + BZ) / 2), (.60 + 2 * off, h, FZ - BZ - 1.2 - 2 * off), .0)
        for z in (FZ - .30, BZ + .30): pile.box((0, y0 + h / 2, z), (HW * 2 + 2 * off, h, .60 + 2 * off), .0)
    for i in range(3): tier(k.stone, y + i * .135, .135, -.03 + i * .018)
    for i in (1, 2): k.gold.sweep([(-.01, -.012), (.014, -.006), (.014, .008), (-.01, .014)], [(x, y + i * .135, z) for x, z in ring_path(-.03 + (i - 1) * .018 + .008)], True)
    for a, b, n in SIDES(.006): meander(k.gold, a, b, y + .280, .118, None, .016, n)
    y += .405; k.gold.sweep([(0, 0), (.035, .008), (.045, .028), (.03, .045), (0, .045)], [(x, y, z) for x, z in ring_path(0)], True); tier(k.stone, y, .05, -.005); y += .045
    # egg and dart
    k.stone.sweep([(0, 0), (.03, .01), (.085, .07), (.095, .10), (0, .10)], [(x, y, z) for x, z in ring_path(0)], True); tier(k.stone, y, .10, -.005)
    for a, b, n in SIDES(.066):
        t = math.atan2(*n); P, w = along(a, b, .098); d = (np.array(b, float) - a); d /= np.linalg.norm(d)
        for p in P: k.ivory.ball((p[0], y + .050, p[1]), (.033 if n[1] else .030, .046, .030 if n[1] else .033), 6); q = p + d * w / 2; k.gold.tube([(q[0] + n[0] * .022, y + .088, q[1] + n[1] * .022), (q[0] - n[0] * .022, y + .012, q[1] - n[1] * .022)], [.011, .004], 5)
    y += .10; fh = .50; tier(k.lapis, y, fh, -.03); yf = y; y += fh
    k.gold.sweep([(-.04, 0), (.0, .004), (.0, .022), (-.04, .026)], [(x, yf, z) for x, z in ring_path(0)], True); k.gold.sweep([(-.04, -.03), (.0, -.026), (.012, -.008), (-.04, .0)], [(x, y, z) for x, z in ring_path(0)], True)
    # dentils and the far cornice
    tier(k.stone, y, .14, .0); [k.stone.box((p[0] + n[0] * .045, y + .068, p[1] + n[1] * .045), (.078, .115, .11), .007, math.atan2(*n)) for a, b, n in SIDES(0) for p in along(a, b, .128)[0]]; y += .14
    k.stone.sweep([(0, 0), (.10, .0), (.13, .035), (.16, .04), (.16, .06), (OUT - .07, .075), (OUT - .07, .19), (OUT - .05, .20), (OUT - .02, .25), (OUT, .30), (OUT, .335), (0, .335)], [(x, y, z) for x, z in ring_path(0)], True); k.stone.box((0, y + .17, (FZ + BZ) / 2), (HW * 2, .33, FZ - BZ)); k.gold.sweep([(OUT - .075, .085), (OUT - .055, .090), (OUT - .055, .105), (OUT - .075, .11)], [(x, y, z) for x, z in ring_path(0)], True); k.gold.sweep([(OUT - .005, .295), (OUT + .018, .30), (OUT + .018, .335), (OUT - .02, .345)], [(x, y, z) for x, z in ring_path(0)], True)
    for a, b, n in SIDES(OUT - .072):  # lotus buds along the face
        for p in along(a, b, .20, .05)[0]: q = Pile(); [q.tube(np.array([[0, 0, 0], [s * .016, .025, .004], [s * .030, .055 - .008 * abs(s), .006]]), [.005, .010, .002], 5, side=(0, 0, 1), flat=.5) for s in (-1, 0, 1)]; k.gold.moved(q, (p[0], y + .115, p[1]), math.atan2(*n))
    print('cornice ends at', round(y + .335, 3), 'wanted', YC); k.make('entablature', ivory=70)
    # the frieze: golden stags that run towards the middle, a tree of palmettes between each pair
    v, f = figures()['doe']['body']; s = .335; c = (v.min(0) + v.max(0)) / 2; o = mesh('5 frieze stag', (v - [c[0], v[:, 1].min(), c[2]]) * s * [1, 1, .55], f, GOLD(), angle=60); pl = []
    for a, b, n in SIDES(-.012):
        P, _ = along(a, b, .57, .02); t = math.atan2(*n); m = len(P)
        for i, p in enumerate(P): hand = 1 if (i < m / 2) else -1; pl.append(((p[0], yf + .035, p[1]), turned(t) @ np.diag([hand, 1., 1.]), 1))
    copies(o, pl); q = Pile(); palmette(q, (0, 0, 0), .24, 0, 7); o = q.make('5 frieze palmette', GOLD()); pl = []
    for a, b, n in SIDES(-.028): P, w = along(a, b, .57, .02); d = (np.array(b, float) - a); d /= np.linalg.norm(d); pl += [((*(p + d * w / 2)[:1], yf + .040, (p + d * w / 2)[1]), math.atan2(*n), .9) for p in P[:-1]]
    copies(o, pl)
def ceiling():
    """Coffers of lapis with gold stars between beams of marble, over the columns."""
    k = Kit('4'); y = YE + .22; k.lapis.box((0, y + .05, (FZ + BZ) / 2), (HW * 2 - .7, .06, FZ - BZ - .7))
    for x in XS:
        for s in (-1, 1): k.stone.box((s * x, YE + .12, (ZF + CF) / 2 if x < CX else (ZF + ZB) / 2), (.30, .24, (ZF - CF) if x < CX else ZF - ZB), .01)
    for z in ZS[:2]: k.stone.box((0, YE + .11, z), (X1 * 2, .24, .30), .01)
    for z in ZS[2:-1]: [k.stone.box((s * (CX + X1) / 2, YE + .11, z), (X1 - CX, .24, .24), .01) for s in (-1, 1)]
    xs = sorted([-x for x in XS] + list(XS))
    for a, b in zip(xs, xs[1:]):
        for z0, z1 in ((.15 + ZS[1], ZF - .15), (CF, ZS[1] - .15)):
            n = max(1, round((b - a - .3) / .36)); [rosette(k.gold, (a + .15 + (i + .5) * (b - a - .3) / n, 0, 0), .1) for i in ()]; 
            for i in range(n):
                for j in range(2): c = np.array([a + .15 + (i + .5) * (b - a - .3) / n, y + .018, z0 + (j + .5) * (z1 - z0) / 2]); q = Pile(); rosette(q, (0, 0, 0), .10, 0, 8); k.gold.moved(q, c, np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float).T)
    k.make('ceiling')
# ---------------------------------------------------------------- gable, roof
def rise(x): return PH * (1 - np.abs(x) / GW)
def slope(pile, prof, x0=0., x1=None, z=0., both=True, back=False):
    """A moulding that climbs the gable: prof = [(out, up)], carried from the middle to the corner."""
    x1 = x1 or GW; 
    for s in (-1, 1):
        P = []
        for x in (x0, x1): P.append([(s * x, YC + rise(x) + h, (BZ - u if back else FZ + u) + z) for u, h in prof])
        m = len(prof); f = [[j, (j + 1) % m, m + (j + 1) % m, m + j] for j in range(m)] + [list(range(m))[::-1], list(range(m, 2 * m))]; flip = (s > 0) != back; pile.add(np.array(P).reshape(-1, 3), [x[::-1] for x in f] if flip else f)
def gable():
    k = Kit('6'); zt = FZ - .62; L = math.hypot(GW, PH); sn, cs = PH / L, GW / L; lw = .30
    tri = lambda z, d, e: [(-GW + e, YC), (GW - e, YC), (0, YC + PH * (1 - e / GW))]
    k.lapis.plate(tri(0, 0, .2), .10, (0, 0, zt - .10)); k.stone.plate(tri(0, 0, .15), .2, (0, 0, BZ + .0)); k.stone.plate(tri(0, 0, .15), .2, (0, 0, zt - .32))
    k.stone.box((0, YC + .012, (FZ + OUT + zt) / 2), (GW * 2 - .5, .03, FZ + OUT - zt)); k.gold.box((0, YC + .055, zt + .03), (GW * 2 - 1.6, .07, .05), .01)
    # three windows, golden light behind them
    k.lapis.plate(tri(0, 0, .95), .03, (0, .06, BZ - .03)); shield(k.gold, k.crimson, (0, YC + .78, BZ - .03), .52, PI); [rosette(k.gold, (s * 1.45, YC + .50, BZ - .035), .26, PI, 12) for s in (-1, 1)]; [rosette(k.gold, (s * 2.45, YC + .32, BZ - .035), .16, PI, 8) for s in (-1, 1)]
    glow = Pile()
    for x, w, h in ((0, .74, 1.16), (-1.46, .40, .64), (1.46, .40, .64)):
        y0 = YC + .09; glow.box((x, y0 + h / 2, zt - .005), (w, h, .02)); fr = .065 if x else .09
        for s in (-1, 1): k.gold.box((x + s * (w / 2 + fr / 2), y0 + h / 2, zt + .03), (fr, h + fr, .09), .012)
        k.gold.box((x, y0 + h + fr / 2, zt + .035), (w + fr * 2, fr, .10), .012); k.stone.box((x, y0 + h + fr * 1.45, zt + .05), (w + fr * 3.6, fr * .8, .15), .012)
        for j in range(1, 4 if x else 5): k.gold.box((x, y0 + h * j / (4 if x else 5), zt + .012), (w, .018, .02), .003)
        for j in (-1, 0, 1): k.gold.box((x + j * w / 4, y0 + h / 2, zt + .012), (.018, h, .02), .003)
    glow.make('6 gable windows', stuff('window light', (.10, .022, .004), .5, emit=(1., .42, .07), glow=NIGHT[0] * 1.3 + .12, hollow=0, bump=0))
    for i in range(-11, 12):  # stars in the blue
        for j in range(4):
            x = i * .36 + (.18 if j % 2 else 0); y = .34 + j * .36
            if y < rise(x) - .42 and abs(x) > .62 and not (1.08 < abs(x) < 1.78 and y < .95): rosette(k.gold, (x, YC + y, zt + .005), .045, 0, 6)
    # raking cornice: dentils, far eave, gilded gutter with palmettes
    o = OUT; slope(k.stone, [(-.62, -.30), (-.16, -.30), (-.10, -.26), (-.10, -.16), (.00, -.14), (.00, -.10), (o - .07, -.08), (o - .07, .03), (o - .04, .05), (o - .04, .08), (-.62, .08)], 0, GW - .02); slope(k.gold, [(o - .05, .075), (o - .015, .08), (o - .015, .105), (o - .05, .11)]); slope(k.gold, [(-.11, -.285), (-.085, -.28), (-.085, -.262), (-.11, -.255)], 0, GW - .8)
    slope(k.stone, [(-.62, .08), (o - .05, .08), (o - .03, .12), (o + .00, .19), (o + .035, .25), (o + .035, .285), (-.62, .285)]); slope(k.gold, [(o + .02, .275), (o + .050, .28), (o + .050, .31), (o + .0, .315)]); slope(k.stone, [(-.0, -.30), (OUT - .07, -.08), (OUT, .08), (OUT + .035, .285), (-.3, .285), (-.3, -.30)], back=True)
    for x in np.arange(.10, GW - .35, .128):
        for s in (-1, 1): k.stone.box((s * x, YC + rise(x) - .205, FZ - .06), (.078, .105, .10), .006)
    for x in np.arange(.30, GW - .15, .305):
        for s in (-1, 1): p = Pile(); palmette(p, (0, 0, 0), .15, 0, 7); a = -s * math.atan2(PH, GW); M = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]); k.gold.moved(p, (s * x, YC + rise(x) + .105, FZ + OUT + .005), M @ np.array([[1, 0, 0], [0, math.cos(.2), -math.sin(.2)], [0, math.sin(.2), math.cos(.2)]]))
    k.make('gable'); figures_in_gable(zt); roof(L, sn, cs)
def cast(name, parts, mats, places, angle=70):
    for p, (v, f) in parts.items():
        if len(f) and p in mats: copies(mesh(name + ' ' + p, v, f, mats[p], angle=angle), places)
def figures_in_gable(zt):
    F = figures(); G, M, S = goldcloth(), ivory(), skin(); hair = stuff('gilt hair', (.86, .44, .12), .32, 1., hollow=.9, hollowsize=.05, dirt=(.2, .08, .02)); y = YC + .025; z = FZ + .08; sz = .80
    k = Kit('6'); k.stone.box((0, y + .05, z + .02), (1.0, .10, .62), .02); k.gold.box((0, y + .05, z + .335), (.92, .03, .01), .003); k.stone.box((0, y + .03, z + .05), (GW * 2 - 1.5, .10, .52), .015); k.gold.box((0, y + .03, z + .312), (GW * 2 - 1.55, .03, .008), .002); k.make('gable base'); y += .08
    cast('6 artemis', F['artemis'], dict(skin=S, cloth=G, gold=GOLD(), hair=hair), [((0, y + .02, z + .02), .0, sz)]); w = dict(skin=S, cloth=M, gold=GOLD(), hair=hair)
    flip = np.diag([-1., 1, 1]); two = lambda x, t, s, dz=0., dy=0.: [((-x, y + dy, z + dz), turned(t), s), ((x, y + dy, z + dz), flip @ turned(t), s)]
    cast('6 gable stag', F['stag'], dict(body=GOLD()), [((-.98, y, z + .03), turned(.26), .57), ((.98, y, z + .03), flip @ turned(.26), .57)])
    cast('6 nymph', F['nymph'], w, two(1.98, .95, .60, .02)); cast('6 reclining', F['recline'], w, [((2.86, y, z + .02), turned(-.05), .60), ((-2.86, y, z + .02), flip @ turned(-.05), .60)])
    r, gs = Pile(), Pile()  # the seats they sit on, a fountain jar in each corner
    for s in (-1, 1): r.box((s * 1.95, y + .035, z + .0), (.66, .07, .46), .015); r.box((s * 1.99, y + .165, z - .03), (.36, .20, .36), .01); r.box((s * 1.99, y + .275, z - .03), (.42, .035, .42), .01); gs.box((s * 1.99, y + .25, z - .03), (.385, .02, .385), .004)
    gs.make('6 seat gold', GOLD())
    r.make('6 seats', ivory()); j = Pile(); 
    for s in (-1, 1): q = Pile().lathe([(.03, 0), (.05, .01), (.045, .03), (.10, .11), (.105, .16), (.06, .22), (.045, .25), (.065, .28), (.05, .285)], n=20); a = s * 1.35; j.moved(q, (s * 3.72, y + .085, z + .05), np.array([[math.cos(a), math.sin(a), 0], [-math.sin(a), math.cos(a), 0], [0, 0, 1]]))
    j.make('6 jars', GOLD())
def roof(L, sn, cs):
    k = Kit('6'); z0, z1 = BZ - OUT, FZ + .02; n = 9; rows = np.linspace(0, GW - .04, n + 1); t = k.tile
    for s in (-1, 1):  # flat tiles in courses, each lying on the next one down
        for i, (a, b) in enumerate(zip(rows, rows[1:])):
            P = [(s * a, YC + rise(a) + .24, z0), (s * (b + .04), YC + rise(b + .04) + .285, z0), (s * (b + .04), YC + rise(b + .04) + .24, z0), (s * a, YC + rise(a) + .10, z0)]; v = np.array(P + [(x, y, z1) for x, y, _ in P]); f = [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7], [0, 3, 2, 1], [4, 5, 6, 7]]; t.add(v, f if s > 0 else [x[::-1] for x in f])
        t.box((s * GW * .5, YC + .1, (z0 + z1) / 2), (.1, .1, .1))
    k.tile.tube([(0, YC + PH + .27, z0), (0, YC + PH + .27, z1)], .085, 10); k.make('roof')
    q = Pile()  # one line of cover tiles, from ridge to eaves, with its palmette at the end
    for a, b in zip(rows, rows[1:]): q.tube([(a, YC + rise(a) + .245, 0), (b + .03, YC + rise(b + .03) + .290, 0)], [.040, .052], 8)
    o = q.make('6 cover tiles', bpy.data.materials['roof marble']); zs = np.linspace(z0 + .12, z1 - .25, 19); pl = [((0, 0, z), 0, 1) for z in zs] + [((0, 0, z), np.diag([-1., 1, 1]), 1) for z in zs]; copies(o, pl)
    q = Pile(); palmette(q, (0, 0, 0), .26, PI / 2, 7); o = q.make('7 antefix', GOLD()); copies(o, [((GW - .02, YC + .24, z), 0, 1) for z in zs] + [((-GW + .02, YC + .24, z), PI, 1) for z in zs])
    q = Pile(); palmette(q, (0, 0, 0), .24, 0, 7); q = q.make('7 ridge palmette', GOLD()); copies(q, [((0, YC + PH + .32, z), PI / 2, 1) for z in np.linspace(z0 + .5, z1 - .6, 9)])
    k = Kit('6')  # gutter along the eaves, with lions' heads that spout the rain
    for s in (-1, 1): k.stone.box((s * (GW - .005), YC + .12, (z0 + z1) / 2), (.07, .24, z1 - z0), .012); k.gold.box((s * (GW + .02), YC + .235, (z0 + z1) / 2), (.05, .025, z1 - z0), .006)
    k.make('gutter'); o = borrow('lion_head', GOLD(), .26, 1700); o.name = o.data.name = '7 lion head'; lz = [FZ + OUT - .22] + list(np.linspace(1.3, BZ + .1, 6)); copies(o, [((s * (GW + .03), YC + .01, z), s * PI / 2, 1) for z in lz for s in (-1, 1)] + [((s * (GW - .16), YC + .03, FZ + OUT + .03), 0, 1) for s in (-1, 1)])
# ---------------------------------------------------------------- gold
def crown():
    k = Kit('7'); zf = FZ + .16; g = k.gold; ya = YC + PH + .29; k.stone.box((0, ya + .05, zf), (.62, .22, .50), .02); g.box((0, ya + .165, zf), (.66, .03, .54), .008)
    b = ya + .18  # over the middle: a great palmette on scrolls, the crescent of the moon over it
    for s in (-1, 1):
        a = np.linspace(0, 4.4 * PI, 54); r = .215 * np.exp(-.17 * a); g.tube(np.stack([s * (.30 - r * np.cos(a)), b + .17 + r * np.sin(a), np.full(54, zf + .02)], -1), np.maximum(r * .2, .014), 8); leaf_curl(g, (s * .10, b, zf + .03), s * .5, .10, .30, .16)
    palmette(g, (0, b + .12, zf + .03), 1.0, 0, 11); a = np.linspace(-2.25, 2.25, 40); c = b + 1.06; g.tube(np.stack([.20 * np.sin(a), c - .20 * np.cos(a) + .03, np.full(40, zf + .05)], -1), .042 * np.cos(a / 2.3 * 1.5).clip(.10) ** .8, 10); g.ball((0, c + .03, zf + .05), .055, 14)
    for s in (-1, 1): k.stone.box((s * (GW - .30), YC + .38, zf), (.50, .34, .52), .02); g.box((s * (GW - .30), YC + .56, zf), (.54, .03, .56), .008); rosette(g, (s * (GW - .30), YC + .40, zf + .262), .10)
    k.make('acroteria'); w = Pile(); wing(w, 1, .72, .95); q = w.make('7 wing', goldcloth(), angle=50); nz = (GW - .30); ny = YC + .575; pl = []
    for s in (-1, 1): pl += [((s * nz + .05, ny + .78, zf - .08), turned(.35), 1), ((s * nz - .05, ny + .78, zf - .08), turned(-.35) @ np.diag([-1., 1, 1]), 1)]
    copies(q, pl); cast('7 victory', figures()['nike'], dict(skin=goldcloth(), cloth=goldcloth(), gold=GOLD(), hair=GOLD()), [((-nz, ny, zf), 0., .62), ((nz, ny, zf), np.diag([-1., 1, 1]), .62)])
def fire(at, h, seed=0, name='7 fire'):
    """Tongues of flame: gold at the root, red at the tips."""
    m = MATS.get('fire')
    if not m:
        m = stuff('fire', (0, 0, 0), 1., emit=(1, .3, .02), glow=1., hollow=0, bump=0); n = N(m); b = n.n['Principled BSDF']; c = n('VertexColor', layer_name='heat'); n.to(b.inputs['Emission Color'], c.outputs[0]); b.inputs['Emission Strength'].default_value = 1.5 if NIGHT[0] else 2.; b.inputs['Specular IOR Level'].default_value = 0.
    r = np.random.default_rng(seed); o = Pile(); heat = []
    for i in range(11):
        a = i * 2.4; d = h * .24 * (i / 11) ** .6; k = h * (1. if i == 0 else r.uniform(.42, .85)) * (1 - .35 * d / (h * .24)); t = np.linspace(0, 1, 13); w = h * .13 * np.clip(t / .22, .25, 1) ** .7 * (1 - t) ** .75 + .002; sw = .09 * h * t; o.tube(np.stack([d * math.sin(a) * (1 - .5 * t) + sw * np.sin(t * 5 + a * 2), k * t, d * math.cos(a) * (1 - .5 * t) + sw * np.cos(t * 4.4 + a)], -1), w, 9); q = np.repeat(t, 9); heat.append(np.stack([1. - .25 * q, .44 * (1 - q) ** 1.5 + .085, .02 * (1 - q) ** 3], -1))
    x = mesh(name, np.concatenate(o.v), o.f, m, colours=dict(heat=np.concatenate(heat))); x.visible_shadow = False; return place(x, at)
def outside(zs):
    """The altar with its fire, the golden stags, braziers and hanging lamps."""
    STW = 2.38; F = figures(); o = bpy.data.objects['6 gable stag body'].copy(); o.name = '7 great stag'; bpy.context.scene.collection.objects.link(o); copies(o, [((-STW, .79, zs - .42), turned(-.62), .92), ((STW, .79, zs - .42), np.diag([-1., 1, 1]) @ turned(-.62), .92)])
    k = Kit('7'); z = min(zs + .62, 4.62); g = k.gold
    k.stone.box((0, .06, z), (1.50, .12, .76), .015); k.stone.box((0, .36, z), (1.20, .50, .54), .012); k.stone.sweep([(0, 0), (.03, .01), (.08, .06), (.08, .11), (0, .11)], [(x, .60, z + d) for x, d in ((-.60, .27), (.60, .27), (.60, -.27), (-.60, -.27))], True); k.stone.box((0, .655, z), (1.20, .11, .54)); g.sweep([(0, 0), (.03, .01), (.03, .03), (0, .04)], [(x, .125, z + d) for x, d in ((-.60, .27), (.60, .27), (.60, -.27), (-.60, -.27))], True); g.box((0, .715, z), (1.30, .02, .64), .005)
    for s in (-1, 1): a = np.linspace(0, 3.6 * PI, 34); r = .10 * np.exp(-.18 * a); g.tube(np.stack([s * (.52 - r * np.sin(a)), .735 + .085 + r * np.cos(a) - .0, np.full(34, z + .24)], -1), np.maximum(r * .22, .009), 7); k.stone.box((s * .54, .80, z), (.16, .14, .50), .03)
    a = np.linspace(0, PI, 15); 
    for c in (-.38, 0., .38): g.tube(np.stack([c - .19 * np.cos(a), .52 - .11 * np.sin(a), np.full(15, z + .285 + .01)], -1), .016 + .012 * np.sin(a), 7)  # garlands
    for c in (-.57, -.19, .19, .57): rosette(g, (c, .53, z + .275), .060, 0, 8)
    k.bronze.lathe([(.16, .72), (.30, .78), (.34, .84), (.30, .85), (.1, .80)], (0, 0, z), 28); k.make('altar')
    t = Pile(); tripod(t, (0, 0, 0), 1.25, .30); o = t.make('7 brazier', GOLD()); W = X1 + .30; spots = [(-XS[2] + .48, Y0, ZF - .5), (XS[2] - .48, Y0, ZF - .5)]; yard = [(-4.45, 0, 3.55), (4.45, 0, 3.55)]; copies(o, [((x, y, z_), 0, 1.0) for x, y, z_ in yard] + [((x, y, CF + .42), 0, .9) for x, y, z_ in [(-1.62, Y0, 0), (1.62, Y0, 0)]])
    fire((0, .80, z), .78, 1); [fire((x, 1.17, z_), .62, 2 + i) for i, (x, y, z_) in enumerate(yard)]; [fire((x, Y0 + 1.06, CF + .42), .50, 5 + i) for i, x in enumerate((-1.62, 1.62))]
    # hanging lamps in the walk between the two rows
    l = Pile(); l.tube([(0, 0, 0), (0, -.55, 0)], .008, 5); l.lathe([(.015, -.78), (.05, -.76), (.12, -.68), (.15, -.62), (.15, -.60), (.10, -.60)], n=20); [l.tube([(.14 * math.sin(i * 2.094), -.61, .14 * math.cos(i * 2.094)), (0, -.42, 0)], .006, 5) for i in range(3)]; l.ball((0, -.80, 0), .03, 8); lx = [0] + [s * (a + b) / 2 for a, b in zip(XS, XS[1:]) for s in (-1, 1)]; spots = [(x, YE + .2 - .25, (ZF + ZS[1]) / 2) for x in lx]; copies(l.make('7 hanging lamp', GOLD()), [(p, 0, 1.15) for p in spots]); b = Pile().ball((0, 0, 0), (.085, .06, .085), 12).make('7 lamp light', stuff('lamp light', (0, 0, 0), 1., emit=(1., .42, .07), glow=3.5, hollow=0, bump=0)); copies(b, [((x, y - .66, z_), 0, 1) for x, y, z_ in spots]); return z, yard, spots
def evening(z, yard, spots, night):
    k = 2.6 if night else .45
    for x, y, q in spots: lamp((x, y - .95, q), 26 * k, (1., .50, .17), .10)
    lamp((0, 1.35, z + .15), 42 * k, (1., .42, .12), .2); [lamp((x, 1.75, q), 40 * k, (1., .42, .12), .2) for x, _, q in yard]; [lamp((x, Y0 + 1.5, CF + .55), 30 * k, (1., .45, .14), .15) for x in (-1.62, 1.62)]; [lamp((s * (CX + .75), Y0 + 3.6, q), 34 * k, (1., .50, .17), .2) for s in (-1, 1) for q in (-1.1, -2.9)]; [lamp((x, YC + .5, FZ - .42), 7 * k, (1., .55, .2), .08) for x in (-1.2, 1.2)]; [lamp((x, YC + .20, FZ + .42), (11 if night else 2.5), (1., .58, .24), .06) for x in (-2.9, -1.5, -.45, .45, 1.5, 2.9)]
    if night: [lamp((x, .45, 3.35), 24, (1., .55, .24), .25) for x in (-3.3, 3.3)]
# ---------------------------------------------------------------- the country round it
def setting():
    def hgt(x, z): d = np.clip((np.hypot(x * .75, z + 2) - 12) / 45, 0, 1); return -.03 + d ** 1.4 * 17 * fbm(x + 30, z + 75, 26., 8) * (z < 6) + (fbm(x, z, 5., 5) - .5) * .25 * np.clip((np.hypot(x, z) - 8) / 4, 0, 1)
    at = lambda x, z: float(hgt(np.array([float(x)]), np.array([float(z)]))[0]); ground(hgt, sward('lawn', (.21, .25, .065)), 75, 360, -95, 40); r = np.random.default_rng(4); q = cypress(7., 1); pl = []
    for x, z in [(s * (6.6 + i * 1.5), -3.2 - i * 1.3) for s in (-1, 1) for i in range(7)] + [(r.uniform(-45, 45), r.uniform(-50, -16)) for _ in range(60)]: pl.append(((x, at(x, z) - .1, z), r.random() * 6, r.uniform(.75, 1.15)))
    copies(q, pl); t = borrow('island_tree_02', None, 4.6); copies(t, [((x, at(x, z), z), r.random() * 6, r.uniform(.7, 1.1)) for x, z in ((-8.4, .5), (8.8, .2), (-13, -3), (13.5, -3.5), (-10, -14), (9, -15), (19, -13), (-20, -14))])
    k = Pile(); d = Pile(); rng = np.random.default_rng(1)  # the sacred way
    for i in range(7):
        for j in range(16): x, z = (i - 3) * .92, 3.5 + j * .92; (d if (i in (0, 6)) else k).box((x, -.02 + rng.uniform(-.006, .006), z), (.90, .10, .90), .015)
    k.make('way', white()); d.make('way edge', stuff('dark stone', (.045, .060, .105), .22, tex='marble_01', size=2., texmix=.8, coat=.5))
def build(look='living', land=True, night=False):
    NIGHT[0] = float(night); zs = platform(); columns(); cella(); ceiling(); entablature(); gable(); crown(); z, yard, spots = outside(zs); lights(); evening(z, yard, spots, night); count(); print('front edge', round(z + .38, 2))
    if land: setting()
def count():
    seen = {}; al = 0
    for o in bpy.data.objects:
        if o.type == 'MESH': n = sum(len(p.vertices) - 2 for p in o.data.polygons) if o.data.name not in seen else seen[o.data.name]; seen[o.data.name] = n; al += n
    print('triangles of the wonder: all', al, 'different', sum(seen.values())); print('largest', sorted(((n, k) for k, n in seen.items()), reverse=True)[:40])
VIEWS = dict(front=((-2.6, 3.2, 30.), (0, 6.15, 0), 28.5), hero=((-4.3, 1.35, 19.6), (.20, 5.95, 0), 41.5), close=((-3.6, 7.5, 9.4), (-.95, 8.95, 2.0), 32), drum=((-2.6, 2.6, 6.4), (-1.7, 2.9, 1.8), 34), side=((-15., 9., -19.), (0, 5.4, -1), 34), door=((-.9, 3.0, 8.5), (0, 3.9, -1), 30))
if __name__ == '__main__':
    import argparse; a = argparse.ArgumentParser(); a.add_argument('--view', default='hero'); a.add_argument('--light', default='gold'); a.add_argument('--w', type=int, default=640); a.add_argument('--h', type=int, default=800); a.add_argument('--s', type=int, default=16); a.add_argument('--look', default='living'); a.add_argument('--bare', action='store_true'); a.add_argument('--out', default=''); a.add_argument('--turn', type=float, default=120.); o = a.parse_args()
    start(); light(o.light, **dict(night=dict(power=.30, strength=.075), gold=dict(turn=o.turn, strength=.52)).get(o.light, {})); t = time.time(); build(o.look, not o.bare, o.light in ('night', 'dusk')); print('built', round(time.time() - t, 1), 's')
    for v in [x for x in o.view.split(',') if x in VIEWS]: camera(*VIEWS[v]); f = o.out or f'out/ephesus-{v}-{o.light}.png'; picture(f, o.w, o.h, o.s); bloom(f)
