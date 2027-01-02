"""The Great Pyramid of Giza on the day it was finished: polished white casing, a capstone of electrum with a winged sun, and before it a gate temple with lotus columns, golden colossi, sphinxes and obelisks.
What is built in which of the seven levels (names of the meshes):
 1  podium, podium paint, podium gold, stair          the platform with its niches, and the processional stair
 2  core 1..4, casing 1..4                            the first four of twelve courses (the core goes up first, the casing closes it)
 3  core 5..8, casing 5..8
 4  core 9..12, casing 9..12
 5  frieze *, capstone *                              lapis band, electrum capstone, winged suns
 6  temple *, lotus column, door *, flags *           gate towers, colonnades, painted cornices
 7  king *, throne *, sphinx *, obelisk *, brazier *, flame, people
"""
from orn import *; from human import unit
HB, ZC, Y0, HT, IND = 4.4, -.80, .90, 8.1, .26   # half the foot, middle, platform height, height, how far the faces are hollowed (the real one has eight sides too)
C0, C1 = .735, .795                              # where the casing ends and the capstone begins (share of the height)
TIER, NC = 12, 4                                 # twelve courses as in the game, each of four rows of blocks
NIGHT = False
V = lambda *a: np.array(a, float)
# ---------------------------------------------------------------- stuff
WHITE = lambda: stuff('casing', (1, 1, 1), .20, 0., 'marble_01', 3.2, .25, .04, .03, .12, .08, coat=.6, attr='c', tone=.06, dirt=(.55, .38, .22))
STONE = lambda: stuff('limestone', (.90, .82, .68), .42, 0., 'marble_01', 2.0, .6, .14, .02, .75, .25, worn=(.97, .93, .85), rounded=.008, coat=.1, dirt=(.48, .30, .15))
CORE = lambda: stuff('core', (.66, .48, .28), .85, 0., 'white_sandstone_blocks_02', 1.2, .6, .4, .03, .7, .2, dirt=(.4, .25, .12))
PAINT = lambda: stuff('paint', (1, 1, 1), .36, 0., bump=.08, fine=.01, hollow=.6, hollowsize=.10, attr='c', tone=.14, coat=.3, dirt=(.35, .22, .14))
GRANITE = lambda: stuff('granite', (.40, .135, .085), .20, 0., 'marble_01', .7, .7, .06, .008, .5, .12, tone=.35, coat=.6, dirt=(.4, .25, .2))
DIORITE = lambda: stuff('diorite', (.030, .042, .045), .20, 0., 'marble_01', .5, .5, .05, .008, .5, .12, tone=.4, coat=.7)
ELEC = lambda: stuff('electrum', (1., .66, .24), .15, 1., bump=.06, fine=.05, hollow=.65, hollowsize=.10, dirt=(.42, .17, .03), tone=.08, emit=(1., .43, .07), glow=.58 if NIGHT else .22)
SUN = lambda: stuff('sun', (.52, .030, .006), .2, 0., bump=0, hollow=0, coat=.8, emit=(1., .24, .02), glow=1.1 if NIGHT else .12)
GLOW = lambda: stuff('inner light', (.9, .5, .2), .8, 0., bump=0, hollow=0, emit=(1., .30, .035), glow=1.7 if NIGHT else .55)
CRE, BLU, RED, TUR, GRN, OCH, BLK = (.86, .78, .62), (.018, .085, .42), (.50, .035, .025), (.02, .40, .42), (.05, .26, .09), (.82, .42, .08), (.02, .02, .025)
class Tint(Pile):
    """A pile whose pieces have colours of their own."""
    def __init__(o): super().__init__(); o.c = []; o.now = CRE
    def add(o, v, f): super().add(v, f); o.c.append(np.tile(np.array(o.now, float), (len(o.v[-1]), 1))); return o
    def of(o, c): o.now = c; return o
    def moved(o, other, at=(0, 0, 0), turn=0., size=1.):
        R = spin(turn) if np.isscalar(turn) else np.asarray(turn); Pile.add(o, np.concatenate(other.v) * size @ R.T + np.array(at, float), other.f); o.c.append(np.concatenate(other.c) if isinstance(other, Tint) else np.tile(np.array(o.now, float), (sum(map(len, other.v)), 1))); return o
    def make(o, name, mat, smooth=True, angle=35): return mesh(name, np.concatenate(o.v), o.f, mat, smooth, angle, colours=dict(c=np.concatenate(o.c)))
def spin(t): return np.array([[math.cos(t), 0, math.sin(t)], [0, 1, 0], [-math.sin(t), 0, math.cos(t)]])
# ---------------------------------------------------------------- the pyramid
SL = math.hypot(HB, HT); OUT, UPN = HT / SL, HB / SL   # the face leans back
def on(side, u, h, off=0.):
    """A point of face `side` (0 front, 1 right, 2 back, 3 left): u = -1..1 across, h = 0..1 up, off = out of the face."""
    u, h, off = np.broadcast_arrays(np.asarray(u, float), h, off); w = HB * (1 - h); P = np.stack([u * w, Y0 + HT * h + off * UPN, w - IND * (1 - np.abs(u)) * np.clip((C1 - h) / C1, 0, 1) + off * OUT], -1); return P @ spin(side * PI / 2).T + V(0, 0, ZC)
def casing():
    rng = np.random.default_rng(7); rows = np.cumsum(np.r_[0, rng.uniform(.85, 1.15, TIER * NC)]); rows = rows / rows[-1] * C0
    for t in range(TIER):
        P = Tint(); K = Tint(); K.of((.80, .72, .60))
        for j in range(t * NC, t * NC + NC):
            h0, h1 = rows[j], rows[j + 1]; w = HB * 2 * (1 - h0); low = np.clip(1 - h0 / .10, 0, 1); gh = .0022 / HT
            for s in range(4):
                K.add(on(s, V(-1, 0, 1, 1, 0, -1), V(h0, h0, h0, h1, h1, h1), -.010), [[0, 1, 4, 5], [1, 2, 3, 4]]); n = max(3, round(w / .30)); e = np.linspace(-1, 1, n + 1); e[1:-1] += rng.uniform(-.28, .28, n - 1) * 2 / n; e[np.argmin(np.abs(e))] = 0.
                for u0, u1 in zip(e[:-1], e[1:]):
                    gu = .0022 / (HB * (1 - h0)); be = .0042 + .010 * low * rng.random(); bu, bh = be / (HB * (1 - h0)), be / HT; a0, a1 = u0 + gu * (u0 > -1), u1 - gu * (u1 < 1); b0, b1 = h0 + gh, h1 - gh; o0 = rng.normal(0, .0016) + .0; dz = rng.normal(0, .0016, 4) * (1 + low * 2)
                    Q = [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]; I = [(a0 + bu * (u0 > -1), b0 + bh), (a1 - bu * (u1 < 1), b0 + bh), (a1 - bu * (u1 < 1), b1 - bh), (a0 + bu * (u0 > -1), b1 - bh)]; off = list(o0 + dz)
                    if rng.random() < .55 * low ** .7 and abs(u0) < .98:  # a broken corner at the foot
                        k = rng.integers(0, 4); c = rng.uniform(.03, .09); du, dh = c / (HB * (1 - h0)), c * .7 / HT; sx = 1 if k in (0, 3) else -1; sy = 1 if k < 2 else -1; x, y = I[k]; x1 = (x + sx * min(du, (a1 - a0) * .5), y); y1 = (x, y + sy * min(dh, (b1 - b0) * .6)); m = ((x1[0] + y1[0]) / 2 + 0 * sx, (x1[1] + y1[1]) / 2); new = [y1, m, x1] if k in (0, 2) else [x1, m, y1]; I = I[:k] + new + I[k + 1:]; Q = Q[:k] + [Q[k]] * 3 + Q[k + 1:]; off = off[:k] + [off[k] - .002, off[k] - .010, off[k] - .002] + off[k + 1:]
                    n_ = len(I); q = np.array(Q + I); v = on(s, q[:, 0], q[:, 1], np.r_[np.full(n_, -.0065), off]); g = rng.normal(1, .030); warm = rng.random(); sand = low ** 1.5 * .30 * rng.uniform(.5, 1.2); c = V(.955, .935, .895) * g * (1 - .05 * warm * V(0, .4, 1.)); c = c * (1 - sand) + V(.72, .52, .31) * sand; P.of(np.clip(c, 0, .97)); P.add(v, [[i, (i + 1) % n_, n_ + (i + 1) % n_, n_ + i] for i in range(n_)] + [[n_ + i for i in range(n_)]])
        mesh_ = P.make(f'casing {t + 1}', WHITE(), False); K.make(f'casing bed {t + 1}', PAINT(), False)
        C = Pile(); h0, h1 = rows[t * NC], rows[t * NC + NC]; hw = HB * (1 - h1) - .17 - IND * (1 - h0); y0, y1 = Y0 + HT * h0, Y0 + HT * h1; n = max(2, round(2 * hw / .62))
        for s in range(4):
            for i in range(n): C.add(*blk(on_core(s, -hw + (i + .5) * 2 * hw / n, (y0 + y1) / 2, hw - .17), (2 * hw / n - .012, y1 - y0 - .012, .34), s * PI / 2, .02))
        C.make(f'core {t + 1}', CORE())
def on_core(s, x, y, z): return spin(s * PI / 2) @ V(x, y, z) + V(0, 0, ZC)
def blk(c, s, t=0., b=.012): q = Pile().box(c, s, b, t); return q.v[0], q.f
def sunwing(o, span, high=.34, tint=None, rows=((15, 1., .050), (13, .62, .042), (11, .34, .034))):
    """One wing of the winged sun, to +x, in the x-y plane, root at the origin: three tiers of feathers under a bowed arm."""
    a = np.linspace(0, 1, 20); bone = np.stack([span * a * .80, span * (.16 * np.sin(a * 2.2)), 0 * a], -1); o.tube(bone, span * (.050 - .028 * a), 8, flat=.7, side=(0, 0, 1))
    for k, (n, L, w) in enumerate(rows):
        q = tint.of((BLU, TUR, RED)[k]) if tint else o
        for i in range(n): t = (i + .5) / n; j = V(*[np.interp(t, a, bone[:, m]) for m in range(3)]); g = -1.50 + 1.28 * t ** 1.5; l = span * L * (high + .24 * t ** 2); feather(q, j + [0, 0, .010 * span * k], j + [math.cos(g) * l, math.sin(g) * l, .010 * span * k + .008 * span], w * span, 6)
def cobra(o, c, s, turn=0., disc=None):
    q = Pile(); u = np.linspace(0, 1, 14); q.tube(np.stack([0 * u, u * .82, .10 * np.sin(u * 4.6) + .06 * u], -1), np.interp(u, [0, .2, .5, .78, .9, 1], [.10, .11, .19, .11, .085, .05]), 8, flat=.42, side=(0, 0, 1)); q.ball((0, .84, .10), (.075, .06, .13), 8); o.moved(q, c, turn, s)
    if disc is not None: q = Pile().ball((0, 1.03, .05), (.15, .15, .05), 12); disc.moved(q, c, turn, s)
def disc(o, c, r, d=.3, turn=0., n=28): a = np.linspace(0, 2 * PI, n, endpoint=False); q = Pile(); pr = [(1, 0), (1, .5), (.9, .8), (.6, 1.), (.02, 1.08)]; q.add(np.concatenate([np.stack([r * k * np.cos(a), r * k * np.sin(a), np.full(n, z * d * r)], -1) for k, z in pr]), [[j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i] for j in range(4) for i in range(n)] + [[4 * n + i for i in range(n)]]); return o.moved(q, c, turn)
GL = None
def signs():
    """Ornaments that look like picture signs but say nothing: each about 1 x 1, raised."""
    L = []; T = lambda p, r, **k: Pile().tube([(x, y, .03) for x, y in p], r, 6, **k)
    def both(*q): o = Pile(); [o.moved(x) for x in q]; return o
    ring = lambda r, c=(0, 0), w=.06: T([(c[0] + r * math.cos(a), c[1] + r * math.sin(a)) for a in np.linspace(0, 2 * PI, 17)], w)
    L.append(both(ring(.36), Pile().ball((0, 0, .03), (.13, .13, .06), 8))); L.append(both(*[T([(x, .10 * (-1) ** i + d) for i, x in enumerate(np.linspace(-.46, .46, 9))], .05) for d in (-.22, .05, .32)][:2]))
    L.append(T([(0, -.48), (0, -.1), (.02, .2), (.10, .48)], [.05, .10, .15, .03])); L.append(both(T([(-.42, .05), (-.15, .26), (.15, .26), (.44, .05)], .05), T([(-.42, .05), (-.1, -.12), (.2, -.1), (.44, .05)], .04), Pile().ball((0, .07, .03), (.13, .13, .06), 8), T([(.0, -.1), (-.08, -.42)], .04)))
    L.append(both(T([(-.40, -.42), (-.20, -.05), (.0, .18), (.16, .34)], [.03, .13, .17, .08]), Pile().ball((.20, .36, .03), (.11, .11, .07), 8), T([(.26, .36), (.42, .30)], [.05, .01]), T([(.02, -.02), (.06, -.44), (.22, -.46)], .035), T([(-.1, -.06), (-.1, -.44), (.06, -.46)], .035)))
    L.append(both(T([(-.40, -.2), (-.3, .08), (0, .2), (.3, .08), (.40, -.2)], .07), T([(-.44, -.22), (.44, -.22)], .05))); L.append(both(ring(.17, (0, .28), .055), T([(0, .1), (0, -.48)], .07), T([(-.30, .02), (.30, .02)], .07)))
    L.append(both(Pile().ball((0, 0, .03), (.22, .30, .09), 10), *[T([(s * .15, y), (s * .38, y + .12), (s * .40, y + k)], .035) for s in (-1, 1) for y, k in ((.16, .3), (-.02, -.05), (-.2, -.2))])); L.append(both(*[T([(x, -.4), (x, .4)], .055) for x in (-.28, 0, .28)])); L.append(both(T([(0, -.48), (0, .1)], .05), *[T([(0, .0), (k * .17, .28), (k * .30, .46)], [.05, .08, .01]) for k in (-1, -.35, .35, 1)]))
    return L
def write(o, rng, c0, du, dv, nu, nv, s, R, lean=None, skip=0.):
    """Rows of signs: first place, steps across and up, how many, size, turn matrix."""
    global GL; GL = GL or signs(); last = -1
    for i in range(nu):
        for j in range(nv):
            if rng.random() < skip: continue
            k = rng.integers(len(GL)); k = (k + 1) % len(GL) if k == last else k; last = k; o.moved(GL[k], V(*c0) + np.array(du) * i + np.array(dv) * j, R, s)
LEAN = np.stack([V(1, 0, 0), V(0, OUT, -UPN), V(0, UPN, OUT)], 1)   # turns the x-y plane into the plane of the front face
def crown():
    rng = np.random.default_rng(3); g, lp, el, su_ = Pile(), Pile(), Pile(), Pile(); y = lambda h: Y0 + HT * h; w = lambda h: HB * (1 - h); R90 = lambda k: spin(k * PI / 2)
    def ring(o, h, prof): a = w(h); o.sweep(prof, [(a, y(h), ZC + a), (a, y(h), ZC - a), (-a, y(h), ZC - a), (-a, y(h), ZC + a)], True)
    ring(g, C0, [(-.10, -.02), (.02, -.02), (.055, .0), (.065, .03), (.055, .06), (.02, .08), (-.10, .09)]); ring(lp, C0 + .008, [(-.06, 0), (.012, 0), (.012 - .375 * HB / HT, .375), (-.3, .375)]); ring(g, C0 + .047, [(-.10, -.01), (.03, -.01), (.06, .01), (.07, .035), (.06, .06), (.03, .08), (-.10, .09)])
    q = Pile(); hh = C0 + .0285; n = round(2 * w(hh) * .92 / .24); write(q, rng, V(-(n - 1) * .12, y(hh), ZC + w(hh) + .012), (.24, 0, 0), (0, 0, 0), n, 1, .225, LEAN); o = q.make('frieze signs', GOLD(), angle=None)
    for k in range(1, 4): x = o.copy(); bpy.context.scene.collection.objects.link(x); place(x, V(0, 0, ZC) - R90(k) @ V(0, 0, ZC), k * PI / 2)
    g.make('frieze gold', GOLD()); lp.make('frieze lapis', LAPIS())
    # the capstone: a slightly larger pyramid with a plain polished border, a sunk field, a winged sun and rays
    b = w(C1) + .075; yb = y(C1) + .035; H = (y(1) + .17) - yb; sl = math.hypot(b, H); up1 = V(0, H / sl, -b / sl); n1 = V(0, b / sl, H / sl); L = np.stack([V(1, 0, 0), up1, n1], 1); o0 = V(0, yb + .07, ZC + b)
    el.box((0, y(C1) + .01, ZC), (2 * w(C1) + .02, .10, 2 * w(C1) + .02), .01); el.sweep([(-.3, 0), (.0, 0), (.02, .02), (.02, .05), (0, .07), (-.3, .07)], [(b, yb, ZC + b), (b, yb, ZC - b), (-b, yb, ZC - b), (-b, yb, ZC + b)], True); tip = V(0, yb + .07 + H, ZC); c = [V(sx * b, yb + .07, ZC + sz * b) for sx, sz in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
    el.add(np.array(c + [tip]), [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]]); el.make('capstone', ELEC(), True, 20)
    r = Pile(); T = lambda p: o0 + L @ V(*p); hw = lambda v: b * (1 - v / sl)
    for m, t_ in ((.045, .020), (.10, .011)): r.tube([T((-hw(m * 1.0) + m * 1.9, m, .004)), T((hw(m) - m * 1.9, m, .004)), T((0, sl - m * 4.2, .004)), T((-hw(m) + m * 1.9, m, .004))], t_, 6)
    s0 = V(0, .46, 0); q = Pile()
    for i in range(23):  # rays that fan up from the sun
        a = (i - 11) * .115; d = V(math.sin(a), math.cos(a)); v1 = (hw(.46) - .13) / max(abs(d[0]) + d[1] * b / sl, 1e-6); l0, l1 = .17, v1 * (.97 if i % 2 == 0 else .72); 
        if l1 > l0 + .04: t = np.linspace(l0, l1, 6); q.tube(np.stack([d[0] * t, .46 + d[1] * t, np.full(6, .004)], -1), .024 * (1 - (t - l0) / (l1 - l0)) ** .7 + .004, 6, flat=.5, side=(0, 0, 1))
    ct = Tint(); cw = Tint()
    for h in (-1, 1):
        W, C = Pile(), Tint(); sunwing(W, .47, .42, C); C.v = [v * V(h, 1, 1) for v in C.v]; C.f = [f[::h] for f in C.f]; cw.moved(C, (h * .075, .43, .014)); W.v = [v * V(h, 1, 1) for v in W.v]; W.f = [f[::h] for f in W.f]; q.moved(W, (h * .075, .43, .022))
    a = np.linspace(0, 2 * PI, 33); q.tube(np.stack([.105 * np.cos(a), .46 + .105 * np.sin(a), np.full(33, .025)], -1), .018, 8); [cobra(q, (h * .135, .375, .035), .15) for h in (-1, 1)]
    for i in range(13): x = (i - 6) * .115; q.tube([(x, .125, .0), (x, .17, .01), (x, .215, .004)], [.018, .036, .006], 6, flat=.5, side=(0, 0, 1))
    r.moved(q, o0, L); o = r.make('capstone relief', ELEC(), angle=None); s = Pile(); q = Pile(); disc(q, (0, .46, .018), .098, .30); s.moved(q, o0, L); p = s.make('capstone sun', SUN(), angle=None)
    ct.moved(cw, o0, L); c_ = ct.make('capstone wings', PAINT(), angle=None)
    for m in (o, p, c_):
        for k in range(1, 4): x = m.copy(); bpy.context.scene.collection.objects.link(x); place(x, V(0, 0, ZC) - R90(k) @ V(0, 0, ZC), k * PI / 2)
# ---------------------------------------------------------------- mouldings of Egypt
def cavetto(t, g, a, b, y, h, out, nn, rib=.052):
    """The hollow cornice: painted leaves side by side, a round staff below, a flat edge above. From a to b (x, z), nn = outward."""
    a, b, nn = V(*a), V(*b), V(*nn); L = np.linalg.norm(b - a); d = (b - a) / L; n = max(2, round(L / rib)); u = np.linspace(0, 1, 7); pr = [(out * (1 - math.cos(x * PI / 2)) , h * .78 * math.sin(x * PI / 2) ** .9) for x in u]
    E = lambda s, o_: L / 2 + (s - L / 2) * (1 + 2 * o_ / L)   # spreads towards the corners, so that two sides meet in a mitre
    P3 = lambda s, o_, y_: P4(E(s, max(o_, 0.)), o_, y_)
    P4 = lambda s, o_, y_: V(a[0] + d[0] * s + nn[0] * o_, y + y_, a[1] + d[1] * s + nn[1] * o_); cols = (BLU, CRE, RED, CRE, TUR, CRE); flip = (d[0] * nn[1] - d[1] * nn[0]) < 0
    for i in range(n):
        t.of(cols[i % 6]); s0, s1 = i * L / n + .003, (i + 1) * L / n - .003; m = (s0 + s1) / 2; P = []
        for o_, y_ in pr: P += [P3(s0, o_, y_), P3(m, o_ + .010, y_), P3(s1, o_, y_)]
        F = [f for j in range(6) for f in ([j * 3, j * 3 + 1, j * 3 + 4, j * 3 + 3], [j * 3 + 1, j * 3 + 2, j * 3 + 5, j * 3 + 4])]; t.add(P, [f[::-1] for f in F] if flip else F)
    c = (a + b) / 2; ang = math.atan2(nn[0], nn[1]); g.add(*blk(V(c[0] + nn[0] * out * .5, y + h * .89, c[1] + nn[1] * out * .5), (L + 2 * out + (.02 if abs(nn[1]) > .5 else .012), h * .20 - (0 if abs(nn[1]) > .5 else .003), out + (.02 if abs(nn[1]) > .5 else .016)), ang, .008)); g.tube([P3(-.0, .014, -.012), P3(L, .014, -.012)], h * .11, 8); t.of(CRE); t.add(*blk(V(c[0] - nn[0] * .02, y + h * .4, c[1] - nn[1] * .02), (L, h * .8, .04), ang, 0))
def blocks(o, rng, a, b, y0, y1, nn, rows, deep=.22, size=.55):
    """A wall of dressed blocks."""
    a, b, nn = V(*a), V(*b), V(*nn); L = np.linalg.norm(b - a); d = (b - a) / L; t = math.atan2(nn[0], nn[1]); hh = (y1 - y0) / rows
    for j in range(rows):
        n = max(1, round(L / size)); e = np.linspace(0, L, n + 1); e[1:-1] += (.25 if j % 2 else -.25) * L / n + rng.uniform(-.1, .1, n - 1) * L / n if n > 1 else 0
        for s0, s1 in zip(e[:-1], e[1:]): m = a + d * (s0 + s1) / 2 - nn * (deep / 2 + rng.uniform(0, .006)); o.box((m[0], y0 + hh * (j + .5), m[1]), (s1 - s0 - .006, hh - .006, deep), .012, t)
def podium():
    rng = np.random.default_rng(5); s, t, g = Pile(), Tint(), Pile(); X, Zb, Zf = 4.98, -5.15, 4.85; W = .78
    s.box((0, .12, (Zb + Zf) / 2 - .0), (2 * X + .36, .24, Zf - Zb + .0), .0) if False else None
    for a, b, nn in (((-X - .16, Zf + .16), (-W, Zf + .16), (0, 1)), ((W, Zf + .16), (X + .16, Zf + .16), (0, 1)), ((X + .16, Zf + .16), (X + .16, Zb - .16), (1, 0)), ((-X - .16, Zb - .16), (-X - .16, Zf + .16), (-1, 0)), ((X + .16, Zb - .16), (-X - .16, Zb - .16), (0, -1))): blocks(s, rng, a, b, 0, .17, nn, 1, .5, .8)
    sides = (((-X, Zf), (-W, Zf), (0, 1)), ((W, Zf), (X, Zf), (0, 1)), ((X, Zf), (X, Zb), (1, 0)), ((-X, Zb), (-X, Zf), (-1, 0)), ((X, Zb), (-X, Zb), (0, -1)), ((-W, 4.0), (-W, Zf), (1, 0)), ((W, Zf), (W, 4.0), (-1, 0)))
    for k, (a, b, nn) in enumerate(sides):
        blocks(s, rng, a, b, .17, .70, nn, 2, .3, .5)
        if k < 5:
            cavetto(t, g, a, b, .72, .18, .085, nn, .058); A_, B_, N_ = V(*a), V(*b), V(*nn); L = np.linalg.norm(B_ - A_); d = (B_ - A_) / L; n = round(L / .46); th = math.atan2(nn[0], nn[1])
            if k == 4: continue
            for i in range(n):  # palace niches: a frame in a frame, and a lotus in gold
                m = A_ + d * (i + .5) * L / n; at = lambda y, o_: V(m[0] + N_[0] * o_, y, m[1] + N_[1] * o_); s.add(*blk(at(.44, .012), (.30, .46, .05), th, .012)); t.of((BLU, RED, TUR, RED)[i % 4]); t.add(*blk(at(.43, .034), (.205, .37, .02), th, .003)); g.add(*blk(at(.625, .05), (.235, .022, .03), th, .006)); q = Pile()
                for j in range(5): x = (j - 2) * .36; q.tube([(0, 0, 0), (math.sin(x) * .05, math.cos(x) * .07, .012), (math.sin(x) * .11, math.cos(x) * .125, .006)], [.008, .020, .003], 6, flat=.6, side=(0, 0, 1))
                q.tube([(0, -.15, 0), (0, 0, 0)], .008, 6); q.ball((0, 0, .006), .014, 8); g.moved(q, at(.42, .046), th)
        else: g.add(*blk(V((a[0] + b[0]) / 2, .80, (a[1] + b[1]) / 2), (.06, .18, .9), 0, .01))
    # paving on top and the body below
    s.box((0, .44, (Zb + 4.0) / 2), (2 * X - .3, .84, 4.0 - Zb - .3), 0); [s.box((h * (X + W) / 2, .44, 4.35), (X - W - .3, .84, .8), 0) for h in (-1, 1)]
    for z in np.arange(Zb + .25, Zf, .5):
        for x in np.arange(-X + .25, X, .4995):
            if z < 3.2 and abs(x) < 3.9 and z > -4.6: continue
            if abs(x) < W + .1 and z > 3.95: continue
            s.box((x, .885, z), (.492, .04, .492), .006)
    s.make('podium', STONE()); t.make('podium paint', PAINT()); g.make('podium gold', GOLD())
    o = Pile(); n = 11
    for i in range(n): y = .9 * (i + 1) / n; z1 = 5.20 - i * .112; o.box((0, y - .9 / n / 2, (z1 + 3.95) / 2), (2 * W - .01, .9 / n - .003, z1 - 3.95), .010)
    for h in (-1, 1): o.box((h * (W + .09), .14, 5.0), (.34, .28, .42), .015)
    o.make('stair', STONE()); o = Pile(); k = Tint().of(RED)
    for i in range(n): y = .9 * (i + 1) / n; z1 = 5.20 - i * .112; k.box((0, y + .004, z1 - .056), (.62, .010, .118), .003); k.box((0, y - .041, z1 + .004), (.62, .09, .008), .002); [o.box((h * .325, y + .006, z1 - .056), (.035, .012, .12), .003) for h in (-1, 1)]; [o.box((h * .325, y - .041, z1 + .006), (.035, .09, .009), .002) for h in (-1, 1)]
    k.make('stair carpet', stuff('carpet', (.40, .010, .014), .8, sheen=.5, hollow=.4)); o.make('stair gold', GOLD())
# ---------------------------------------------------------------- the temple before it
def lotus(h=1.36, r=.105):
    """A painted column with an open flower on top. Foot at 0."""
    t, g = Tint(), Pile(); cap = .34; H = h - cap - .05; t.of(CRE).lathe([(r * 1.5, 0), (r * 1.55, .03), (r * 1.45, .06)], n=24)
    def shaft(y): k = y / H; return r * (.86 + .18 * math.sin(min(k * 6, 1) * PI / 2) - .22 * k)
    bands = [(.06, .09, OCH), (.09, .40, CRE), (.40, .43, BLU), (.43, .46, OCH), (.46, .74, CRE), (.74, .77, RED), (.77, .80, BLU), (.80, .83, OCH), (.83, .86, RED), (.86, .89, BLU), (.89, H, OCH)]; k = H / .93
    for a, b, c in bands: a, b = a * k, min(b * k, H); t.of(c).lathe([(shaft(a), a), (shaft((a + b) / 2), (a + b) / 2), (shaft(b), b)], n=24, cap=False)
    for m, (n, hh, c, w) in enumerate(((8, .26, GRN, .050), (8, .17, TUR, .042))):  # leaves round the foot
        for i in range(n): a = (i + m * .5) * 2 * PI / n; rr = shaft(.1) + .004 + m * .004; P = [V(0, .065 + hh * u, rr - .012 * u) for u in (0, .35, .7, 1)]; q = Pile().tube(P, [w * .7, w, w * .6, .004], 6, flat=.15, side=(0, 0, 1)); t.of(c).moved(q, (0, 0, 0), a)
    rng = np.random.default_rng(1)
    for j, yy in enumerate((.58, .66)): 
        for i in range(8): a = i * PI / 4; rr = shaft(yy * k); global GL; GL = GL or signs(); g.moved(GL[rng.integers(len(GL))], V(math.sin(a) * rr, yy * k, math.cos(a) * rr), a, .066)
    bell = lambda u: r * (.80 + .10 * u + 1.25 * u ** 2.6); t.of(CRE).lathe([(bell(u), H + cap * u) for u in np.linspace(0, .96, 9)] + [(bell(1) * .97, H + cap), (r * .5, H + cap)], n=32, cap=False)
    for n, top, c, off, w in ((8, 1.0, BLU, .006, .060), (8, .98, TUR, .003, .060), (16, .66, RED, .010, .030), (16, .42, GRN, .013, .028)):
        for i in range(n):
            a = (i + (.5 if c is TUR else 0)) * 2 * PI / n; u = np.linspace(0, top, 7); q = Pile(); W = w * np.array([.35, .6, .85, 1., .95, .6, .06]); P = []
            for x, ww in zip(u, W): P += [V(-ww, H + cap * x, bell(x) + off - .004), V(0, H + cap * x, bell(x) + off + .006), V(ww, H + cap * x, bell(x) + off - .004)]
            q.add(P, [f for j in range(6) for f in ([j * 3, j * 3 + 1, j * 3 + 4, j * 3 + 3], [j * 3 + 1, j * 3 + 2, j * 3 + 5, j * 3 + 4])]); t.of(c).moved(q, (0, 0, 0), a)
    g.lathe([(bell(1) * .96, H + cap - .012), (bell(1) * 1.03, H + cap), (bell(1) * .96, H + cap + .012)], n=32, cap=False); g.lathe([(shaft(H) * 1.02, H - .02), (shaft(H) * 1.15, H), (shaft(H) * 1.02, H + .02)], n=24, cap=False); t.of(CRE).box((0, h - .025, 0), (r * 2.1, .05, r * 2.1), .006); return t, g
def temple():
    rng = np.random.default_rng(9); s, t, g, lp, dk, su_ = Pile(), Tint(), Pile(), Pile(), Pile(), Pile(); y0 = Y0; f = 3.66
    # two gate towers with sloping walls
    for h in (-1, 1):
        x0, x1, hh, b = .50, 2.02, 2.25, .11; zb = 2.1
        cx = (x0 + x1) / 2; w = (x1 - x0) / 2; P = [V(h * cx + sx * (w - b * k), y0 + hh * k, (f - b * k) if sz > 0 else zb) for k in (0, 1) for sx, sz in ((-1, 1), (1, 1), (1, -1), (-1, -1))]; s.add(P, [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7], [4, 5, 6, 7]])
        rows = 9
        for j in range(rows):  # its facing of blocks
            k0, k1 = j / rows, (j + 1) / rows; n = 4; e = np.linspace(-1, 1, n + 1); e[1:-1] += (.12 if j % 2 else -.12)
            for a, c in zip(e[:-1], e[1:]):
                q = [V(h * cx + u * (w - b * k) , y0 + hh * k, f - b * k) for u, k in ((a + .004, k0 + .002), (c - .004, k0 + .002), (c - .004, k1 - .002), (a + .004, k1 - .002))]; n_ = V(0, b / hh, 1); q2 = [p + n_ * .012 + V(dx, dy, 0) for p, dx, dy in zip(q, (.006, -.006, -.006, .006), (.006, .006, -.006, -.006))]; s.add(q + q2, [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7], [4, 5, 6, 7]])
        # a painted field with gold signs above, staves at the corners
        zz = lambda k: f - b * k + .016; R = np.stack([V(1, 0, 0), unit(V(0, hh, -b)), unit(V(0, b, hh))], 1); q = Pile().box((0, 0, 0), (1.10, .50, .02), .004); lp.moved(q, V(h * cx, y0 + hh * .855, zz(.855)), R); q = Pile(); write(q, rng, (-.42, -.115, .012), (.21, 0, 0), (0, .23, 0), 5, 2, .19, np.eye(3)); [q.tube([(-.55, e_, .01), (.55, e_, .01)], .012, 6) for e_ in (-.25, .0, .25)]; [q.tube([(e_, -.25, .01), (e_, .25, .01)], .012, 6) for e_ in (-.55, .55)]; g.moved(q, V(h * cx, y0 + hh * .855, zz(.855)), R)
        for sx in (-1, 1): g.tube([V(h * cx + sx * w, y0, f + .0), V(h * cx + sx * (w - b), y0 + hh, f - b)], .024, 8); g.tube([V(h * cx + sx * w, y0, zb), V(h * cx + sx * (w - b), y0 + hh, zb)], .024, 8)
        W = w - b; yt = y0 + hh + .025; zf = f - b; cavetto(t, g, (h * cx - W, zf), (h * cx + W, zf), yt, .24, .12, (0, 1)); [cavetto(t, g, *(((h * cx + sx * W, zf), (h * cx + sx * W, zb)) if sx > 0 else ((h * cx + sx * W, zb), (h * cx + sx * W, zf))), yt, .24, .12, (sx, 0)) for sx in (-1, 1)]; s.box((h * cx, yt + .11, (zf + zb) / 2), (2 * W + .1, .235, zf - zb), .0)
        # flag staffs
        for x in (x0 + .20, x1 - .22): fl = Pile().lathe([(.021, 0), (.015, 3.55)], n=8); dk.moved(fl, (h * x, y0, f + .07)); g.lathe([(.02, 3.50), (.035, 3.55), (.02, 3.60), (.012, 3.78), (.002, 3.9)], (h * x, y0, f + .07), 10); [g.box((h * x, y0 + yy, f + .03), (.09, .05, .12), .01) for yy in (.9, 1.9)]
    # the gate: lintel with the winged sun, door leaves of gold, light inside
    s.box((0, y0 + 1.78, 3.1), (1.10, .56, .95), .01); [s.box((h * .46, y0 + .75, 3.2), (.16, 1.5, .74), .01) for h in (-1, 1)]; lp.box((0, y0 + 1.79, 3.582), (.98, .40, .02), .004); cavetto(t, g, (-.50, 3.575), (.50, 3.575), y0 + 2.07, .20, .10, (0, 1)); q = Pile()
    for h in (-1, 1): W = Pile(); sunwing(W, .44, .36); W.v = [v * V(h, 1, 1) for v in W.v]; W.f = [f_[::h] for f_ in W.f]; q.moved(W, (h * .05, .02, 0))
    g.moved(q, (0, y0 + 1.82, 3.60)); disc(su_, (0, y0 + 1.82, 3.60), .085, .5); [cobra(g, (h * .115, y0 + 1.70, 3.61), .16) for h in (-1, 1)]; gl = Pile().box((0, y0 + .74, 3.40), (.76, 1.46, .02)); [g.box((0, y0 + .74 + e_ * 0, 3.425), (.04 * 0 + .30 - .10 * e_, 1.10 - .26 * e_, .012 + .010 * e_), .003) for e_ in (0, 1)]; 
    for h in (-1, 1):
        q = Pile().box((.185, .70, 0), (.37, 1.40, .03), .006); [q.box((.185, yy, .02), (.28, .24, .014), .006) for yy in (.2, .5, .8, 1.1)]; [rosette(q, (.185, yy, .026), .085) for yy in (.2, .5, .8, 1.1)]; q.v = [v * V(h, 1, 1) for v in q.v]; q.f = [f_[::h] for f_ in q.f]; g.moved(q, (-h * .38, y0, 3.50), h * -1.05 if h > 0 else 1.05)
    # colonnades left and right, painted wall behind
    a, b_ = lotus(); c1, c2 = a.make('lotus column', PAINT(), angle=50), b_.make('lotus column gold', GOLD()); xs = [2.26, 2.72, 3.18, 3.64]; pl = [((h * x, y0, 3.60), 0, 1) for h in (-1, 1) for x in xs]; copies(c1, pl); copies(c2, pl)
    for h in (-1, 1):
        xa, xb = 2.0, 3.80; cx = (xa + xb) / 2; L = xb - xa; ye = y0 + 1.36; s.box((h * cx, y0 + .70, 2.75), (L - .06, 1.4, .9), 0); s.box((h * cx, ye + .11, 3.1), (L, .22, 1.20), .008); q = Pile(); lp.box((h * cx, ye + .11, 3.705), (L - .04, .15, .016), .003); write(g, rng, (h * cx - L / 2 + .11, ye + .11, 3.716), (.158, 0, 0), (0, 0, 0), 11, 1, .125, np.eye(3))
        for k, (ya, yb, c) in enumerate(((.0, .28, RED), (.28, .33, OCH), (.33, 1.12, BLU), (1.12, 1.17, OCH), (1.17, 1.36, TUR))): t.of(c).box((h * cx, y0 + (ya + yb) / 2, 3.205), (L - .05, yb - ya, .02), 0)
        write(g, rng, (h * cx - .69, y0 + .46, 3.22), (.46, 0, 0), (0, .18, 0), 4, 4, .15, np.eye(3)); 
        cavetto(t, g, (h * cx - L / 2, 3.70), (h * cx + L / 2, 3.70), ye + .235, .22, .11, (0, 1)); e = (h * xb, 3.70), (h * xb, 2.5); cavetto(t, g, *(e if h > 0 else e[::-1]), ye + .235, .22, .11, (h, 0)); s.box((h * cx, ye + .33, 3.05), (L, .22, 1.28), 0); s.box((h * (xb - .05), y0 + .68, 2.95), (.10, 1.36, 1.0), .01)
        for i in range(13): cobra(g, (h * cx - L / 2 + .09 + i * (L - .18) / 12, ye + .455, 3.72), .17, 0, su_)
        for i in range(9): cobra(g, (h * 1.26 - .56 + i * .14, y0 + 2.515, 3.60), .17, 0, su_)
    s.make('temple stone', STONE()); t.make('temple paint', PAINT(), angle=50); g.make('temple gold', GOLD()); lp.make('temple lapis', LAPIS()); dk.make('temple staffs', CEDAR()); su_.make('temple suns', SUN()); gl.make('door light', GLOW()); p = Pile(); r = np.random.default_rng(4)
    for h in (-1, 1):
        for x in (.70, 1.80):  # streamers in the north wind
            u = np.linspace(0, 1, 26); n = 5; top = y0 + 3.48; P = []
            for k in range(n): w = (k / (n - 1)); P.append(np.stack([h * x + .02 + .80 * u * (1 - .1 * w), top - .20 * w * (1 - .55 * u) - .28 * u ** 1.5 - .03 * np.sin(u * 9 + w), f + .07 + .07 * np.sin(u * 8 + x * 5 + h) * u ** .6 + .02 * w], -1))
            P = np.stack(P, 1).reshape(-1, 3); i = np.arange(26 * n).reshape(26, n); F = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); p.add(P, F.tolist())
    p.make('flags', stuff('flag', (.42, .010, .012), .7, sheen=.5, hollow=.3), angle=None)
    lamp((0, y0 + .9, 3.25), 14 if NIGHT else 5, (1., .5, .18), .1); [lamp((h * 2.9, y0 + 1.1, 3.42), 16 if NIGHT else 5, (1., .5, .18), .15) for h in (-1, 1)]
# ---------------------------------------------------------------- figures
def figure(name, mats, places, S):
    d = np.load(f'{HERE}/out/giza-{name}.npz'); by = {}
    for k in d.files:
        if k.endswith('|v'): k = k[:-2]; by.setdefault(mats(k), []).append((d[k + '|v'] * S, d[k + '|f']))
    for m, L in by.items():
        o = 0; V_, F = [], []
        for v, f in L: V_.append(v); F.append(f + o); o += len(v)
        copies(mesh(f'{name} {m.name}', np.concatenate(V_), np.concatenate(F), m), places)
def kings():
    S = 1.24; eye = stuff('eyewhite', (.92, .90, .84), .15, hollow=0, bump=0, coat=.6); kohl = stuff('kohl', (.008, .010, .03), .2, hollow=0, coat=.5); tq = stuff('turquoise', (.02, .42, .42), .25, coat=.5, tone=.2); skin = stuff('goldskin', (1., .62, .20), .33, 1., bump=.05, fine=.04, hollow=.6, hollowsize=.07, dirt=(.42, .17, .04), tone=.08, emit=(1., .5, .1), glow=.10)
    def mats(k): a, b = k.split(' ') if ' ' in k else (k, ''); return skin if 'skin' in k else dict(gold=GOLD(), blue=LAPIS(), red=CRIMSON(), green=tq, white=eye, kohl=kohl, cloth=IVORY(), stone=DIORITE())[a]
    ped = .22; pl = [((h * 1.30, Y0 + ped + .404 * S, 3.86), 0, 1) for h in (-1, 1)]; figure('king', mats, pl, S)
    s, g, t = Pile(), Pile(), Tint(); yb = .404 * S; w = .56   # the throne round one of them, in his own place
    t.of(CRE); s.box((0, -yb - ped / 2 + .02, .22), (.86, ped - .04, 1.22), .015); g.box((0, -yb - .012, .22), (.90, .028, 1.26), .006); seat = .012 * S; s.box((0, (seat - yb) / 2 - .01, .06), (w, seat + yb - .01, .74), .01); s.box((0, .17, -.25), (w, .52, .14), .012); g.box((0, .44, -.25), (w + .02, .03, .16), .006)
    for h in (-1, 1):
        for (x0, x1, z0, z1, c) in ((0, 0, -.28, .40, BLU),): t.of(BLU); t.box((h * (w / 2 + .004), (seat - yb) / 2, .06), (.014, seat + yb - .10, .62), .003); [t.of((RED, CRE, TUR, CRE)[i % 4]).box((h * (w / 2 + .012), -yb + .07 + i * .062, .06), (.010, .030, .54), .002) for i in range(6)]
        for z in (-.27, .41): g.box((h * w / 2, (seat - yb) / 2 - .01, z), (.03, seat + yb - .01, .03), .006)
        g.box((h * w / 2, seat - .02, .06), (.03, .03, .70), .006)
    t.of(BLU).box((0, -yb - ped / 2 + .0, .832), (.78, .13, .016), .003); rng = np.random.default_rng(8); write(g, rng, (-.315, -yb - ped / 2, .842), (.126, 0, 0), (0, 0, 0), 6, 1, .105, np.eye(3))
    for p, n_, m in ((s, 'throne', DIORITE()), (g, 'throne gold', GOLD()), (t, 'throne paint', PAINT())): copies(p.make(n_, m), pl)
    S2 = .94; ys = .20; ps = [((h * 2.93, Y0 + ys, 4.14), 0, 1) for h in (-1, 1)]; figure('sphinx', mats, ps, S2); s, g, t = Pile(), Pile(), Tint(); s.box((0, -ys / 2, .03), (.56, ys - .02, 1.34), .015); g.box((0, -.012, .03), (.59, .026, 1.37), .006); t.of(BLU).box((0, -ys / 2 - .01, .702), (.48, .11, .014), .003); [t.box((h * .282, -ys / 2 - .01, .03), (.014, .11, 1.24), .003) for h in (-1, 1)]; write(g, rng, (-.18, -ys / 2 - .01, .710), (.12, 0, 0), (0, 0, 0), 4, 1, .095, np.eye(3)); [write(g, rng, (h * .29, -ys / 2 - .01, -.51), (0, 0, .135), (0, 0, 0), 9, 1, .095, spin(h * PI / 2)) for h in (-1, 1)]
    for p, n_, m in ((s, 'sphinx plinth', STONE()), (g, 'sphinx plinth gold', GOLD()), (t, 'sphinx plinth paint', PAINT())): copies(p.make(n_, m), ps)
def obelisks():
    s, g, b = Pile(), Pile(), Pile(); H = 3.65; w0, w1 = .215, .145; y1 = .34; rng = np.random.default_rng(12); b.box((0, .10, 0), (.74, .20, .74), .015); b.box((0, .27, 0), (.58, .14, .58), .012); g.box((0, .205, 0), (.66, .024, .66), .006)
    P = [V(sx * w, y, sz * w) for w, y in ((w0, y1), (w1, y1 + H)) for sx, sz in ((-1, 1), (1, 1), (1, -1), (-1, -1))]; s.add(P, [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]); t = H + y1; w = w1 + .018; g.box((0, t, 0), (2 * w, .035, 2 * w), .006); tipp = Pile(); tipp.add([V(-w, t + .017, w), V(w, t + .017, w), V(w, t + .017, -w), V(-w, t + .017, -w), V(0, t + .56, 0)], [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]]); g.box((0, y1 + .02, 0), (2 * w0 + .05, .05, 2 * w0 + .05), .008)
    for f in range(4):
        R = spin(f * PI / 2); q = Pile(); n = 17
        for i in range(n): k = (i + .5) / n * .97 + .015; a = w0 + (w1 - w0) * k; write(q, rng, (0, y1 + .05 + k * (H - .1), a + .001), (0, 0, 0), (0, 0, 0), 1, 1, .17, np.eye(3))
        for h in (-1, 1): q.tube([(h * (w0 - .045), y1 + .10, w0), (h * (w1 - .030), t - .06, w1 + .002)], .009, 5)
        g.moved(q, (0, 0, 0), R)
    pl = [((h * 4.42, Y0, 4.20), 0, 1) for h in (-1, 1)]; copies(s.make('obelisk', GRANITE()), pl); copies(g.make('obelisk gold', GOLD()), pl); copies(tipp.make('obelisk tip', ELEC(), False), pl); copies(b.make('obelisk foot', STONE()), pl)
FIRES = [(3.62, Y0, 4.45, .68), (1.02, .28, 5.02, .60), (1.11, Y0 + 2.19, 2.85, .55)]
def fire(h):
    """Tongues of fire: amber outside, yellow within; one mesh."""
    rng = np.random.default_rng(6); t = Tint()
    for k, (n, hh, rr) in enumerate(((11, 1., .135), (6, .55, .10))):
        for i in range(n):
            a = i * 2.4; r = h * .21 * math.sqrt(i / n); H = h * hh * (1.1 if i == 0 else rng.uniform(.38, .92)); u = np.linspace(0, 1, 15); w = rng.uniform(.10, .17) * h; t.tube(np.stack([r * math.sin(a) * (1 - .7 * u) + w * np.sin(u * 5.5 + a * 1.7) * u, H * u, r * math.cos(a) * (1 - .7 * u) + w * np.cos(u * 5 + a) * u], -1), h * rr * np.sin(PI * (u * .80 + .20)) ** 1.3 * (1 - .45 * u) + .002, 8)
            c = np.stack([np.interp(u, [0, .35, .75, 1], q) for q in (((1.5, 1.35, .75, .30), (.62, .36, .10, .02), (.10, .030, .006, .001)) if k == 0 else ((2.4, 2.2, 1.6, .9), (1.35, 1.05, .55, .2), (.35, .2, .06, .01)))], -1); t.c[-1] = np.repeat(c, 8, 0)
    m = stuff('fire', (0, 0, 0), 1., hollow=0, bump=0); n = N(m); e = n('Emission', {'Color': n('VertexColor', layer_name='c').outputs[0], 'Strength': 3.4}); tr = n('BsdfTransparent'); f = n.math('POWER', n('LayerWeight', {'Blend': .5}).outputs['Facing'], 1.6); x = n('MixShader', {0: f}); n.to(x.inputs[1], e.outputs[0]); n.to(x.inputs[2], tr.outputs[0]); n.to(n.n['Material Output'].inputs[0], x.outputs[0]); o = t.make('flame', m, angle=None); o.visible_shadow = False; return o
def fires():
    g = Pile(); g.lathe([(.11, 0), (.12, .03), (.05, .08), (.035, .30), (.06, .34), (.035, .38), (.045, .66), (.10, .72), (.19, .80), (.235, .90), (.25, .92), (.225, .92), (.15, .84), (.02, .80)], n=28); [g.ball((.235 * math.sin(a), .885, .235 * math.cos(a)), .022, 8) for a in np.arange(8) * PI / 4]; [leaf_curl(g, (.05 * math.sin(a), .68, .05 * math.cos(a)), a, .06, .17, .12) for a in np.arange(6) * PI / 3]; rng = np.random.default_rng(2); b = g.make('brazier', GOLD()); f = fire(.5); pl, pf = [], []
    for x, y, z, s in FIRES:
        for h in (-1, 1): pl.append(((h * x, y, z), 0, s / .92 * (1 if y < 3 else .7))); k = s / .92 * (1 if y < 3 else .7); pf.append(((h * x, y + .84 * k, z), h * 1.3 + x, k * 1.5)); lamp((h * x, y + 1.3 * k, z), (26 if y < 3 else 90) * (1.5 if NIGHT else .8), (1., .42, .12), .12)
    copies(b, pl); copies(f, pf)
    if NIGHT: [lamp((h * 2.5, 2.9, 4.1), 75, (1., .46, .16), .3) for h in (-1, 1)]; [lamp((h * 6.2, 1.6, -.8), 170, (1., .44, .14), .3) for h in (-1, 1)]; [lamp(V(0, 8.2, ZC) + spin(k * PI / 2) @ V(0, 0, 1.9), 12, (1., .56, .2), .2) for k in range(4)]
def people():
    """Priests on the stair, a hand high: they show how big it is."""
    t = Tint(); H = .17; t.of((.88, .84, .74)).lathe([(.030, 0), (.026, .06), (.017, .105), (.024, .14), (.020, .158), (.008, .165)], n=12); t.of((.36, .16, .08)).ball((0, .184, .002), (.0145, .018, .016), 10); [t.tube([(h * .024, .15, 0), (h * .030, .115, .006), (h * .016, .095, .026)], .0065, 6) for h in (-1, 1)]; t.of(OCH).lathe([(.0245, .135), (.027, .146), (.018, .158)], n=12, cap=False); t.tube([(.018, .0, .03), (.018, .22, .03)], .003, 5); t.v = [v * .85 for v in t.v]; o = t.make('people', PAINT()); pl = []
    for i, (x, k) in enumerate(((.45, 1), (-.45, 1), (.45, 4), (-.45, 4), (.45, 7), (-.45, 7), (.13, 9.), (-.10, 5.5))): pl.append(((x, .9 * (round(k) + 1) / 11 + .006, 5.20 - round(k) * .112 - .055), (0 if abs(x) < .2 else -np.sign(x) * 1.2), 1.))
    pl += [((x, .90, z), r, 1.) for x, z, r in ((2.15, 4.62, .5), (-2.2, 4.6, -.4), (3.45, 4.7, -.3), (-3.45, 4.66, .6), (-4.0, 4.0, 1.), (4.05, 3.9, -1.))]; pl += [((x, .17 if z < 5 else 0, z), r, 1.) for x, z, r in ((1.6, 5.6, 2.8), (1.75, 5.65, 3.), (-1.5, 5.7, 3.3), (-2.6, 5.5, 2.6), (3.2, 5.6, 3.4))]; copies(o, pl)
# ---------------------------------------------------------------- the country around
SUNS = dict(gold=dict(sun=(-52, 24), power=11.5, tint=(1., .64, .33), strength=.15, exposure=-.10), day=dict(sun=(-50, 36)), night=dict(sun=(-50, 40), power=.55, tint=(.42, .60, 1.), strength=.10), dusk=dict(sun=(-62, 9)))
SKY = dict(gold=(((0., (1.7, .84, .38)), (.040, (1.15, .62, .42)), (.095, (.56, .44, .52)), (.17, (.20, .30, .54)), (.28, (.066, .19, .45)), (.60, (.022, .095, .32))), 7., (1., .55, .22)), day=(((0., (.62, .78, .92)), (.12, (.36, .58, .86)), (.45, (.09, .26, .62)), (.8, (.04, .14, .42))), 3., (1., .85, .6)),
  dusk=(((0., (.85, .32, .14)), (.10, (.50, .20, .18)), (.30, (.12, .09, .20)), (.7, (.02, .03, .10))), 2., (1., .4, .15)), night=(((0., (.10, .085, .13)), (.10, (.032, .050, .125)), (.35, (.010, .021, .074)), (.8, (.004, .009, .036))), .25, (.5, .65, 1.)))
def sky(kind):
    """What eye and mirror see: an Egyptian evening from amber to deep blue, with the clouds of the photograph and a glow round the sun."""
    w = bpy.context.scene.world; n = N(w); bg = n.n['Background']; out = n.n['World Output']; stops, glow, tint = SKY[kind]; d = n('TexCoord').outputs['Generated']; z = n('SeparateXYZ', {0: d}).outputs[2]; c = n.ramp(z, *stops); pic = bg.inputs[0].links[0].from_socket; L = {**LIGHT[kind], **SUNS[kind]}
    a, h = (math.radians(x) for x in L['sun']); s = up((math.sin(a) * math.cos(h), math.sin(h), math.cos(a) * math.cos(h))); k = n.math('MAXIMUM', n('VectorMath', {0: d, 1: tuple(s)}, operation='DOT_PRODUCT').outputs['Value'], 0.); k = n.math('ADD', n.math('MULTIPLY', n.math('POWER', k, 5.), .22 * glow), n.math('MULTIPLY', n.math('POWER', k, 60.), glow))
    m = n('Mapping', {'Vector': d, 'Scale': (1., 1., 3.2)}).outputs[0]; cl = n.ramp(n.noise(.55, 7, .58, m, .6), (.50, 0.), (.72, 1.)); cl = n.math('MULTIPLY', cl, n.ramp(z, (.0, .2), (.10, 1.), (.6, .5))); lit = dict(gold=(1.10, .74, .66), day=(1., 1., 1.), dusk=(.6, .22, .2), night=(.05, .06, .09))[kind]; c = n.mix(n.math('MULTIPLY', cl, .55 if kind != 'night' else .25), c, (*lit, 1.)); c = n.mix(1., c, n.mix(k, (0, 0, 0, 1.), (*tint, 1.)), 'ADD')
    if kind == 'night':
        v = n('TexVoronoi', {'Vector': d, 'Scale': 190.}); st = n.ramp(v.outputs['Distance'], (.0, 1.), (.07, 0.)); g = n('RGBToBW', {0: v.outputs['Color']}).outputs[0]; st = n.math('MULTIPLY', st, n.math('POWER', g, 7.)); c = n.mix(1., c, n.mix(st, (0, 0, 0, 1.), (7., 7.5, 9., 1.)), 'ADD')
    lp = n('LightPath')
    if kind in ('gold', 'day'): c = n.mix(n.math('MULTIPLY', lp.outputs['Is Glossy Ray'], n.ramp(z, (.25, 0.), (.6, .50))), c, (1.9, 1.15, .55, 1.))   # gold needs something warm to mirror
    b2 = n('Background', {0: c, 1: 1.}); mx = n('MixShader', {0: n.math('MAXIMUM', lp.outputs['Is Camera Ray'], lp.outputs['Is Glossy Ray'])}); n.to(mx.inputs[1], bg.outputs[0]); n.to(mx.inputs[2], b2.outputs[0]); n.to(out.inputs[0], mx.outputs[0])
HAZE = dict(gold=(.62, .44, .30), day=(.60, .68, .76), dusk=(.35, .22, .22), night=(.010, .016, .036)); KIND = 'gold'
def haze(m, near=30., far=170., most=.85):
    """Air between here and there."""
    if 'hazy' in m: return m
    m['hazy'] = 1; n = N(m); out = n.n['Material Output']; s = n.n['Principled BSDF'].outputs[0]; d = n('CameraData').outputs['View Distance']; k = n.math('MULTIPLY', n.math('SUBTRACT', 1., n.math('EXPONENT', n.math('DIVIDE', n.math('MAXIMUM', n.math('SUBTRACT', d, near), 0.), -far * .45))), most); e = n('Emission', {'Color': (*HAZE[KIND], 1.), 'Strength': 1.}); x = n('MixShader', {0: k}); n.to(x.inputs[1], s); n.to(x.inputs[2], e.outputs[0]); n.to(out.inputs[0], x.outputs[0]); return m
def palm(high=4.2, seed=0):
    r = np.random.default_rng(seed); tr, lf = Pile(), Pile(); u = np.linspace(0, 1, 46); lean = r.uniform(-.5, .5, 2); c = np.stack([lean[0] * u ** 2, high * u, lean[1] * u ** 2], -1); tr.tube(c, (.155 - .065 * u) * (1 + .13 * (np.arange(46) % 2)) * (1 + .5 * np.exp(-u * 18)), 9); top = c[-1]
    for i in range(34):
        a = i * 2.4; el = 1.25 - 1.75 * (i / 33) ** 1.1; L = high * .46 * r.uniform(.85, 1.1); t = np.linspace(0, 1, 16); d = V(math.sin(a), 0, math.cos(a)); x = L * t * math.cos(el) * (1 - .12 * t); y = L * (t * math.sin(el) - .55 * t ** 2.1); P = top + np.outer(x, d) + np.outer(y, V(0, 1, 0)); lf.tube(P, .020 * (1 - .8 * t), 4); side = np.cross(d, V(0, 1, 0)); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; n = 34
        for j in range(n):
            s = .10 + .90 * (j + .5) / n; p = V(*[np.interp(s, t, P[:, m]) for m in range(3)]); tt = V(*[np.interp(s, t, T[:, m]) for m in range(3)]); l = L * .23 * math.sin(PI * min(s * .80 + .20, 1)) ** .7 + .03
            for h in (-1, 1): q = unit(side * h * .85 + tt * .75 - V(0, .28 + .25 * r.random(), 0)); w = np.cross(q, V(0, 1, 0)); w = unit(w) * .016 + tt * .010; lf.add([p - w, p + w, p + q * l * .55 + w * .9 - V(0, .0, 0), p + q * l - V(0, .05 * l, 0)], [[0, 1, 2], [0, 2, 3]])
    return tr.make('palm trunk', stuff('trunk', (.20, .125, .070), .85, hollow=.7, hollowsize=.12, bump=.4)), lf.make('palm leaves', stuff('palm', (.085, .165, .030), .5, hollow=.5, hollowsize=.25, tone=.4, coat=.12, dirt=(.3, .35, .1)), False, None)
POOL = (6.75, 14.5, 6.2)   # z from, z to, half width
def sand(x, z):
    d = np.hypot(x * .9, z - 1); k = np.clip((d - 13) / 30, 0, 1); y = -.03 + k ** 1.3 * (7.5 * fbm(x + 80, z * 1.6 + 30, 30., 4, 3) - 1.6) * (z < 8) + (fbm(x, z, 6., 5) - .5) * .30 * np.clip((d - 8.5) / 4, 0, 1); z0, z1, w = POOL; inside = np.clip(np.minimum(np.minimum(z - z0 + .15, z1 + .15 - z), w + .15 - np.abs(x)) / .15, 0, 1); return y * (1 - np.clip(np.minimum(w + 1 - np.abs(x), np.minimum(z - z0 + 1.5, 20)), 0, 1)) - .03 - .5 * inside
def setting():
    sm = haze(stuff('sand', (.66, .43, .215), .92, 0., 'coast_sand_01', 7., .45, .35, .06, .25, .5, tone=.16, dirt=(.5, .32, .18)), 30, 190, .80); ground(sand, sm, 110, 420, -190, 40, 'sand')
    s = Pile(); rng = np.random.default_rng(21); z0, z1, w = POOL
    for z in np.arange(5.3, z0 - .2, .62): [s.box((x + rng.normal(0, .004), -.035 + rng.normal(0, .004), z), (.80, .09, .61), .012) for x in np.arange(-5.2, 5.3, .81)]
    for a, b, nn in (((-w - .3, z0), (w + .3, z0), (0, 1)), ((-w, z1), (-w, z0), (1, 0)), ((w, z0), (w, z1), (-1, 0))): blocks(s, rng, a, b, -.35, .10, nn, 1, .42, .9)
    s.make('quay', STONE()); m = stuff('water', (.010, .030, .034), .035, 0., bump=0, hollow=0, tone=0.); n = N(m); b = n.n['Principled BSDF']; mp = n('Mapping', {'Vector': n.place(), 'Scale': (1., .32, 1.)}).outputs[0]; n.to(b.inputs['Normal'], n('Bump', {'Height': n.noise(.35, 3, .5, mp), 'Strength': .10, 'Distance': .05}).outputs[0]); b.inputs['IOR'].default_value = 1.5; b.inputs['Specular IOR Level'].default_value = .9; Pile().box((0, -.11, (z0 + z1) / 2), (2 * w, .02, z1 - z0)).make('water', m, False)
    # lotus on the water
    l, fl = Pile(), Tint()
    for _ in range(54):
        x = rng.choice((-1, 1)) * (1.5 + 4.5 * rng.random() ** .7); z = z0 + .25 + 2.9 * rng.random() ** 1.3; r = rng.uniform(.10, .20); a = np.linspace(.25, 2 * PI - .25, 14) + rng.random() * 6; l.add(np.r_[[V(x, -.092, z)], np.stack([x + r * np.cos(a), np.full(14, -.088), z + r * np.sin(a)], -1)], [[0, i + 1, i] for i in range(1, 14)])
        if rng.random() < .34:
            for k, (nn, hh, op, c) in enumerate(((8, .13, .9, (.62, .30, .55)), (7, .14, .45, (.90, .72, .80)))): [fl.of(c).tube([V(x, -.08, z), V(x + math.sin(q) * op * .07, -.08 + hh * .5, z + math.cos(q) * op * .07), V(x + math.sin(q) * op * .12, -.08 + hh, z + math.cos(q) * op * .12)], [.010, .026, .002], 5, flat=.4) for q in np.arange(nn) * 2 * PI / nn + k * .4]
            fl.of(OCH).ball((x, -.02, z), .022, 6)
    l.make('lotus pads', stuff('pads', (.035, .15, .05), .35, hollow=0, tone=.4, coat=.3), False); fl.make('lotus flowers', PAINT())
    # lesser pyramids in the haze
    pm = haze(stuff('far stone', (.80, .68, .50), .7, 0., 'white_sandstone_blocks_02', 6., .5, .5, .3, .0, tone=.15), 30, 190, .80)
    for x, z, a, h, t in ((-27., -62., 11.5, 15.5, .0), (37., -92., 14., 18.5, 0.), (-46., -104., 9., 12., 0.)):
        y = float(sand(np.array([x]), np.array([z]))[0]) - 1.2; q = Pile(); n = 26
        for i in range(n): k0, k1 = i / n, (i + 1) / n; w0, w1 = a * (1 - k0), a * (1 - k1) + .10; q.add([V(sx * w, h * k, sz * w) for w, k in ((w0, k0), (w1, k1)) for sx, sz in ((-1, 1), (1, 1), (1, -1), (-1, -1))], [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7], [4, 5, 6, 7]])
        place(q.make('far pyramid', pm, False), (x, y, z), t)
    tr, lf = palm(4.3, 1); pts = [(-7.3, 2.2, .1, 1.), (-8.6, 4.2, 1.6, 1.15), (-9.6, .2, 3., .95), (7.5, 2.4, 2.1, 1.02), (8.9, 4.0, 4.2, 1.18), (9.9, .0, 5.2, .92), (-7.9, -4.5, 2., .9), (8.1, -5.5, 1., .9), (-11.5, -3, 4, 1.1), (12., -3.5, .6, 1.1), (-14, -12, 2.2, 1.), (15, -14, 3.3, 1.), (-17, -9, 5.1, .9), (18, -8, 1.1, 1.), (-12.5, -20, 1, 1.), (13, -24, 2, 1.)]
    pl = [((x, float(sand(np.array([x]), np.array([z]))[0]) - .03, z), t, s) for x, z, t, s in pts]; copies(tr, pl); copies(lf, pl)
    # papyrus and grass at the corners of the pool
    q = Pile()
    for cx, cz in ((-6.6, 7.2), (6.6, 7.2), (-6.7, 9.6), (6.7, 9.8), (-7.2, 6.4), (7.2, 6.5)):
        for _ in range(26):
            x, z = cx + rng.normal(0, .28), cz + rng.normal(0, .35); h = rng.uniform(.7, 1.35); dx, dz = rng.normal(0, .13, 2); tip = V(x + dx, h, z + dz); q.tube([V(x, -.1, z), V(x + dx * .3, h * .5, z + dz * .3), tip], [.014, .010, .007], 4)
            for k in range(16): a = k * 2.4; e = rng.uniform(.1, 1.1); q.tube([tip, tip + V(math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)) * .16, tip + V(math.sin(a) * math.cos(e) * 1.5, math.sin(e) * .9, math.cos(a) * math.cos(e) * 1.5) * .17], [.004, .005, .001], 3)
    q.make('papyrus', stuff('papyrus', (.11, .21, .04), .6, hollow=.4, hollowsize=.2, tone=.4), False)
def smaller(make, k=.88, c=(0, Y0, 3.72)):
    """Sets up a part and draws it together towards the gate: the pyramid must tower over it."""
    old = set(bpy.data.objects); make(); bpy.context.view_layer.update(); c = Vector(up(c)); M = Matrix.Translation(c) @ Matrix.Scale(k, 4) @ Matrix.Translation(-c)
    for o in bpy.data.objects:
        if o not in old: o.matrix_world = M @ o.matrix_world
def build(look='living', land=True):
    podium(); casing(); crown(); smaller(temple); smaller(kings); obelisks(); fires(); people()
    ms = [x for x in bpy.data.objects if x.type == 'MESH']; k = {}
    def tri(m):
        if m.name not in k: n = np.empty(len(m.polygons), np.int32); m.polygons.foreach_get('loop_total', n); k[m.name] = int((n - 2).sum())
        return k[m.name]
    print('triangles with copies', sum(tri(x.data) for x in ms), 'different', sum(k.values()), sorted(k.items(), key=lambda x: -x[1])[:12])
    if land: setting()
VIEWS = dict(front=((4.6, 2.7, 27.6), (-.20, 4.95, 0), 29.8), hero=((5.0, .72, 13.0), (-.05, 4.45, 0), 48), capstone=((2.3, 7.2, 6.4), (.06, 8.22, ZC), 24), back=((-13., 7., -17.), (0, 4., 0), 36), king=((3.1, 2.35, 8.2), (1.45, 2.15, 3.9), 26))
if __name__ == '__main__':
    import argparse; a = argparse.ArgumentParser(); a.add_argument('--view', default='hero'); a.add_argument('--light', default='gold'); a.add_argument('--w', type=int, default=640); a.add_argument('--h', type=int, default=800); a.add_argument('--s', type=int, default=16); a.add_argument('--look', default='living'); a.add_argument('--bare', action='store_true'); a.add_argument('--out', default=''); o = a.parse_args()
    NIGHT = o.light == 'night'; KIND = o.light; T0 = time.time(); start(); light(o.light, **SUNS[o.light]); sky(o.light); build(o.look, not o.bare); print('built', round(time.time() - T0, 1), 's')
    for v in o.view.split(','): camera(*VIEWS[v]); f = o.out or f'out/giza-{v}-{o.light}.png'; picture(f, o.w, o.h, o.s); bloom(f, over=.72 if NIGHT else .86, gain=.75 if NIGHT else .5)
