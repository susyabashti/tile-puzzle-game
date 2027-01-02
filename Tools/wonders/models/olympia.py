"""The statue of Zeus at Olympia, enthroned in his hall, as Phidias made it: carved ivory for the body and the locks, hammered gold for the robe, flowers of enamel on it.
Which parts belong to which level: 1 steps and floor, 2 columns, 3 wall and entablature, 4 throne with its dais and footstool, 5 back of the throne, sun and eagles, 6 the god, 7 sceptre, thunderbolt, laurel, gable and fires."""
from orn import *; import human, pose
from human import unit
S, Y0, Z0 = 5.1, 3.95, -.75  # Zeus' size and place
import bpy
def world(v): return np.asarray(v) * S + np.array([0, Y0, Z0])
def zeus(look='statue'):
    from seated import SIT, FIST, GRIP
    b = np.load('out/body.npz'); h = np.load(os.environ.get('HEAD', 'out/head.npz')); gold = GOLD(); B = __import__('zeus_body').Zeus(dict(l=FIST, r=GRIP)); B.pose(SIT, fine=False)
    if look == 'living': SK = stuff('skin', (.47, .205, .105), .40, sss=.04, coat=.12, hollow=.75, hollowsize=.16, bump=.07, fine=.02, dirt=(.42, .13, .07), tone=.14); LIN = stuff('linen', (.84, .80, .72), .78, sheen=.25, hollow=.75, hollowsize=.22, bump=.12, fine=.012, dirt=(.42, .36, .40)); HAIR = stuff('hair', (.085, .08, .088), .36, hollow=.9, hollowsize=.07, dirt=(.12, .10, .10), coat=.25); BEARD = stuff('beard', (.74, .71, .67), .45, hollow=.9, hollowsize=.07, dirt=(.16, .13, .13), coat=.1); BROW = stuff('brow', (.20, .19, .19), .5, hollow=0); LAUREL = stuff('laurel', (.16, .30, .035), .34, hollow=.5, hollowsize=.1, coat=.35)
    else: SK = stuff('ivoryskin', (.82, .69, .50), .36, sss=.018, coat=.18, hollow=.95, hollowsize=.20, bump=.10, fine=.014, tone=.16, dirt=(.40, .22, .11)); HAIR = BEARD = BROW = stuff('ivoryhair', (.79, .655, .46), .42, sss=.03, coat=.10, hollow=1., hollowsize=.15, bump=.10, fine=.012, tone=.20, dirt=(.24, .12, .055)); LIN = stuff('goldrobe', (.98, .60, .19), .30, 1., bump=.22, fine=.010, hollow=.95, hollowsize=.20, tone=.16, dirt=(.24, .085, .02)); LAUREL = stuff('goldleaf', (1., .68, .25), .36, 1., bump=.06, fine=.02, hollow=.5, hollowsize=.06, dirt=(.74, .42, .13))
    V = b['v'].copy(); th = B.S2 @ B.W0[:, [human.BONES.index(x) for x in ('thighL', 'thighR')]].sum(1); hem = np.clip((V[:, 1] - B.P['shinL'][1] + .10) / .06, 0, 1); V -= human.vnormals(V, b['q']) * (.022 * np.clip(th * 2, 0, 1) * hem)[:, None]; mesh('zeus body', world(V), b['q'], SK)
    def cloth(name, border):
        k = np.load('out/himation.npz' if name == 'skirt' and look != 'living' else f'out/{name}.npz'); v, q, uv = world(k['v']), k['q'], k['uv']
        if look != 'living':
            v, q, uv = finer(v, uv, name == 'skirt'); nn = human.vnormals(v, q); cc = v - (v.mean(0) if name == 'skirt' else np.array([0, Y0 + .4 * S, Z0])); q = q[:, ::-1] if (nn * cc).sum(1).mean() < 0 else q  # outside out, so that it thickens inwards
        elif name == 'skirt': v = pleated(v, q, uv)
        o = mesh(name, v, q, LIN, uv=uv); BL = stuff('border', (.022, .075, .40), .6, sheen=.3, hollow=.6, hollowsize=.15) if look == 'living' else LAPIS(); m = o.modifiers.new('s', 'SOLIDIFY'); m.thickness = .028; m.offset = -1
        if look == 'living': m = o.modifiers.new('s', 'SUBSURF'); m.levels = m.render_levels = 1
        return v, q, uv, BL
    def key(grid, out, name, mat, band, pitch, lift=.022, lines=True):
        """A woven Greek key on a cloth: grid (along, across, 3) of points, out = normals, band = the share of `across` it covers."""
        from scipy.ndimage import map_coordinates; nA, nC = grid.shape[:2]; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(grid[:, nC // 2], axis=0), axis=1))]; n = max(4, round(L[-1] / pitch)); Pl = Pile()
        def at(u, w): a = np.interp(u * L[-1], L, np.arange(nA)); c = w * (nC - 1); k = [a, c]; return np.stack([map_coordinates(grid[..., i] + lift * out[..., i], k, order=1) for i in range(3)], -1)
        def strip(u0, u1, w0, w1): m = max(2, int((u1 - u0) * L[-1] / .035) + 2); j = max(2, int(abs(w1 - w0) * 14) + 2); U, W = np.meshgrid(np.linspace(u0, u1, m), np.linspace(w0, w1, j), indexing='ij'); P = at(U.ravel(), W.ravel()); i = np.arange(m * j).reshape(m, j); f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); Pl.add(P, f)
        a, z = band; w = lambda x: a + (z - a) * x
        if lines: strip(0, 1, w(0), w(.09)); strip(0, 1, w(.91), w(1))
        for i in range(n): u = lambda x: (i + x) / n; strip(u(0), u(1), w(.18), w(.27)); strip(u(.05), u(.17), w(.27), w(.82)); strip(u(.17), u(.80), w(.72), w(.82)); strip(u(.68), u(.80), w(.45), w(.72)); strip(u(.36), u(.68), w(.45), w(.55)); strip(u(.36), u(.47), w(.55), w(.63))
        return Pl.make(name, mat, angle=None)
    v, q, uv, BL = cloth('sash', 0); NT, NS = (260, 150) if look == 'living' else (519, 449); n = human.vnormals(v, q).reshape(NT, NS, 3); g = v.reshape(NT, NS, 3); c = g - np.array([0, Y0 + .4 * S, Z0]); n = n * np.sign((n * c).sum(-1).mean()); W_ = 14 if look == 'living' else 40; key(g[:, :W_], n[:, :W_], 'key sash', BL, (.0, 1.), .26)
    if look != 'living': flowers(g, n, 'sash', (.14, .97), (.03, .47), .46)
    v, q, uv, BL = cloth('skirt', 1); NL = 54 if look == 'living' else 333; NP = len(v) // NL; g = v.reshape(NL, NP, 3); n = human.vnormals(v, q).reshape(NL, NP, 3); r = g - g.mean(1, keepdims=True); n = n * np.sign((n * r).sum(-1).mean()); W = np.concatenate([g, g[:, :1]], 1), np.concatenate([n, n[:, :1]], 1)
    if look != 'living': front = np.arange(190 * 4, 1040 + 64 * 4) % 1040; W = tuple(x[:, front] for x in W)  # what lies behind, under him, is not worked
    kb = slice(-9, -1) if look == 'living' else slice(-38, -4)
    if look != 'living': flowers(np.moveaxis(W[0], 0, 1), np.moveaxis(W[1], 0, 1), 'skirt', (.17, .84), (0., 1.), .66)
    key(np.moveaxis(W[0][kb], 0, 1), np.moveaxis(W[1][kb], 0, 1), 'key skirt', BL, (0., 1.), .36, .03)
    # the sash round the waist, knotted, with two ends that hang over the thigh
    belt = g[1]; cb = belt.mean(0); ang = np.linspace(0, 2 * PI, 90); ro = np.linalg.norm((belt - cb)[:, [0, 2]], axis=1); ph = np.arctan2((belt - cb)[:, 0], (belt - cb)[:, 2]); o_ = np.argsort(ph); rr = np.interp(ang, np.r_[ph[o_] + 0, ph[o_] + 2 * PI], np.r_[ro[o_], ro[o_]]); P = Pile()
    for k, (dy, w) in enumerate(((.00, .055), (.07, .05), (.13, .045), (-.07, .05), (-.13, .045), (.035, .04))): P.tube(np.stack([cb[0] + (rr + .065) * np.sin(ang), cb[1] + .05 + dy + .018 * np.sin(ang * 3 + k * 2), cb[2] + (rr + .065) * np.cos(ang)], -1), w, 10, flat=1.0, side=(0, 1, 0))
    kn = np.array([-.42, cb[1] + .05, cb[2] + np.interp(2 * PI - .5, ang, rr) + .10]); P.ball(kn, (.15, .17, .12), 16); P.tube([kn + [-.12, .10, 0], kn + [0, .02, .10], kn + [.13, -.10, .02]], [.07, .10, .07], 10)
    tree = pose.human.np; from scipy.spatial import cKDTree; T = cKDTree(np.r_[g.reshape(-1, 3), world(b['v'])[::3]])
    if look != 'living': P = Pile(); roll(P, cb, ang, rr)
    for dx, L_, seed in ((-.10, 1.75, 0.), (.16, 1.35, 1.7)) if look == 'living' else ():
        pts = [kn.copy()]; d = np.array([dx, -.3, 1.])
        for i in range(60):
            d = unit(d * .8 + np.array([dx * .25, -1., .18]) * .2); p = pts[-1] + d * L_ / 60; dist, j = T.query(p); 
            if dist < .10: back = unit(p - T.data[j]); back = back if back[2] + back[1] > 0 else -back; p = T.data[j] + back * .10; d = unit(p - pts[-1])
            pts.append(p)
        pts = np.array(pts); t = np.linspace(0, 1, 61); 
        for f in range(4): s = (f - 1.5) * .07 * (.4 + 1.1 * t); P.tube(pts + np.stack([s + .02 * np.sin(t * 9 + seed + f), 0 * t, .02 * np.cos(t * 8 + f)], -1), .05 * (.8 + .5 * t) * np.clip((1.02 - t) * 12, .3, 1), 8, flat=.55, side=(0, 0, 1))
    P.make('belt', stuff('belt', (.020, .085, .46), .55, sheen=.4, hollow=.7, hollowsize=.12, dirt=(.3, .3, .5)) if look == 'living' else LIN, angle=None)
    for k, m in (('hair', HAIR), ('beard', BEARD), ('brow', BROW)): mesh(k, world(h[k + '_v']), h[k + '_f'], m)
    o = mesh('laurel', world(h['wreath']), h['wreathf'], LAUREL); P = Pile(); [P.tube(world(s), .035, 7) for s in h['stem']]; P.make('stem', gold)
    if look != 'living': carved_eyes(h, SK)
    for e in h['eyes'] if look == 'living' else []: Pile().ball(world(e), .0150 * 1.12 * S, 24).make('eye', stuff('eye', (.6, .9, 1.), .2, emit=(.22, .66, 1.), glow=7., hollow=0, bump=0), angle=None)
    # bracers: gold cuffs over the forearm, cut to his arm, with raised rims, a key and a bull's head
    G = Pile(); BLU = Pile()
    for s in 'LR':
        a, e = B.P['fore' + s], B.P['hand' + s]; d = unit(e - a); L = np.linalg.norm(e - a); V = b['v']; fo = unit(np.cross(d, [0, 1, 0]) if s == 'L' else np.cross([0, 1, 0], d)); u = unit(np.array([0, 0, 1.]) - d * d[2]); w = np.cross(d, u); rel = V - a; t = rel @ d / L; rad = rel - np.outer(t * L, d); rd = np.linalg.norm(rad, axis=1); near = (t > .40) & (t < 1.) & (rd < .11); az = np.arctan2(rad @ w, rad @ u); A_ = np.linspace(-PI, PI, 49)[:-1]; T_ = np.linspace(.47, .90, 15); tr = cKDTree(np.c_[t[near] * L * 1.0, np.cos(az[near]) * .05, np.sin(az[near]) * .05]); Rr = np.array([[rd[near][tr.query([q * L, math.cos(x) * .05, math.sin(x) * .05], k=6)[1]].mean() for x in A_] for q in T_]); Rr = Rr * .35 + Rr.mean(1, keepdims=True) * .65; Rr = np.maximum(Rr, np.linspace(Rr[0].mean(), Rr[-1].mean(), 15)[:, None]) + .0045
        prof = np.array([.0085, .0095, .006, .0042, .0042, .0042, .0042, .0042, .0042, .0042, .0042, .006, .0075, .0085, .0065]); ring = lambda j, off: world(a + d * T_[j] * L + (Rr[j] + off)[:, None] * (np.cos(A_)[:, None] * u + np.sin(A_)[:, None] * w)); P = np.concatenate([ring(j, prof[j]) for j in range(15)]); n = 48; G.add(P, [[j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i] for j in range(14) for i in range(n)]); G.add(np.concatenate([ring(0, -.01), ring(0, .0065), ring(14, .0065), ring(14, -.01)]), [[j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i] for j in (0, 2) for i in range(n)])
        for j, k in ((3, 12), (11, 14)): 
            for i in range(0, n, 48 // k): G.ball(ring(j, .006)[i], .026, 8)
        for i in range(0, 48, 8):  # an upright palm leaf on each side
            for m in range(5): x = (m - 2) * .5; p0, p1 = ring(4, .005)[i], ring(10, .005)[(i + (m - 2)) % 48]; G.tube([p0, (p0 + p1) / 2 * 1.0, p1], [.015, .03, .008], 6)
    G.make('bracers', gold, angle=None)
    # sandals
    G = Pile()
    for s in 'LR':
        V = world(b['v']); J = world(B.P['foot' + s]); sel = V[(np.abs(V[:, 0] - J[0] + 0) < .5) & (V[:, 1] < J[1] + .25) & (np.abs(V[:, 2] - J[2] - .25) < 1.1)]; lo = sel[:, 1].min(); foot = sel[sel[:, 1] < lo + .12]; z0, z1 = foot[:, 2].min(), foot[:, 2].max(); zz = np.linspace(z0 - .03, z1 + .05, 16); wl, wr = [], []
        for z in zz: m = foot[np.abs(foot[:, 2] - z) < .10]; m = m if len(m) else foot; wl.append(m[:, 0].min() - .03); wr.append(m[:, 0].max() + .03)
        out = [(x, z) for x, z in zip(wl, zz)] + [(x, z) for x, z in zip(wr[::-1], zz[::-1])]; G.sweep([(0, -.12), (.03, -.10), (.03, -.01), (0, 0.01)], [(x, lo, z) for x, z in out], closed=True); k = len(out); G.add([(x, lo + .01, z) for x, z in out], [list(range(k))[::-1]])
        for z in np.linspace(z0 + .42, z1 - .28, 4):
            m = sel[np.abs(sel[:, 2] - z) < .05]; cx = m[:, 0].mean(); an = np.arctan2(m[:, 1] - lo, m[:, 0] - cx); pts = []
            for x in np.linspace(.05, PI - .05, 14): c = np.abs(an - x) < .22; pts.append(m[c][np.argmax(np.hypot(m[c][:, 0] - cx, m[c][:, 1] - lo))] + [.022 * math.cos(x), .022 * math.sin(x), 0] if c.any() else None)
            pts = [p for p in pts if p is not None]
            if len(pts) > 4: G.tube(pts, .045, 8, flat=.5)
    G.make('sandals', gold, angle=None)
    return B, b, h
def roll(P, c, ang, rr):
    """The cloak's edge, twisted into a thick roll round the waist, as on the Zeus of Smyrna; a brooch holds it."""
    t = np.linspace(0, 2 * PI, 181); r = np.interp(t, ang, rr) + .085
    for k in range(9): b = 2 * PI * k / 9 + t * 7; w = .105 + .02 * np.sin(t * 3); P.tube(np.stack([c[0] + (r + w * np.cos(b) * .8) * np.sin(t), c[1] + .07 + w * np.sin(b) * 1.15 + .05 * np.sin(t + .6), c[2] + (r + w * np.cos(b) * .8) * np.cos(t)], -1), .062 * (1 + .18 * np.sin(t * 13 + k * 2)), 10)
    a = -.42; q = c + np.array([(np.interp(a % (2 * PI), t, r) + .20) * math.sin(a), .09, (np.interp(a % (2 * PI), t, r) + .20) * math.cos(a)]); B_ = Pile().ball(q, (.17, .17, .09), 24); B_.make('brooch', LAPIS(), angle=None); G_ = Pile(); tt = np.linspace(0, 2 * PI, 49); G_.tube(np.stack([q[0] + .18 * np.cos(tt), q[1] + .18 * np.sin(tt), q[2] + 0 * tt + .02], -1), .03, 8); rosette(G_, (q[0], q[1], q[2] + .07), .11); [G_.ball((q[0] + .235 * math.cos(x), q[1] + .235 * math.sin(x), q[2]), .03, 8) for x in np.linspace(0, 2 * PI, 17)[:-1]]; G_.make('brooch gold', GOLD(), angle=45)
def finer(v, uv, skirt):
    """The cloth on a fine grid with the folds a goldsmith would chase into it: deep pleats, smaller ones between, and creases where it bends."""
    from scipy.ndimage import zoom, gaussian_filter, map_coordinates
    NR, NC = (84, 260) if skirt else (260, 150); g = v.reshape(NR, NC, 3); mR, mC = (333, 1040) if skirt else (519, 449)
    if skirt: g = np.concatenate([g[:, -6:], g, g[:, :6]], 1); cc = 6 + np.arange(mC) * NC / mC
    else: cc = np.linspace(0, NC - 1, mC)
    rr = np.linspace(0, NR - 1, mR); RR, CC = np.meshgrid(rr, cc, indexing='ij'); P = np.stack([map_coordinates(g[..., i], [RR, CC], order=3, mode='nearest') for i in range(3)], -1); i = np.arange(mR * mC).reshape(mR, mC)
    q = np.stack([i[:-1], i[1:], np.roll(i, -1, 1)[1:], np.roll(i, -1, 1)[:-1]], -1).reshape(-1, 4) if skirt else np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    if skirt: c_, r_ = q.min(1) % mC, q.min(1) // mC; q = q[~((c_ > 66 * 4) & (c_ < 188 * 4) & (r_ > 36 * 4))]  # under the thighs the cloth ends at the edge of the seat
    a = np.arange(mC) / mC if skirt else np.linspace(0, 1, mC); d = np.linspace(0, 1, mR); U = np.stack(np.meshgrid(a, d), -1); A_, D_ = U[..., 0], U[..., 1]
    n = human.vnormals(P.reshape(-1, 3), q).reshape(P.shape); c = P - P.mean((0, 1)); n = n * (1 if (n * c).sum(-1).mean() > 0 else -1); r = np.random.default_rng(21)
    def tucks(m, warp, sharp):  # m folds with round backs and narrow valleys, each with its own height
        w = np.cumsum(.45 + 1.1 * r.random(m + 1)); w = (w - w[0]) / (w[-1] - w[0]); p = np.interp((A_ + warp) % 1 if skirt else np.clip(A_ + warp, 0, 1), w, np.arange(m + 1)); f = p % 1; k = np.floor(p).astype(int).clip(0, m); hh = (.3 + .7 * r.random(m + 1))[k]; a0, a1 = (r.random(m + 1) * .55)[k], (.55 + .6 * r.random(m + 1))[k]; run = np.clip((D_ - a0) / .12, 0, 1) * np.clip((a1 - D_) / .15, 0, 1); return np.abs(np.sin(PI * f)) ** sharp * hh * (.25 + .75 * run)
    w1 = .012 * np.sin(D_ * 6 + A_ * 19); h = (.060 * tucks(46, w1 * 1.6, .8) + .030 * tucks(104, w1, .8) + .010 * tucks(230, w1 * 1.3, .85)) if skirt else (.020 * tucks(46, .010 * np.sin(D_ * 7 + A_ * 11), .75) + .009 * tucks(96, .012 * np.sin(D_ * 9), .8))
    edge = np.clip((.93 - D_) / .07, .35, 1) * np.clip(D_ * 12 + .2, 0, 1) if skirt else np.clip((A_ - .075) / .05, .12, 1); return (P + n * (gaussian_filter(h, .8) * edge)[..., None]).reshape(-1, 3), q, U.reshape(-1, 2)
def flowers(g, n, name, across, along, apart):
    """Lilies and stars of enamel with golden stems, strewn over the robe as Pausanias saw them. g: points (along, across, 3)."""
    from scipy.ndimage import map_coordinates, gaussian_filter; nA, nC = g.shape[:2]; r = np.random.default_rng(5 if name == 'skirt' else 8); pic = {k: Pile() for k in ('white', 'blue', 'red', 'green', 'gold')}; n = np.stack([gaussian_filter(n[..., i], 2) for i in range(3)], -1); n = unit(n)
    cu = np.stack([gaussian_filter(g[..., i], 1.2) for i in range(3)], -1); da, dc = np.gradient(cu, axis=0), np.gradient(cu, axis=1); got = []
    for _ in range(9000):
        a, c = r.uniform(*along) * (nA - 1), r.uniform(*across) * (nC - 1); i, j = int(a), int(c); p = g[i, j]
        if got and np.linalg.norm(np.array(got) - p, axis=1).min() < apart: continue
        got.append(p); la, lc = np.linalg.norm(da[i, j]), np.linalg.norm(dc[i, j]); up_ = dc[i, j] / lc; s = (1.3 if name == 'skirt' else 1.05) * r.uniform(.85, 1.1); t = r.normal(0, .25) + PI; kind = len(got) % 3
        def at(xy, lift):  # from centimetres on the cloth to its surface
            x, y = xy[..., 0] * math.cos(t) - xy[..., 1] * math.sin(t), xy[..., 0] * math.sin(t) + xy[..., 1] * math.cos(t); k = [np.clip(a + x / la, 0, nA - 1), np.clip(c + y / lc, 0, nC - 1)]; return np.stack([map_coordinates(g[..., e] + lift * n[..., e], k, order=1) for e in range(3)], -1)
        def leaf(what, o, ang, L, w, lift=.016, tip=1.):
            u = np.linspace(0, 1, 7); wd = w * np.sin(PI * np.clip(u, .02, .98) ** tip) ** .8; d = np.array([math.sin(ang), math.cos(ang)]); e = np.array([d[1], -d[0]]); mid = np.array(o) + np.outer(u * L, d); V = np.concatenate([at(mid + np.outer(wd, e), lift * .55), at(mid, lift * 1.5), at(mid - np.outer(wd, e), lift * .55)]); pic[what].add(V, [[k * 7 + m, k * 7 + m + 1, k * 7 + m + 8, k * 7 + m + 7] for k in (0, 1) for m in range(6)])
        if kind == 2:  # a star
            [leaf('white', (0, 0), x * 2 * PI / 8, .085 * s, .017 * s, tip=.8) for x in range(8)]; [leaf('gold', (0, 0), x * 2 * PI / 5, .022 * s, .012 * s, .024) for x in range(5)]
        else:  # a lily on its stem, with two leaves
            col = 'blue' if kind == 0 else 'red'; y = np.linspace(-.16, .02, 8) * s; pic['green'].tube(at(np.stack([.02 * s * np.sin(y * 18), y], -1), .010), .0085 * s, 5); [leaf('green', (0, -.10 * s), z * 1.0, .10 * s, .018 * s) for z in (-1, 1)]; [leaf(col, (0, .0), z, (.13 - .03 * abs(z)) * s, .024 * s, .018, 1.25) for z in (-.75, 0, .75)]; [leaf('gold', (0, .01 * s), z, .10 * s, .007 * s, .026) for z in (-.36, .36)]
    for k, c_ in dict(white=(.86, .80, .68), blue=(.02, .09, .50), red=(.52, .03, .03), green=(.03, .23, .12)).items(): pic[k].make(f'{name} {k}', stuff('enamel ' + k, c_, .18, coat=.7, hollow=.5, hollowsize=.05, bump=.05), angle=None)
    pic['gold'].make(f'{name} seeds', GOLD(), angle=None); print(name, 'flowers', len(got))
def carved_eyes(h, mat):
    """Eyes as the Greeks cut them: the iris a fine ring, the pupil a hollow with a bean of light left standing in it."""
    R = h['look']; r0 = .0150 * 1.12 * S
    for e in h['eyes']:
        c = world(e); th = np.r_[0, np.linspace(.02, .62, 44), np.linspace(.66, PI, 26)]; ph = np.linspace(0, 2 * PI, 72, endpoint=False); T_, F_ = np.meshgrid(th, ph, indexing='ij'); ring = np.exp(-((T_ - .47) / .030) ** 2); x, y = T_ * np.cos(F_), T_ * np.sin(F_); pup = 1 / (1 + np.exp((T_ - .215) / .018)); bean = np.exp(-((x - .05) ** 2 + (y - .13) ** 2) / .0042); cut = .085 * ring + .36 * pup * (1 - .95 * bean) + .012 * (T_ < .45) * np.abs(np.sin(F_ * 18)) * (T_ > .22); rr = r0 * (1 - cut); d = np.stack([np.sin(T_) * np.cos(F_), np.sin(T_) * np.sin(F_), np.cos(T_)], -1); look_ = unit(R @ np.array([-np.sign(e[0]) * .05, -.06, 1.])); ax = unit(np.cross(R[:, 1], look_)); M = np.stack([ax, np.cross(look_, ax), look_], 1); i = np.arange(T_.size).reshape(T_.shape); mesh('eye', c + (d * rr[..., None]).reshape(-1, 3) @ M.T, np.stack([i[:-1], i[1:], np.roll(i, -1, 1)[1:], np.roll(i, -1, 1)[:-1]], -1).reshape(-1, 4), stuff('ivoryeye', (.86, .77, .62), .22, coat=.5, hollow=1., hollowsize=.035, dirt=(.10, .045, .02), bump=.02), angle=None)
def thunderbolt(B, k=2.05, t=.092, at=0.):
    """The god's weapon as its owner wants it: one zigzag of polished gold, a long bar with a step at both ends and a long tapering point behind each step, cut in facets round a narrow flat ridge."""
    import bmesh
    c, d, _ = B.handle('R'); c = world(c); d = unit(d); look = np.array([-.34, .0, 1.]); z = unit(look - d * (look @ d)); x = np.cross(d, z); R = np.stack([x, d, z], 1); c = c + R @ np.array([0, 0, 0.])   # the middle of the hollow of his hand
    half = np.array([(-.215, 1.09), (-.275, .165), (-.052, .262), *[(-a, b) for a, b in ((.052, .33 / k), (.047, .26 / k), (.047, -.26 / k), (.052, -.33 / k))], (-.052, -.47), (.123, -.367)]); P = (np.r_[half, -half] * [-1, 1])[::-1] * k; n = len(P)   # the outline, the same when turned half round
    e = unit(np.roll(P, -1, 0) - P); w = np.stack([-e[:, 1], e[:, 0]], 1); area = (P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]).sum(); w = w if area > 0 else -w; wp = np.roll(w, 1, 0)
    def inset(q): return P + q * (w + wp) / (1 + (w * wp).sum(1))[:, None]
    thin = lambda Y: 1 - .62 * np.clip((np.abs(Y) / k - .30) / .79, 0, 1); I = inset(.040 * k); hold = (np.abs(P[:, 1]) < .3) & (np.abs(P[:, 0]) < .1 * k); I[hold] = P[hold] * [.35, 1];   # a slimmer grip, hidden in his fist
    rings = [(P, 0), (P, .30), (I, 1.)]; V = []; side = {}
    bm = bmesh.new(); put = lambda Q, h: [bm.verts.new(up(c + R @ np.array([q[0], q[1] - at, h * t * thin(q[1]) * (.92 if abs(q[1]) < .3 else 1)]))) for q in Q]
    lo, hi, rf, rb = put(P, -.34), put(P, .34), put(I, 1.), put(I, -1.)
    for i in range(n):
        j = (i + 1) % n; bm.faces.new((lo[i], lo[j], hi[j], hi[i])); bm.faces.new((hi[i], hi[j], rf[j], rf[i])); bm.faces.new((lo[j], lo[i], rb[i], rb[j]))
    
    for q in ((0, 1, 17), (1, 2, 16, 17), *[(i, i + 1, 17 - i, 18 - i) for i in range(2, 7)], (7, 8, 10, 11), (8, 9, 10)): bm.faces.new([rf[17 - i] for i in q]); bm.faces.new([rb[17 - i] for i in q[::-1]])
    bmesh.ops.triangulate(bm, faces=bm.faces[:]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('thunderbolt'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('thunderbolt', me); bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(stuff('boltgold', (1., .70, .17), .20, 1., emit=(1., .56, .09), glow=.32, bump=.03, fine=.03, tone=.05, hollow=.5, hollowsize=.15, dirt=(.45, .20, .04)))
    m = o.modifiers.new('edge', 'BEVEL'); m.width = .009; m.segments = 2; m.limit_method = 'ANGLE'; m.angle_limit = .2; m.harden_normals = False
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.modifier_apply(modifier='edge'); o.select_set(False); return c, d
def pleated(v, q, uv, n=46):
    """Fine folds that run down from the belt, over the large ones that the falling cloth made."""
    r = np.random.default_rng(12); w = np.cumsum(.55 + .9 * r.random(n + 1)); w = (w - w[0]) / (w[-1] - w[0]); u = uv[:, 0] + .010 * np.sin(uv[:, 1] * 7 + uv[:, 0] * 25) * uv[:, 1]; p = np.interp(u % 1, w, np.arange(n + 1)); f = p % 1; h = (.45 + .55 * r.random(n + 1))[p.astype(int).clip(0, n)]; nn = human.vnormals(v, q); c = v - v.mean(0); nn = nn * (1 if (nn * c).sum(1).mean() > 0 else -1)
    return v + nn * (np.clip(np.sin(PI * np.clip(f / .7, 0, 1)), 0, 1) ** .9 * h * .085 * np.clip(uv[:, 1] * 6 + .25, 0, 1) * (1 - .25 * uv[:, 1]))[:, None]
def sceptre(B):
    G, L = Pile(), Pile(); c, d, _ = B.handle('L'); c = world(c); d = unit(d); foot = c - d * ((c[1] - 1.03) / d[1]); top = c + d * 4.0; hh = np.linalg.norm(top - foot); R = pose.human.rotation(np.array([0, 1., 0]), d); q = Pile(); pr = [(.10, 0), (.13, .05), (.07, .16)]; 
    for y in np.arange(.16, hh, .62): pr += [(.090, y + .02), (.090, y + .5), (.122, y + .54), (.140, y + .56), (.122, y + .58), (.090, y + .62)]
    q.lathe(pr, n=20); q.lathe([(.075, hh), (.16, hh + .10), (.22, hh + .22), (.140, hh + .28), (.05, hh + .30)], n=24); G.moved(q, foot, R); [L.ball(foot + d * (y + .56), (.125, .05, .125), 14) for y in np.arange(.16, hh, 1.24)]; eagle(G, top + d * .42, 1.15, .25, .95); G.make('sceptre', GOLD(), angle=45); L.make('sceptre stones', LAPIS())
def lightning(B, seed=11):
    rng = np.random.default_rng(seed); c, d, _ = B.handle('R'); c = world(c); hot = stuff('bolt', (1, 1, 1), 1, emit=(.30, .72, 1.), glow=9., hollow=0, bump=0); halo = stuff('halo', (0, 0, 0), 1, emit=(.015, .22, 1.), glow=9., hollow=0, bump=0); T, H = Pile(), Pile(); tip = c + np.array([-1.3, 8.2, 3.4]); low = c + np.array([.55, -3.3, 1.15])
    for a, b, n in ((c, tip, 7), (c, low, 5)):
        for p, r in bolt(a, b, rng, .15, 6 if b is tip else 5, n, .050): T.tube(p, r, 6); H.tube(p, r * 2.6 + .012, 6)
    for e in np.load('out/head.npz')['eyes']:
        e = world(e); s = np.sign(e[0]); 
        for k in range(3): 
            for p, r in bolt(e + [s * .09, 0, .05], e + np.array([s * rng.uniform(.55, .9), rng.uniform(-.10, .30), rng.uniform(.25, .5)]), rng, .15, 4, 1, .0055): T.tube(p, r, 5)
    T.make('bolt', hot, angle=None); o = H.make('halo', halo, angle=None); m = halo; n = m.node_tree; N_ = N(m); tr = N_('BsdfTransparent'); mx = N_('MixShader', {0: N_.math('MULTIPLY', N_.math('POWER', N_.math('SUBTRACT', 1., N_('LayerWeight', {'Blend': .35}).outputs['Facing']), 1.6), .30)}); N_.to(mx.inputs[1], tr.outputs[0]); N_.to(mx.inputs[2], n.nodes['Principled BSDF'].outputs[0]); n.links.new(mx.outputs[0], n.nodes['Material Output'].inputs[0]); o.visible_shadow = False
    for p in (c + [0, .3, .5], c + (tip - c) * .5, c + (low - c) * .5 + [0, 0, .3]): lamp(p, 170 if NIGHT[0] else 80, (.30, .68, 1.), .25)
    [lamp(world(e) + [0, 0, .35], 3, (.3, .7, 1.), .05) for e in np.load('out/head.npz')['eyes']]
def throne():
    g, c, e, iv, lp, cr = (Pile() for _ in range(6)); seat = Y0 - .15; X, zb, zf = 2.12, Z0 - 1.45, Z0 + 1.45; base = .54
    # dais with a frieze of rosettes
    c.box((0, base + .24, Z0 + .375), (5.6, .48, 5.45), .03); g.sweep([(0, 0), (.06, 0), (.06, .05), (0, .07)], [(-2.8, base + .03, Z0 + 3.10), (-2.8, base + .03, Z0 - 2.35), (2.8, base + .03, Z0 - 2.35), (2.8, base + .03, Z0 + 3.10)][::-1], True); g.sweep([(0, 0), (.05, .01), (.09, .07), (.09, .11), (0, .11)], [(-2.8, base + .38, Z0 + 3.10), (-2.8, base + .38, Z0 - 2.35), (2.8, base + .38, Z0 - 2.35), (2.8, base + .38, Z0 + 3.10)][::-1], True); [rosette(g, (x, base + .24, Z0 + 3.10), .13) for x in np.linspace(-2.5, 2.5, 11)]
    fl = base + .48; top = world([0, -.4455, 0])[1]; # footstool with couchant lions' heads
    fz = Z0 + 2.0; e.box((0, (fl + top) / 2 - .02, fz + .40), (3.5, top - fl - .05, 2.0), .03); iv.box((0, (fl + top) / 2, fz + 1.41), (2.7, .22, .03), .01); meander(g, (-1.3, fz + 1.43), (1.3, fz + 1.43), (fl + top) / 2 - .085, .17, t=.02, normal=(0, 1)); cr.box((0, top - .05, fz + .40), (3.55, .10, 2.05), .04)
    # legs: square pillars of cedar with ivory panels and gold bands, lions' feet
    for x in (-X + .22, X - .22):
        for z in (zf - .2, zb + .2):
            c.box((x, (fl + seat) / 2, z), (.46, seat - fl, .46), .025); 
            for k, y in enumerate(np.linspace(fl + .12, seat - .22, 5)): g.box((x, y, z), (.54, .10, .54), .03)
            for y0, y1 in zip(np.linspace(fl + .12, seat - .22, 5)[:-1], np.linspace(fl + .12, seat - .22, 5)[1:]):
                for s, t in ((0, 0), (1, PI / 2), (-1, -PI / 2)): nn = np.array([math.sin(t), 0, math.cos(t)]); m = np.array([x, (y0 + y1) / 2, z]) + nn * .232; iv.box(m, (.32, y1 - y0 - .16, .03), .01, t); rosette(g, m + nn * .015, .11, t)
            g.ball((x, fl + .08, z + .12), (.25, .11, .32), 14); [g.ball((x + k * .12, fl + .06, z + .40), (.06, .07, .10), 8) for k in (-1, 0, 1)]
    # skirts between the legs
    for y in (fl + .95, seat - .55): c.box((0, y, zf - .2), (X * 2 - .7, .30, .16), .02); meander(g, (-X + .5, zf - .115), (X - .5, zf - .115), y - .10, .20, t=.025, normal=(0, 1)); [c.box((s * (X - .22), y, Z0), (.16, .30, 2.5), .02) for s in (-1, 1)]; [meander(g, (s * (X - .14), Z0 - 1.0), (s * (X - .14), Z0 + 1.0), y - .10, .20, t=.025, normal=(s, 0)) for s in (-1, 1)]
    e.box((0, (fl + seat) / 2, Z0 - .1), (X * 2 - .8, seat - fl - .1, 2.3), .02)
    # seat and cushion
    c.box((0, seat - .17, Z0), (X * 2 + .16, .34, zf - zb + .1), .03); path = [(-X - .08, zf + .05), (-X - .08, zb - .05), (X + .08, zb - .05), (X + .08, zf + .05)][::-1]; g.sweep([(0, 0), (.05, .0), (.08, .05), (.05, .09), (0, .09)], [(x, seat - .10, z) for x, z in path], True); g.sweep([(0, 0), (.04, .01), (.04, .05), (0, .06)], [(x, seat - .34, z) for x, z in path], True); dentils(g, [(-X - .08, zf + .05), (X + .08, zf + .05)][::-1], seat - .2, .09, .03)
    n = 30; u = np.linspace(-1, 1, n); U, V = np.meshgrid(u, u); h = (1 - U ** 6) * (1 - V ** 6); P = np.stack([U * (X - .1), seat + .02 + .20 * np.clip(h, 0, 1) ** .4, Z0 + .05 + V * 1.42], -1).reshape(-1, 3); i = np.arange(n * n).reshape(n, n); cr.add(P, np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)); [g.ball((s * (X - .1), seat + .06, Z0 + 1.46), .09, 10) for s in (-1, 1)]
    # arms, carried by little columns, ending in lions' heads
    ay = Y0 + 1.42
    for s in (-1, 1):
        x = s * (X + .02); c.box((x, ay, Z0 - .05), (.42, .17, 2.9), .05); g.sweep([(0, 0), (.035, .01), (.035, .05), (0, .06)], [(x + a * .21, ay - .03, Z0 - .05 + b * 1.45) for a, b in ((-1, 1), (1, 1), (1, -1), (-1, -1))], True)
        q = Pile(); ionic(ay - seat - .08, .13, iv, g, 12); 
        for z in (zf - .18,): a, b_ = Pile(), Pile(); ionic(ay - seat - .08, .14, a, b_, 14); iv.moved(a, (x, seat, z)); g.moved(b_, (x, seat, z))
        for z in np.linspace(zb + .5, zf - .6, 4): a = Pile(); a.lathe([(.07, 0), (.08, .05), (.045, .14), (.075, .5), (.045, .85), (.08, 1.22), (.07, ay - seat - .08)], n=16); g.moved(a, (x, seat, z))
    iv.v = iv.v; 
    # back: a tall lapis panel in a frame of cedar and gold, two posts with Victory's eagles, and a sun behind his head
    bt = 8.9; lp.box((0, (seat + bt) / 2, zb + .10), (X * 2 - .5, bt - seat, .14), .01); 
    for s in (-1, 1):
        c.box((s * (X - .12), (seat + bt + .1) / 2, zb + .08), (.44, bt + .1 - seat, .44), .03); [g.box((s * (X - .12), y, zb + .08), (.53, .11, .53), .03) for y in np.linspace(seat + .9, bt, 5)]; [rosette(g, (s * (X - .12), y, zb + .31), .15) for y in np.linspace(seat + 1.45, bt - .5, 4)]; g.lathe([(.16, bt + .1), (.26, bt + .18), (.18, bt + .30), (.10, bt + .34)], (s * (X - .12), 0, zb + .08), 24); eagle(g, (s * (X - .12), bt + .62, zb + .10), 1.35, -s * .15, .9)
    c.box((0, bt - .02, zb + .08), (X * 2 - .2, .34, .36), .03); meander(g, (-X + .36, zb + .27), (X - .36, zb + .27), bt - .13, .22, t=.03, normal=(0, 1)); g.sweep([(0, 0), (.05, .02), (.09, .08), (0, .10)], [(X - .1, bt + .15, zb + .26), (-X + .1, bt + .15, zb + .26)])
    for x in np.linspace(-1.35, 1.35, 5): palmette(g, (x, bt + .22, zb + .10), .62 if abs(x) > .1 else .9)
    hc = world([0, .83, 0]); zz = zb + .20
    for i in range(40): a = i * 2 * PI / 40; L = 1.62 if i % 2 == 0 else 1.28; t = np.linspace(.62, L, 6); g.tube(np.stack([t * math.sin(a), hc[1] + t * math.cos(a), np.full(6, zz + .03)], -1), .075 * (1 - (t - .62) / (L - .62)) ** .8 + .006, 6, side=(0, 0, 1), flat=.5)
    for r, w in ((.64, .07), (1.72, .05)): a = np.linspace(0, 2 * PI, 73); g.tube(np.stack([r * np.sin(a), hc[1] + r * np.cos(a), np.full(73, zz + .03)], -1), w, 8)
    for x in np.linspace(-1.35, 1.35, 4):
        for y in np.linspace(seat + .9, hc[1] - 1.95, 2): rosette(g, (x, y, zz - .02), .2)
    for p, n_, m in ((g, 'throne gold', GOLD()), (c, 'throne cedar', CEDAR()), (e, 'throne ebony', EBONY()), (iv, 'throne ivory', IVORY()), (lp, 'throne lapis', LAPIS()), (cr, 'throne crimson', stuff('velvet', (.36, .012, .016), .75, sheen=.8, hollow=.6))): p.make(n_, m)
    o = borrow('lion_head', GOLD(), .62); copies(o, [((s * (X + .02), ay - .22, Z0 + 1.38), 0, 1) for s in (-1, 1)])
def hall():
    st, g, lp, rd, bl = (Pile() for _ in range(5)); W, D0, D1 = 9.4, -3.9, 5.2; rng = np.random.default_rng(2)
    for i in range(3):  # steps of single blocks
        w, z0, z1, y = W + .9 - i * .45, D0 - .45 + i * .22, D1 + .75 - i * .35, i * .18
        for (a, b) in (((-w / 2, z1), (w / 2, z1)), ((-w / 2, z0), (w / 2, z0)), ((-w / 2, z0), (-w / 2, z1)), ((w / 2, z0), (w / 2, z1))):
            a, b = np.array(a), np.array(b); L = np.linalg.norm(b - a); n = round(L / 1.15); d = (b - a) / L; t = math.atan2(-d[1], d[0]); inn = np.array([0, np.sign(-a[1] - .0)]) if abs(d[0]) > .5 else np.array([-np.sign(a[0]), 0])
            if abs(d[0]) > .5: inn = np.array([0, -1. if a[1] > 0 else 1.])
            for j in range(n): c = a + d * (j + .5) * L / n + inn * .3; st.box((c[0], y + .09, c[1]), (L / n - .012, .18, .6), .014, t)
    nx, nz = 11, 10
    for i in range(nx):
        for j in range(nz): (st if (i + j) % 2 else bl).box((-W / 2 + .1 + (i + .5) * (W - .2) / nx, .50, D0 + .2 + (j + .5) * (D1 - D0 - .2) / nz), ((W - .2) / nx - .01, .09, (D1 - D0 - .2) / nz - .01), .006)
    H = 7.6; y = .54; r = .46; back = D0 + .55; cols = [(x, back) for x in (-4.1, -2.5, 2.5, 4.1)] + [(s * 4.1, z) for s in (-1, 1) for z in (back + 1.75, back + 3.5)]
    a, b = Pile(), Pile(); doric(H, r, a, b); c1, c2 = a.make('column', MARBLE()), b.make('column gold', GOLD()); pl = [((x, y, z), rng.random() * 6, 1) for x, z in cols]; pl = [((p), 0, 1) for p, t, s in pl]; copies(c1, pl); copies(c2, pl)
    # wall behind: crimson below, lapis above, shields
    wz = back - .02; rd.box((0, y + 1.3, wz - .30), (8.3, 2.6, .24), .0); lp.box((0, y + 5.1, wz - .30), (8.3, 5.0, .24), .0); g.sweep([(0, 0), (.05, .02), (.07, .09), (.05, .16), (0, .18)], [(4.1, y + 2.55, wz - .18), (-4.1, y + 2.55, wz - .18)]); [shield(g, rd, (s * 3.3, y + 5.0, wz - .15), .55) for s in (-1, 1)]; [rosette(g, (x, yy, wz - .17), .10) for x in np.linspace(-4, 4, 15) for yy in np.linspace(y + 3.2, y + 7.2, 8) if abs(x) > 2.3 and not (abs(abs(x) - 3.3) < .7 and abs(yy - y - 5) < .75)]
    # entablature on three sides
    e = y + H; ux = 4.1; path = [(ux + .42, back + 3.9), (ux + .42, back - .42), (-ux - .42, back - .42), (-ux - .42, back + 3.9)]; 
    def beam(y0, h, off, pile):
        pile.box((0, y0 + h / 2, back), (2 * ux + .84 + 2 * off, h, .84 + 2 * off), .012); [pile.box((s * ux, y0 + h / 2, back + 2.16), (.84 + 2 * off, h, 3.48 + 2 * off), .012) for s in (-1, 1)]
    beam(e, .42, 0, st); beam(e + .42, .07, .03, g); beam(e + .49, .50, -.02, lp); beam(e + .99, .06, .03, g); inner = [((-ux + .44, back + .44), (ux - .44, back + .44), (0, 1)), ((-ux + .42, back + 3.9), (-ux + .42, back + .44), (1, 0)), ((ux - .42, back + .44), (ux - .42, back + 3.9), (-1, 0)), ((-ux - .42, back + 3.92), (-ux + .42, back + 3.92), (0, 1)), ((ux - .42, back + 3.92), (ux + .42, back + 3.92), (0, 1)), ((ux + .42, back + 3.9), (ux + .42, back - .4), (1, 0)), ((-ux - .42, back - .4), (-ux - .42, back + 3.9), (-1, 0))]
    for a_, b_, nn in inner:
        a_, b_, nn = np.array(a_), np.array(b_), np.array(nn, float); L = np.linalg.norm(b_ - a_); n = max(1, round(L / .78)); d = (b_ - a_) / L; t = math.atan2(nn[0], nn[1]); meander(g, a_ + nn * .005, b_ + nn * .005, e + .12, .19, t=.022, normal=nn)
        for i in range(n + 1 if L > 1 else 0):
            p = a_ + d * np.clip(i * L / n, .14, L - .14); [st.box((*(p + d * k * .095 + nn * .02)[:1], e + .74, (p + d * k * .095 + nn * .02)[1]), (.072, .46, .08), .018, t) for k in (-1, 0, 1)]
            if i < n: m = a_ + d * (i + .5) * L / n; rosette(g, (m[0], e + .74, m[1]), .17, t, 10)
    for yy, dd, hh in ((e + 1.05, .46, .34),): 
        full = [(ux + .42, back + 3.92), (ux + .42, back - .42), (-ux - .42, back - .42), (-ux - .42, back + 3.92), (-ux + .42, back + 3.92), (-ux + .42, back + .42), (ux - .42, back + .42), (ux - .42, back + 3.92)]; st.sweep(cornice(dd, hh), [(x, yy, z) for x, z in full], True); dentils(st, full, yy + .06, .09, .12, True); k = len(full); g.sweep([(dd - .01, hh - .07), (dd + .03, hh - .05), (dd + .03, hh), (dd - .02, hh + .03)], [(x, yy, z) for x, z in full], True); st.box((0, yy + hh / 2, back), (2 * ux + .8, hh, .8)); [st.box((s * ux, yy + hh / 2, back + 2.1), (.8, hh, 3.6)) for s in (-1, 1)]; roof = yy + hh
    for s in (-1, 1): palmette(g, (s * ux, roof, back + 4.05), 1.25); [palmette(g, (s * (ux - .5), roof, back + k), .62, -s * PI / 2) for k in (.9, 1.9, 2.9)]; 
    # pediment behind the throne, a sun in its field
    ph = 1.75; hw = ux + .75; zc = back; st.plate([(-hw, 0), (hw, 0), (0, ph)], .5, (0, roof - .02, zc - .3)); lp.plate([(-hw + .9, .0), (hw - .9, .0), (0, ph - .38)], .03, (0, roof + .10, zc + .2))
    for s in (-1, 1): L = math.hypot(hw, ph); an = math.atan2(ph, hw); q = Pile().box((0, .09, 0), (L + .1, .20, .95), .03).box((0, .22, .05), (L + .2, .10, 1.10), .03); R = np.array([[math.cos(an), -math.sin(an) * -s, 0], [math.sin(an) * -s, math.cos(an), 0], [0, 0, 1]]); R = np.array([[math.cos(an), s * math.sin(an), 0], [-s * math.sin(an), math.cos(an), 0], [0, 0, 1]]); st.moved(q, (s * hw / 2, roof + ph / 2 + .0, zc), R); q = Pile().box((0, .29, .58), (L + .2, .06, .06), .01); g.moved(q, (s * hw / 2, roof + ph / 2, zc), R)
    palmette(g, (0, roof + ph + .18, zc + .1), 1.5); [palmette(g, (s * (hw - .1), roof + .2, zc + .1), .9) for s in (-1, 1)]
    for i in range(24): a = i * 2 * PI / 24; t = np.linspace(.16, .62 if i % 2 else .46, 5); g.tube(np.stack([t * np.sin(a), roof + .62 + t * np.cos(a), np.full(5, zc + .26)], -1), .035 * (1 - (t - .16) / .5) + .006, 6); 
    g.ball((0, roof + .62, zc + .25), (.18, .18, .1), 16); [eagle(g, (s * 1.75, roof + .30, zc + .22), .72, -s * .2, .5) for s in (-1, 1)]
    # pool of oil in front that mirrors him
    pz0, pz1 = 2.55, 4.55; st.sweep([(0, 0), (.0, .16), (.20, .16), (.20, 0)], [(-2.1, .54, pz1), (-2.1, .54, pz0), (2.1, .54, pz0), (2.1, .54, pz1)][::-1], True); pool = Pile().box((0, .60, (pz0 + pz1) / 2), (4.2, .04, pz1 - pz0)).make('pool', stuff('oil', (.006, .006, .010), .03, hollow=0, bump=.02, fine=.3, coat=1.))
    P = Pile(); [tripod(P, (s * 3.35, .54, 3.6), 1.75, .50) for s in (-1, 1)]; P.make('tripods', GOLD())
    for s in (-1, 1): fire((s * 3.35, 2.2, 3.6), 1.15, int(s) + 3); lamp((s * 3.35, 3.0, 3.7), 330 if NIGHT[0] else 150, (1., .42, .12), .25)
    for p, n_, m in ((st, 'hall stone', MARBLE()), (g, 'hall gold', GOLD()), (lp, 'hall lapis', LAPIS()), (rd, 'hall crimson', CRIMSON()), (bl, 'hall floor', stuff('bluestone', (.06, .09, .14), .25, tex='marble_01', size=2., texmix=.8, coat=.4))): p.make(n_, m)
def setting():
    def hgt(x, z): d = np.clip((np.hypot(x * .8, z) - 11) / 45, 0, 1); return -.02 + d ** 1.5 * 20 * fbm(x + 90, z + 40, 1.2 * 20, 3) * (z < 5) + (fbm(x, z, 5., 5) - .5) * .25 * np.clip((np.hypot(x, z) - 7.5) / 4, 0, 1)
    ground(hgt, sward(), 75, 360, -95, 40); q = cypress(6.5, 1); r = np.random.default_rng(6); pl = []
    for x, z in [(-8.5, -4), (-10.2, -7), (8.7, -4.5), (10.6, -7.5), (-13, -10), (13.5, -11), (-16, -6), (16, -5)] + [(r.uniform(-45, 45), r.uniform(-50, -14)) for _ in range(60)]: pl.append(((x, float(hgt(np.array([x]), np.array([z]))[0]) - .1, z), r.random() * 6, r.uniform(.75, 1.25)))
    copies(q, pl); t = borrow('island_tree_02', None, 5.2); copies(t, [((x, float(hgt(np.array([float(x)]), np.array([float(z)]))[0]), z), r.random() * 6, r.uniform(.7, 1.2)) for x, z in ((-7.6, 1.5), (7.9, 1.), (-12, -3), (12.5, -2.5), (-9, -13), (7, -15), (18, -14), (-19, -15))])
def fire(at, h, seed=0):
    """Tongues of flame: gold at the root, red at the tips (as in ephesus.py)."""
    m = MATS.get('fire')
    if not m:
        m = stuff('fire', (0, 0, 0), 1., emit=(1, .3, .02), glow=1., hollow=0, bump=0); n = N(m); b = n.n['Principled BSDF']; c = n('VertexColor', layer_name='heat'); n.to(b.inputs['Emission Color'], c.outputs[0]); b.inputs['Emission Strength'].default_value = 1.9; b.inputs['Specular IOR Level'].default_value = 0.
    r = np.random.default_rng(seed); o = Pile(); heat = []
    for i in range(11):
        a = i * 2.4; d = h * .24 * (i / 11) ** .6; k = h * (1. if i == 0 else r.uniform(.42, .85)) * (1 - .35 * d / (h * .24)); t = np.linspace(0, 1, 13); w = h * .13 * np.clip(t / .22, .25, 1) ** .7 * (1 - t) ** .75 + .002; sw = .09 * h * t; o.tube(np.stack([d * math.sin(a) * (1 - .5 * t) + sw * np.sin(t * 5 + a * 2), k * t, d * math.cos(a) * (1 - .5 * t) + sw * np.cos(t * 4.4 + a)], -1), w, 9); q = np.repeat(t, 9); heat.append(np.stack([1. - .25 * q, .44 * (1 - q) ** 1.5 + .085, .02 * (1 - q) ** 3], -1))
    x = mesh('fire', np.concatenate(o.v), o.f, m, colours=dict(heat=np.concatenate(heat))); x.visible_shadow = False; return place(x, at)
def sky(kind):
    """The shared light; what the eye sees behind him is a thunderstorm that gathers over the last of the sun."""
    night = kind == 'night'; light(kind, **(dict(sun=(-48, 40), power=1.1, tint=(.34, .52, 1.), strength=.12, exposure=.25) if night else dict(power=6.4) if kind == 'gold' else {}))
    w = bpy.context.scene.world; n = N(w); bg = n.n['Background']; c = bg.inputs[0].links[0].from_socket; d = n('TexCoord').outputs['Generated']; z = n('SeparateXYZ', {0: d}).outputs[2]
    base = n.ramp(z, (0., (.10, .10, .20)), (.12, (.030, .055, .15)), (.45, (.008, .016, .065)), (1., (.002, .004, .02))) if night else n.ramp(z, (0., (1.5, .62, .22)), (.055, (1.05, .46, .26)), (.14, (.34, .25, .34)), (.26, (.060, .13, .27)), (.6, (.018, .05, .13)))
    m = n('Mapping', {'Vector': d, 'Scale': (1., 1., 2.6)}).outputs[0]; k = n.ramp(n.noise(.42, 9, .62, m, 1.1), (.42, 0.), (.80, 1.)); k = n.math('MULTIPLY', k, n.ramp(z, (.03, 0.), (.16, .85))); edge = n.ramp(n.noise(.42, 9, .62, m, 1.1), (.46, (.0, .0, .0)), (.52, (.16, .30, .55) if night else (.95, .50, .42)), (.60, (.012, .02, .055) if night else (.055, .07, .12)))
    seen = n.mix(k, base, edge)
    if night: v = n('TexVoronoi', {'Vector': d, 'Scale': 150.}); s = n.ramp(v.outputs['Distance'], (.0, 1.), (.045, 0.)); seen = n.mix(n.math('SUBTRACT', 1., k), seen, n.mix(1., seen, n.mix(s, (0, 0, 0, 1), (.7, .8, 1., 1)), 'ADD'))
    bg2 = n('Background', {0: seen, 1: 1.15 if night else .95}); mx = n('MixShader', {0: n('LightPath').outputs['Is Camera Ray'], 1: bg.outputs[0], 2: bg2.outputs[0]}); n.l.new(mx.outputs[0], n.n['World Output'].inputs[0])
NIGHT = [False]
def build(look='statue', land=True, only=False):
    B, b, h = zeus(look)
    if only: thunderbolt(B); return
    sceptre(B); lightning(B) if look == 'living' else thunderbolt(B); throne(); hall()
    if look != 'living' and not NIGHT[0]: lamp((-5.2, 9.6, 8.6), 440, (1., .76, .48), .35); lamp((4.6, 9.0, 4.0), 90, (.62, .78, 1.), .8)
    if NIGHT[0]: lamp((0, 3.2, 5.6), 130, (1., .50, .20), .8); lamp((3.0, 9.2, -1.2), 150, (.35, .6, 1.), .6)
    if land: setting()
VIEWS = dict(front=((-3.2, 3.3, 27.), (0, 5.9, 0), 27), hero=((-6.3, 2.0, 16.6), (-.15, 6.35, 0), 38.5), bust=((-2.2, 6.6, 9.3), (-.15, 7.1, 0), 37), feet=((-2.6, 3.4, 10.), (0, 1.9, 1.6), 24), side=((-15., 6.5, 8.), (0, 5.6, 0), 30), grip=((-5.2, 7.4, 8.6), (-2.75, 6.5, 1.0), 13), left=((3.4, 7.2, 9.0), (2.0, 6.5, .9), 22), fist=((-4.2, 7.0, 9.0), (-2.15, 6.45, .6), 33), face=((-1.5, 7.9, 5.0), (.02, 8.05, 0), 21), robe=((-1.6, 4.6, 8.5), (0, 4.7, 0), 27))
if __name__ == '__main__':
    import argparse; a = argparse.ArgumentParser(); a.add_argument('--view', default='hero'); a.add_argument('--light', default='gold'); a.add_argument('--w', type=int, default=640); a.add_argument('--h', type=int, default=800); a.add_argument('--s', type=int, default=16); a.add_argument('--look', default='statue'); a.add_argument('--only', action='store_true'); a.add_argument('--bare', action='store_true'); a.add_argument('--out', default=''); o = a.parse_args()
    start(); NIGHT[0] = o.light == 'night'; sky(o.light); build(o.look, not o.bare, o.only); print('triangles', sum(len(x.data.polygons) for x in bpy.data.objects if x.type == 'MESH'))
    for v in o.view.split(','): camera(*VIEWS[v]); f = o.out or f'out/zeus-{v}-{o.light}.png'; picture(f, o.w, o.h, o.s); bloom(f)
