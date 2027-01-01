"""Ornament that several wonders share: columns, mouldings, meanders, palmettes, eagles, flames, lightning, tripods."""
from kit import *
def bow(n, a=0, b=PI): return np.linspace(a, b, n)
# ---- columns. Each gives Piles: stone, gold, paint
def flutes(k, deep=.07, sharp=True): return lambda a, h: 1 - deep * (np.abs(np.sin(a * k / 2)) ** (.8 if sharp else .55))
def doric(h, r, stone, gold=None, paint=None, n=20):
    """Foot at 0. r = radius at the foot."""
    cap = r * 1.15; H = h - cap; t = np.linspace(0, 1, 9); pr = [(r * (1 - .20 * x - .02 * math.sin(PI * x) * -1), H * x) for x in t]; stone.lathe(pr, n=n * 6, flute=flutes(n))
    q = r * .80; stone.lathe([(q * 1.02, H), (q * 1.05, H + cap * .10)], n=64); (gold or stone).lathe([(q * 1.08, H + cap * .08), (q * 1.13, H + cap * .11), (q * 1.08, H + cap * .14), (q * 1.12, H + cap * .17), (q * 1.07, H + cap * .2)], n=64)
    stone.lathe([(q * 1.06, H + cap * .2), (q * 1.28, H + cap * .36), (q * 1.46, H + cap * .50), (q * 1.52, H + cap * .58), (q * 1.45, H + cap * .62)], n=64); stone.box((0, H + cap * .81, 0), (q * 3.05, cap * .38, q * 3.05), .02)
def leaf_curl(o, c, turn, w, h, out, curl=.35, n=9, lobes=5):
    """An acanthus leaf that stands against a bell and bends over at the top. c: foot, turn: way it faces."""
    t = np.linspace(0, 1, n); m = 9; s = np.linspace(-1, 1, m); y = h * np.sin(np.minimum(t * 1.25, 1) * PI / 2) - h * .22 * np.clip((t - .72) / .28, 0, 1) ** 1.4; z = out * t ** 1.5 + h * curl * np.clip((t - .62) / .38, 0, 1) ** 1.3; wd = w * (np.sin(PI * np.clip(t * .86 + .14, 0, 1)) ** .6) * (1 + .18 * np.cos(t * lobes * 2 * PI)); P = []
    for i in range(n):
        for j in range(m): P.append([wd[i] * s[j], y[i] - .10 * w * abs(s[j]) ** 2, z[i] + w * (.22 * (1 - abs(s[j])) ** .7 - .30 * s[j] ** 2 * (1 - t[i]) + .05 * math.cos(s[j] * 9))])
    P = np.array(P); R = np.array([[math.cos(turn), 0, math.sin(turn)], [0, 1, 0], [-math.sin(turn), 0, math.cos(turn)]]); F = [[i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j] for i in range(n - 1) for j in range(m - 1)]; o.add(P @ R.T + np.array(c, float), F + [f[::-1] for f in F]); return o
def volute(o, c, r, turn=0., depth=.3, hand=1, turns=2.4, n=70):
    """The spiral of an Ionic capital, as a raised band on a roll."""
    a = np.linspace(0, turns * 2 * PI, n); k = r * np.exp(-.24 * a); x, y = hand * k * np.sin(a), k * np.cos(a); R = np.array([[math.cos(turn), 0, math.sin(turn)], [0, 1, 0], [-math.sin(turn), 0, math.cos(turn)]]); w = np.maximum(.17 * k, .012 * r)
    for z, s in ((depth / 2, 1), (-depth / 2, -1)): P = np.stack([x, y, np.full(n, z)], -1); o.tube(P @ R.T + np.array(c, float), w, 8)
    b = np.linspace(0, 2 * PI, 28, endpoint=False); q = Pile().add(np.concatenate([np.stack([r * .86 * np.cos(b), r * .86 * np.sin(b), np.full(28, z)], -1) for z in (-depth / 2, -depth * .2, depth * .2, depth / 2)]) * np.array([1, 1, 1]), [[j * 28 + i, j * 28 + (i + 1) % 28, (j + 1) * 28 + (i + 1) % 28, (j + 1) * 28 + i] for j in range(3) for i in range(28)] + [list(range(28))[::-1], list(range(84, 112))]); o.moved(q, c, turn); o.ball(np.array([0, 0, depth / 2]) @ R.T + np.array(c, float), r * .13, 12); return o
def ionic(h, r, stone, gold, n=24, base=True):
    b = r * 1.0 if base else 0; cap = r * 1.25
    if base: stone.box((0, b * .16, 0), (r * 2.9, b * .32, r * 2.9), .015); stone.lathe([(r * 1.30, b * .32), (r * 1.42, b * .42), (r * 1.42, b * .50), (r * 1.28, b * .60), (r * 1.12, b * .64), (r * 1.12, b * .74), (r * 1.24, b * .80), (r * 1.24, b * .90), (r * 1.06, b * .97), (r * 1.02, b)], n=72)
    H = h - cap; stone.lathe([(r * (1 - .14 * x ** 1.5), b + (H - b) * x) for x in np.linspace(0, 1, 7)], n=n * 6, flute=flutes(n, .075, False)); q = r * .86; gold.lathe([(q * 1.04, H - .02), (q * 1.14, H + cap * .05), (q * 1.04, H + cap * .11)], n=48); stone.lathe([(q * 1.02, H + cap * .1), (q * 1.30, H + cap * .34), (q * 1.30, H + cap * .44)], n=48)
    for i in range(16): a = i * PI / 8; gold.ball((q * 1.24 * math.sin(a), H + cap * .25, q * 1.24 * math.cos(a)), (q * .12, q * .17, q * .12), 8)
    stone.box((0, H + cap * .60, 0), (q * 2.5, cap * .34, q * 2.3), .03); stone.box((0, H + cap * .90, 0), (q * 2.75, cap * .2, q * 2.75), .02)
    for s in (-1, 1): volute(stone, (s * q * 1.32, H + cap * .36, 0), q * .62, 0., q * 2.35, hand=s); [gold.ball((s * q * 1.32, H + cap * .36, z * q * 1.2), q * .12, 10) for z in (-1, 1)]
def corinthian(h, r, stone, gold, n=24):
    b = r * 1.0; cap = r * 2.5; H = h - cap; stone.box((0, b * .16, 0), (r * 2.9, b * .32, r * 2.9), .015); stone.lathe([(r * 1.30, b * .32), (r * 1.42, b * .44), (r * 1.28, b * .60), (r * 1.12, b * .68), (r * 1.24, b * .84), (r * 1.06, b * .97), (r * 1.02, b)], n=72)
    stone.lathe([(r * (1 - .14 * x ** 1.5), b + (H - b) * x) for x in np.linspace(0, 1, 7)], n=n * 6, flute=flutes(n, .075, False)); q = r * .86; gold.lathe([(q * 1.02, H - .02), (q * 1.14, H + .04 * cap), (q * 1.02, H + .09 * cap)], n=48); stone.lathe([(q, H + cap * .08), (q * 1.04, H + cap * .5), (q * 1.35, H + cap * .84)], n=40)
    for k, (m, hh, w, o_, t0) in enumerate(((8, .42, .36, .30, 0.), (8, .66, .38, .42, PI / 8))):
        for i in range(m): a = t0 + i * 2 * PI / m; leaf_curl(gold, (q * .98 * math.sin(a), H + cap * .09, q * .98 * math.cos(a)), a, q * w, cap * hh, q * o_)
    for i in range(4): a = PI / 4 + i * PI / 2; volute(gold, (q * 1.45 * math.sin(a), H + cap * .74, q * 1.45 * math.cos(a)), q * .30, a + PI / 2, q * .22)
    stone.box((0, H + cap * .93, 0), (q * 2.9, cap * .14, q * 2.9), .02)
# ---- mouldings: (out, height) for sweep
def cornice(d, h): return [(0, 0), (.10 * d, .0), (.10 * d, .10 * h), (.22 * d, .22 * h), (.30 * d, .24 * h), (.30 * d, .34 * h), (.84 * d, .38 * h), (.84 * d, .60 * h), (.88 * d, .62 * h), (.92 * d, .74 * h), (1. * d, .90 * h), (1. * d, h), (0, h)]
def meander(o, a, b, y, h, n=None, t=.02, normal=None):
    """A Greek key along the line from a to b (x, z), raised by t."""
    a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); d = (b - a) / L; nn = np.array([-d[1], d[0]]) if normal is None else np.array(normal, float); n = n or max(1, round(L / (h * 1.15))); w = L / n; b_ = h / 7.
    def bar(x0, x1, y0, y1): c = a + d * (x0 + x1) / 2 + nn * t / 2; q = Pile().box((0, 0, 0), (abs(x1 - x0), y1 - y0, t), t * .3); o.moved(q, (c[0], y + (y0 + y1) / 2, c[1]), math.atan2(nn[0], nn[1]))
    for i in range(n):
        x = i * w; u = w / 7.; bar(x, x + w, 0, b_); bar(x + u * .3, x + u * 1.3, b_, h); bar(x + u * 1.3, x + u * 5.8, h - b_, h); bar(x + u * 4.8, x + u * 5.8, b_ * 2.1, h - b_); bar(x + u * 2.6, x + u * 4.8, b_ * 2.1, b_ * 3.1); bar(x + u * 2.6, x + u * 3.6, b_ * 3.1, b_ * 4.6)
def dentils(o, path, y, s, out, closed=False):
    p = [np.array(q, float) for q in path]
    for a, b in zip(p, p[1:] + (p[:1] if closed else [])):
        L = np.linalg.norm(b - a); d = (b - a) / L; nn = np.array([-d[1], d[0]]); n = int(L / (s * 1.7)); 
        for i in range(n): c = a + d * (i + .5) * L / n + nn * out / 2; o.box((c[0], y, c[1]), (s, s * 1.25, out), .008, math.atan2(nn[0], nn[1]))
def palmette(o, c, s, turn=0., n=9, thick=.10):
    """A fan of leaves over two scrolls: what stands on the corners and the ridge of a Greek roof."""
    q = Pile()
    for i in range(n):
        a = (i - (n - 1) / 2) / (n - 1) * 2.6; L = s * (.80 - .28 * abs(a) / 1.3); t = np.linspace(0, 1, 10); bend = .22 * np.sign(a) * t ** 2 * L * abs(a); x = np.sin(a) * L * t + bend * math.cos(a); y = np.cos(a) * L * t + .16 * s - bend * math.sin(a); r = s * .075 * np.sin(PI * np.clip(t * .8 + .22, 0, 1)) ** .8 * (1.1 - .1 * abs(a)); z = s * .10 * np.sin(PI * t) + s * .05 * t; q.tube(np.stack([x, y, z], -1), np.maximum(r, .004), 8, side=(0, 0, 1), flat=.6)
    for h in (-1, 1): k = np.linspace(0, 4.2 * PI, 40); rr = s * .17 * np.exp(-.17 * k); q.tube(np.stack([h * (.19 * s - rr * np.cos(k)), .12 * s + rr * np.sin(k), np.full(40, .03 * s)], -1), np.maximum(rr * .22, s * .012), 7)
    q.ball((0, .14 * s, .06 * s), s * .09, 12); return o.moved(q, c, turn)
def rosette(o, c, r, turn=0., n=8):
    q = Pile(); q.ball((0, 0, .1 * r), (r * .24, r * .24, r * .16), 12)
    for i in range(n): a = i * 2 * PI / n; t = np.linspace(.2, 1, 7); q.tube(np.stack([np.sin(a) * r * t, np.cos(a) * r * t, r * (.05 + .1 * np.sin(PI * t))], -1), r * .21 * np.sin(PI * (t * .85 + .05)) ** .7, 8, side=(0, 0, 1), flat=.45)
    return o.moved(q, c, turn)
def shield(gold, paint, c, r, turn=0.):
    q = Pile(); n = 56; a = np.linspace(0, 2 * PI, n, endpoint=False)
    def disc(o, pr): P = np.concatenate([np.stack([x * np.cos(a), x * np.sin(a), np.full(n, z)], -1) for x, z in pr]); m = len(pr); o.moved(Pile().add(P, [[j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i] for j in range(m - 1) for i in range(n)] + [[(m - 1) * n + i for i in range(n)]]), c, turn)
    disc(gold, [(r, 0), (r * 1.0, r * .05), (r * .97, r * .10), (r * .88, r * .11), (r * .84, r * .07)]); disc(paint, [(r * .86, r * .07), (r * .6, r * .16), (r * .3, r * .21), (.01, r * .22)]); R = np.array([[math.cos(turn), 0, math.sin(turn)], [0, 1, 0], [-math.sin(turn), 0, math.cos(turn)]]); q = Pile(); rosette(q, (0, 0, r * .19), r * .50, 0, 12); gold.moved(q, c, turn)
def feather(q, root, tip, w, n=7, normal=(0, 0, 1)):
    r, t = np.array(root, float), np.array(tip, float); d = t - r; L = np.linalg.norm(d); d /= L; nn = np.array(normal, float); u = np.cross(d, nn); u /= np.linalg.norm(u); nn = np.cross(u, d); s = np.linspace(0, 1, n); wd = w * np.sin(PI * (s * .80 + .12)) ** .6; wd[-1] = w * .12; c = r + np.outer(s * L, d) + np.outer(-.10 * L * s ** 2, nn); k = len(q.v); P = np.concatenate([c + nn * w * .16, c + np.outer(wd, u), c - np.outer(wd, u), c - nn * w * .05]); F = []
    for i in range(n - 1): F += [[i, i + 1, n + i + 1, n + i], [i, 2 * n + i, 2 * n + i + 1, i + 1], [3 * n + i, n + i, n + i + 1, 3 * n + i + 1], [3 * n + i, 3 * n + i + 1, 2 * n + i + 1, 2 * n + i]]
    q.add(P, F)
def wing(q, hand=1, span=1., lift=.55, rows=((11, 1.0, .085), (11, .62, .070), (10, .36, .055))):
    """Spread to one side (x), feathers hanging fan-wise. Root at the origin."""
    a = np.linspace(0, 1, 24); bone = np.stack([hand * span * (.62 * a), span * (lift * np.sin(a * 1.9) * .62), -.10 * span * a], -1); q.tube(bone, span * (.075 - .045 * a), 8)
    for k, (n, L, w) in enumerate(rows):
        for i in range(n): t = (i + .6) / n; j = np.array([np.interp(t, a, bone[:, m]) for m in range(3)]); g = -1.35 + 1.75 * t ** 1.25; l = span * L * (.42 + .50 * t); feather(q, j + [0, 0, .012 * span * (k + 1)], j + [hand * math.cos(g) * l, math.sin(g) * l, -.03 * span + .012 * k * span], w * span, normal=(0, 0, 1))
def eagle(o, c, s, turn=0., lift=.75):
    """Zeus' bird, wings up, looking to the side."""
    q = Pile(); q.tube([(0, -.02, -.10), (0, .12, -.04), (0, .30, .02), (0, .46, .05), (0, .56, .04)], [.05, .13, .155, .105, .07], 14); q.ball((0.012, .63, .055), (.078, .080, .088), 16); q.tube([(.03, .645, .11), (.055, .64, .175), (.062, .605, .205), (.06, .575, .195)], [.040, .030, .018, .004], 8)
    for h in (-1, 1): w = Pile(); wing(w, h, .95, lift); q.moved(w, (h * .09, .38, -.02)); q.tube([(h * .07, .08, .02), (h * .08, -.06, .05), (h * .08, -.14, .05)], [.07, .04, .025], 8); [q.tube([(h * .08, -.14, .05), (h * .08 + x, -.16, .12), (h * .08 + x * 1.2, -.2, .14)], [.022, .018, .004], 6) for x in (-.04, 0, .04)]
    for i in range(7): feather(q, (0, .0, -.10), ((i - 3) * .055, -.34, -.16), .045)
    rng = np.random.default_rng(1)
    for y in np.linspace(.48, .12, 7):
        for i in range(7): a = (i - 3) * .42 + (.2 if int(y * 20) % 2 else 0); r = .115 + .045 * math.sin(PI * (.52 - y) / .5); feather(q, (r * math.sin(a), y, .03 + r * math.cos(a) * .95), (r * 1.10 * math.sin(a), y - .10, .035 + r * 1.06 * math.cos(a)), .034, 5, (math.sin(a), 0, math.cos(a)))
    return o.moved(q, c, turn, s)
def bolt(a, b, rng, rough=.20, steps=6, branches=6, r=.05):
    """Lightning from a to b: [(points, radii)], the trunk first."""
    def way(a, b, k, steps):
        P = [np.array(a, float), np.array(b, float)]
        for s in range(steps): Q = [P[0]]; [Q.extend([(p + q) / 2 + rng.normal(0, 1, 3) * np.array([1, 1, .5]) * np.linalg.norm(q - p) * k, q]) for p, q in zip(P, P[1:])]; P = Q
        return np.array(P)
    T = way(a, b, rough, steps); out = [(T, r * (1 - .55 * np.linspace(0, 1, len(T))))]; L = np.linalg.norm(np.array(b) - np.array(a))
    for i in range(branches): j = int(len(T) * rng.uniform(.12, .85)); d = T[-1] - T[0]; d = d / np.linalg.norm(d) + rng.normal(0, .75, 3) * np.array([1, .8, .35]); l = L * rng.uniform(.14, .34); S = way(T[j], T[j] + d * l, rough * 1.1, 5); out.append((S, r * .5 * (1 - .9 * np.linspace(0, 1, len(S))))); e = S[len(S) // 2]; out.append((way(e, e + (d + rng.normal(0, .7, 3)) * l * .4, rough, 4), np.linspace(r * .25, r * .03, 17)))
    return out
def flame(at, h, rng, name='flame'):
    m = stuff(name, (1, .4, .1), 1., emit=(1., .20, .015), glow=5., hollow=0, bump=0); o = Pile()
    for i in range(7): a = i * 2.4; r = h * .15 * (i > 0); k = h * (1. if i == 0 else rng.uniform(.5, .8)); t = np.linspace(0, 1, 12); o.tube(np.stack([at[0] + r * math.sin(a) * (1 - .6 * t) + .07 * h * np.sin(t * 5 + a), at[1] + k * t, at[2] + r * math.cos(a) * (1 - .6 * t) + .05 * h * np.cos(t * 4 + a)], -1), h * .17 * np.sin(PI * (t * .86 + .10)) ** 1.2 * (1 - .5 * t), 10)
    return o.make(name, m, angle=None)
def tripod(gold, c, h=1.5, r=.42):
    q = Pile(); q.lathe([(.05, h - r * .75), (r * .55, h - r * .66), (r * .9, h - r * .32), (r, h - .03), (r * 1.10, h), (r * 1.05, h + .03), (r * .9, h - .02), (r * .5, h - r * .2), (.02, h - r * .25)], n=40)
    for i in range(3): a = i * 2 * PI / 3 + .3; s, k = math.sin(a), math.cos(a); t = np.linspace(0, 1, 14); rr = r * (1.15 - .55 * np.sin(PI * t) ** 1. * .7 - .22 * t); q.tube(np.stack([rr * s, .05 + (h - r * .5) * t, rr * k], -1), .045 + .02 * np.cos(t * 9), 8); q.ball((rr[0] * s * 1.05, .05, rr[0] * k * 1.05), (.10, .06, .10), 10); q.ball((r * 1.0 * s, h - .02, r * 1.0 * k), .07, 10)
    q.lathe([(r * .78, h * .38), (r * .82, h * .40), (r * .78, h * .42)], n=30, cap=False); return gold.moved(q, c)
