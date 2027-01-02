"""The statues of the lighthouse: Poseidon (gold, on the dome), a Triton (bronze, four corners), the king as pharaoh and the queen as Isis (granite, at the gate).
Each is made once and kept in out/alexandria-NAME.npz as parts {name: points, triangles}; feet (or foot of the tails) at 0, the body one unit high.
    python3 alexandria_figures.py [names]"""
import sys, numpy as np, bpy, human, pose, muscle, people
from human import unit, about, rotation
from pose import rx, ry, rz, A
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d
PI = np.pi; BI = human.BONES.index
FIST = {0: (18, 30, 20), 1: (30, 34, 40), 2: (72, 92, 50), 3: (74, 94, 50), 4: (76, 94, 50), 5: (78, 92, 48)}
OPEN = {0: (0, 0, 0), 1: (4, 6, 8), 2: (4, 8, 6), 3: (8, 12, 8), 4: (12, 16, 10), 5: (16, 20, 12)}
def fewer(v, f, n):
    f = np.asarray(f); f = np.r_[f[:, :3], f[:, [0, 2, 3]]] if f.shape[1] == 4 else f
    if len(f) <= n: return v, f
    m = bpy.data.meshes.new('d'); u = np.unique(f); i = np.full(len(v), -1); i[u] = np.arange(len(u)); m.from_pydata(v[u].tolist(), [], i[f].tolist()); m.validate(); o = bpy.data.objects.new('d', m); bpy.context.scene.collection.objects.link(o); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = n / len(f); d.use_collapse_triangulate = True
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles(); V = np.empty(len(e.vertices) * 3); e.vertices.foreach_get('co', V); F = np.empty(len(e.loop_triangles) * 3, np.int32); e.loop_triangles.foreach_get('vertices', F); V, F = V.reshape(-1, 3).copy(), F.reshape(-1, 3).copy(); bpy.data.objects.remove(o); return V, F
class Bag:
    """Parts of a figure, gathered by name."""
    def __init__(o): o.p = {}
    def add(o, k, v, f):
        f = np.asarray(f); f = np.r_[f[:, :3], f[:, [0, 2, 3]]] if f.shape[1] == 4 else f; V, F = o.p.setdefault(k, ([], [])); F.append(f + sum(map(len, V))); V.append(np.asarray(v, float)); return o
    def pile(o, k, P): 
        f = []
        for x in P.f: f += [[x[0], x[i], x[i + 1]] for i in range(1, len(x) - 1)]
        return o.add(k, np.concatenate(P.v), np.array(f))
    def done(o, name, low, high, **most):
        out = {}; o.p = {k: tuple([x] for x in fewer(np.concatenate(V), np.concatenate([np.asarray(f) for f in F]), most[k])) if k in most else (V, F) for k, (V, F) in o.p.items()}
        for k, (V, F) in o.p.items(): v = (np.concatenate(V) - [0, low, 0]) / high; out[k + ':v'] = v.astype(np.float32); out[k + ':f'] = np.concatenate(F).astype(np.int32)
        np.savez(f'out/alexandria-{name}.npz', **out); print(name, {k: sum(map(len, F)) for k, (V, F) in o.p.items()}, 'total', sum(len(x) for k, x in out.items() if k[-1] == 'f'))
def grid(P, closed=False):
    """(n, m, 3) points to a sheet; closed: the second direction runs round."""
    n, m = P.shape[:2]; i = np.arange(n * m).reshape(n, m); i = np.c_[i, i[:, :1]] if closed else i; return P.reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
def hull(p, phi, c):
    """How far cloth stretched round the points p (x, z) stands from c in the directions phi."""
    th = np.linspace(0, 2 * PI, 120, endpoint=False); h = ((p - c) @ np.stack([np.sin(th), np.cos(th)])).max(0); d = np.cos(phi[:, None] - th[None]); return np.where(d > .05, h[None] / np.maximum(d, .05), 9).min(1)
def wrap(pts, ys, n, pad=.008, thick=.02, soft=2.):
    """Cloth round a body: centre and radius per ring."""
    phi = np.linspace(0, 2 * PI, n, endpoint=False); R, C = [], []
    for y in ys: s = pts[np.abs(pts[:, 1] - y) < thick][:, [0, 2]]; c = (s.max(0) + s.min(0)) / 2; R.append(hull(s, phi, c)); C.append(c)
    R, C = gaussian_filter1d(np.array(R), soft, axis=0, mode='nearest') + pad, gaussian_filter1d(np.array(C), soft, axis=0, mode='nearest'); return phi, R, C
def rings(phi, R, C, ys): return np.stack([C[:, :1] + R * np.sin(phi), np.broadcast_to(np.asarray(ys)[:, None] if np.ndim(ys) == 1 else ys, R.shape), C[:, 1:] + R * np.cos(phi)], -1)
def pleats(phi, n, seed=0, vary=.6):
    r = np.random.default_rng(seed); w = np.cumsum(1 - vary / 2 + vary * r.random(n)); w = np.r_[0, w] / w[-1] * 2 * PI; k = np.interp(phi, w, np.arange(n + 1)); f = k % 1; return (np.clip(np.sin(PI * np.clip(f / .72, 0, 1)), 0, 1) ** .8 - .45) * (.6 + .4 * r.random(n + 1))[k.astype(int).clip(0, n)]
class Man(pose.Body):
    """Any body of ours, also a woman's; arms can be sent to a place."""
    def __init__(o, name, hands, woman=False):
        if not woman: super().__init__(name, hands); return
        b = human.base(); T = human.target; u = 'macrodetails/universal-female-young-averagemuscle-averageweight'; v = b.v + .55 * T('macrodetails/caucasian-female-young') + .35 * T('macrodetails/african-female-young') + .10 * T('macrodetails/asian-female-young') + .6 * T(u) + .4 * T(u.replace('averageweight', 'minweight')) + .8 * T('macrodetails/proportions/female-young-averagemuscle-averageweight-idealproportions') + .35 * T('breast/female-young-averagemuscle-averageweight-averagecup-maxfirmness')
        for s, how in hands.items(): v = human.curl(v, how, s)
        o.J = pose.joints(v); o.v0 = v; o.W0 = human.gameweights(); o.S2, o.q2 = human._whole(2); o.h = np.zeros(o.S2.shape[0]); o.p = None
    def reach(o, how, s, to, elbow, grip=None):
        """Arm s sent so that what the hand holds lies at `to`; elbow: the way it points."""
        how = dict(how); 
        if grip is not None: how['grip' + s] = grip
        want = np.array(to, float)
        for _ in range(12):
            h = dict(how, **{'_hand' + k: o.hold(k)[1:] for k in 'LR'}); o.G, o.P = pose.frames(o.J, h); o.big = h.get('size', {}); c = o.handle(s)[0]; w = want - (c - o.P['hand' + s]) if _ else want; a = o.P['arm' + s]; L1, L2 = (np.linalg.norm(o.J[x + s] - o.J[y + s]) for x, y in (('fore', 'arm'), ('hand', 'fore'))); d = w - a; D = np.clip(np.linalg.norm(d), .05, (L1 + L2) * .995); d = unit(d); e = np.array(elbow, float); e = unit(e - d * (e @ d)); x = (L1 ** 2 + D ** 2 - L2 ** 2) / (2 * D); m = a + d * x + e * np.sqrt(max(L1 ** 2 - x ** 2, 0)); how['arm' + s] = (unit(m - a), 0); how['fore' + s] = (unit(a + d * D - m), 0)
        return how
    def part(o, v, *bones): w = o.S2 @ o.W0[:, [BI(x) for x in bones]].sum(1); u = np.unique(o.q2); return v[u[w[u] > .5]]
def locks_(B, v, bag0, name, seed=3, beard=1., most=14000):
    """Hair and beard in few, strong locks."""
    import locks; H = locks.Head(B, v); bag = Bag(); rng = np.random.default_rng(seed); ey = (H.eye['l'] + H.eye['r']) / 2; V, n = H.v[H.skin], H.n[H.skin]; x, y, z = V[:, 0], V[:, 1] - ey[1], V[:, 2] - ey[2]; ax = np.abs(x)
    def pick(m, k, apart):
        i = np.nonzero(m)[0]; rng.shuffle(i); out = []
        for j in i:
            if len(out) >= k: break
            if not out or (np.linalg.norm(V[out] - V[j], axis=1) > apart).all(): out.append(j)
        return np.array(out)
    def put(i, d, L, off, cb, fall, wave, rad, steps=11):
        S, N = H.grow(V[i], d, L, off, cb, fall, wave, steps=steps, rng=rng); u = np.linspace(0, 1, steps + 1); pr = np.clip(u / .12, .3, 1) ** .6 * np.clip((1 - u) / .55, 0, 1) ** .8 + .03
        for k in range(len(i)): a, f = locks.lock(S[k], rad * rng.uniform(.8, 1.2) * pr, N[k], n=7, flat=.62, ridges=2, twist=rng.normal(0, .4), seed=rng.random() * 6); bag.add(name, H.out(a), f)
    line = .066 - .9 * np.clip(ax - .045, 0, 1); scalp = (y > line) & (z < .075) | (z < -.062) & (y > -.065) | (y > 0) & (z < -.045); cb = lambda p: unit(np.stack([p[:, 0] * 9., .28 - 9 * np.clip(-(p[:, 2] - ey[2]) - .04, 0, .2), np.full(len(p), -1.)], 1))
    for k, ap, off, L, r in ((150, .0115, .004, .20, .0135), (90, .014, .014, .18, .0125)): i = pick(scalp, k, ap); put(i, n[i] * .7 + cb(V[i]), L * rng.uniform(.8, 1.15, len(i)), off, cb, .9, (.010, 1.5), r)
    m = -.070; ck = (y < -.034 - .75 * np.clip(.060 - ax, 0, 1)) & (y > m - .075) & (z > -.062) & ~((ax < .030) & (y > m - .010)) & (n[:, 2] > -.5); bb = lambda p: unit(np.stack([p[:, 0] * 4.5, np.full(len(p), -1.), .55 * np.ones(len(p))], 1))
    for k, ap, off in ((120, .0095, .005), (80, .011, .014)): i = pick(ck, k, ap); put(i, n[i] * .8 + bb(V[i]), beard * .075 * (.62 + .95 * np.clip(1 - ax[i] / .065, 0, 1)) * rng.uniform(.8, 1.2, len(i)), off, bb, .7, (.006, 1.3), .0095)
    lip = (y > m + .006) & (y < m + .030) & (ax < .036) & (z > 0); mb = lambda p: unit(np.stack([np.sign(p[:, 0]), -.42 - 9 * np.clip(np.abs(p[:, 0]) - .02, 0, .06), .10 + 0 * p[:, 0]], 1)); i = pick(lip, 34, .005); put(i, n[i] * .5 + mb(V[i]), rng.uniform(.045, .06, len(i)), .005, mb, .35, (.002, 1.), .0065); V, F = bag.p[name]; bag0.add(name, *fewer(np.concatenate(V), np.concatenate(F), most))
def poseidon():
    import kit, orn; B = Man('zeus', dict(l=OPEN, r=FIST)); bag = Bag()
    how = dict(hips=ry(-6) @ rz(4), spine=rz(-3) @ rx(-2), chest=rz(-4) @ rx(-4) @ ry(8), neck=ry(8), head=ry(16) @ rx(2), thighL=((.20, -1, .22), 0), shinL=((.06, -1., -.22), 0), thighR=((-.10, -1, .02), 0), shinR=((-.06, -1, -.06), 0), footL=ry(16), footR=ry(-14), armL=((.90, -.14, .28), 0), foreL=((.86, .16, .48), 0), size=dict(head=1.10, handL=1.1, handR=1.1), wide=dict(arm=1.16, fore=1.14))
    how = B.reach(how, 'R', (-.60, .86, .16), (-1, -.5, -.1), (.02, 1., .0)); v = B.pose(how); low = v[np.unique(B.q2)][:, 1].min(); bag.add('skin', *fewer(v, B.q2, 22000)); locks_(B, v, bag, 'hair')
    # the cloak round his hips down to the shins, its upper edge rolled, falling lower on the right
    legs = B.part(v, 'hips', 'spine', 'thighL', 'thighR', 'shinL', 'shinR'); n = 220; ys = np.linspace(.17, -.66, 46); phi, R, C = wrap(legs, ys, n, .014, .022, 2.2); t = np.linspace(0, 1, 46)[:, None]; pl = np.stack([np.roll(pleats(phi, 24, 4), int(k * 7)) for k in np.linspace(0, 1, 46)]); R = R * (1 + .05 * t) + pl * (.010 + .034 * t) ; drop = ys[:, None] + (-.05 * np.sin(phi + .8) * 1 - .04 * np.cos(phi * 1)) * np.ones_like(R) * (1 - .4 * t) - t * .05 * np.sin(phi - .6); bag.add('cloth', *grid(rings(phi, R, C, drop), True))
    P = kit.Pile(); top = rings(phi, R, C, drop)[1]; out = unit(np.stack([np.sin(phi), 0 * phi, np.cos(phi)], -1))
    for k, (dy, r, o_) in enumerate(((.0, .022, .006), (.030, .020, .004), (-.032, .022, .010), (.058, .016, -.004))): q = top[np.r_[0:n:3, 0]] + out[np.r_[0:n:3, 0]] * o_ + np.stack([0 * phi, dy + .010 * np.sin(phi * 3 + k * 2), 0 * phi], -1)[np.r_[0:n:3, 0]]; P.tube(q, r, 8)
    # over the left shoulder and down behind
    sk = B.part(v, 'hips', 'spine', 'chest', 'neck', 'armL'); T = cKDTree(sk); Nn = human.vnormals(v, B.q2); w_ = B.S2 @ B.W0[:, [BI(x) for x in ('hips', 'spine', 'chest', 'neck', 'armL')]].sum(1); u = np.unique(B.q2); un = Nn[u[w_[u] > .5]]; sh = B.P['armL'] + A(-.085, .10, .0)
    way = np.array([(-.13, .16, .17), (-.02, .24, .19), (.07, .38, .20), (.12, .52, .15), sh + [0, .02, .03], sh + [.0, .0, -.06], (.12, .50, -.16), (.06, .32, -.18), (-.06, .18, -.17)]); from scipy.interpolate import CubicSpline; s = np.linspace(0, len(way) - 1, 44); c = CubicSpline(np.arange(len(way)), way)(s); side = unit(np.cross(np.gradient(c, axis=0), unit(c - A(0, .35, 0))))
    for k in range(6):
        q = c + side * ((k - 2.5) * .030 + .006 * np.sin(s * 2 + k))[:, None]; d, i = T.query(q); q = sk[i] + un[i] * (.012 + .006 * (k % 2)); q = gaussian_filter1d(q, 1.4, axis=0, mode='nearest'); P.tube(q, .021 + .004 * np.sin(s * 1.7 + k), 8)
    # its end thrown over the left forearm, blowing back
    a, b_ = B.P['foreL'], B.P['handL']; m = a * .45 + b_ * .55
    for k in range(7): x = (k - 3) * .026; t1 = np.linspace(0, 1, 18); q = m + unit(b_ - a) * x + np.stack([.10 * t1 ** 1.5 + .012 * np.sin(t1 * 7 + k), .055 * (1 - (t1 * 5 - 1) ** 2).clip(-1) * (t1 < .4) - .52 * np.clip(t1 - .2, 0, 1) - .03 * abs(k - 3) * t1, -.07 - .10 * t1 + .10 * (1 - t1 * 4).clip(0) + .015 * np.cos(t1 * 8 + k)], -1); P.tube(q, .020 * np.clip((1.04 - t1) * 5, .25, 1), 7)
    bag.pile('cloth', P)
    # the trident
    P = kit.Pile(); c, d, _ = B.handle('R'); d = unit(d); foot = c - d * ((c[1] - low - .01) / d[1]); H = 2.20; R_ = rotation(A(0, 1, 0), d); q = kit.Pile(); q.lathe([(.022, 0), (.030, .02), (.016, .06), (.016, H - .42), (.030, H - .40), (.034, H - .37), (.022, H - .34), (.034, H - .31), (.018, H - .28)], n=14)
    for x in (-1, 0, 1):
        y0 = H - .27; pts = [(0, y0, 0), (0, y0 + .1, 0), (0, H + .04, 0)] if x == 0 else [(0, y0, 0), (x * .07, y0 + .02, 0), (x * .125, y0 + .08, 0), (x * .135, y0 + .17, 0), (x * .125, H - .02, 0)]; q.tube(pts, .015, 8); e = np.array(pts[-1]); q.tube([e - [0, .05, 0], e - [0, .02, 0], e + [0, .03, 0], e + [0, .11, 0]], [.014, .034, .022, .002], 8, flat=.5, side=(0, 0, 1))
    P.moved(q, foot, R_ @ ry(20)); bag.pile('trident', P)
    # a crown of rays and a wreath
    Hd = B.P['head']; G = B.G['head']; P = kit.Pile(); q = kit.Pile(); an = np.linspace(0, 2 * PI, 33); q.tube(np.stack([.098 * np.sin(an), 0 * an + .118, .118 * np.cos(an) - .002], -1), .010, 7); [q.tube([(.098 * np.sin(x), .12, .118 * np.cos(x)), (.15 * np.sin(x), .225, .17 * np.cos(x))], [.013, .002], 6) for x in np.linspace(-1.9, 1.9, 11)]; P.moved(q, Hd + G @ A(0, .025, .02) * 1.1, G, 1.1); bag.pile('trident', P)
    bag.done('poseidon', low, 1.736, skin=15000, hair=8500, cloth=16000)
def triton():
    import kit, orn; B = Man('zeus', dict(l=FIST, r=FIST)); bag = Bag(); how = dict(hips=rx(0), spine=rx(-4) @ rz(3), chest=rx(-7) @ rz(3) @ ry(-6), neck=rx(-8) @ ry(-12), head=rx(-16) @ ry(-22), thighL=((.3, -1, .1), 0), thighR=((-.3, -1, .1), 0), size=dict(head=1.12, handL=1.15, handR=1.15), wide=dict(arm=1.2, fore=1.2))
    h = dict(how, **{'_hand' + k: B.hold(k)[1:] for k in 'LR'}); G, P_ = pose.frames(B.J, h); mo = human.base().joint['mouth']; mouth = G['head'] @ (B.v0[mo].mean(0) - B.J['head']) * 1.12 + P_['head']; f = unit(G['head'] @ A(0, .02, 1)); dirn = unit(f + A(0, .55, 0) + G['head'] @ A(-.5, 0, 0)); g0 = mouth + f * .02
    how = B.reach(how, 'R', g0 + dirn * .17 + A(0, -.01, 0), (-1, -.5, .1), dirn); how = B.reach(how, 'L', (.50, .28, .22), (1, -.2, -.6), (.10, 1, .10)); v = B.pose(how); keep = (v[:, 1] > .10) | (B.S2 @ B.W0[:, [BI(x) for x in ('foreL', 'handL', 'armL', 'foreR', 'handR')]].sum(1) > .5); q = B.q2[keep[B.q2].all(1)]; bag.add('skin', *fewer(v, q, 15000)); locks_(B, v, bag, 'skin', 7, .9, 7000)
    # two tails in place of legs, curling out and up, with scales and a fin
    from scipy.interpolate import CubicSpline; P = kit.Pile(); n = 20
    for s in (-1, 1):
        way = np.array([(s * .055, .17, -.005), (s * .10, .02, .02), (s * .17, -.17, .09), (s * .30, -.32, .10), (s * .47, -.34, .03), (s * .59, -.22, -.05), (s * .57, -.06, -.08), (s * .47, .01, -.06), (s * .41, .10, -.05), (s * .47, .20, -.06)]); t = np.linspace(0, 1, 60); c = CubicSpline(np.linspace(0, 1, len(way)), way)(t); r = np.interp(t, [0, .1, .25, .5, .75, .92, 1], [.105, .125, .122, .088, .050, .026, .020]); T = unit(np.gradient(c, axis=0)); u = A(0, 0, 1); V = []
        for i in range(60): u = unit(u - T[i] * (u @ T[i])); w = np.cross(T[i], u); a = np.linspace(0, 2 * PI, n, endpoint=False); k = t[i] * 26; sc = 1 + .09 * np.abs(np.sin(PI * k + (a * n / 4))) * np.abs(np.cos(a * n / 4)) ; V.append(c[i] + (r[i] * sc)[:, None] * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w))
        bag.add('skin', *grid(np.array(V), True)); e, d = c[-1], T[-1]
        for h_ in (-1, 0, 1): m = np.linspace(0, 1, 9); b = unit(d + A(s * 1., .1, .0) * h_ * .95); L = .26 if h_ else .17; cc = e + np.outer(m * L, b) + np.outer(-.06 * m ** 2, d); P.tube(cc, .058 * np.sin(PI * (m * .86 + .10)) ** .7, 8, flat=.28, side=(0, 0, 1))
        for i in range(12, 46, 4): w = unit(c[i] - A(s * .33, -.10, 0)); w = unit(w - T[i] * (w @ T[i])); orn.feather(P, c[i] + w * r[i] * .7, c[i] + w * (r[i] + .07) - T[i] * .0 + T[i] * .06, .028, 5, unit(np.cross(w, T[i])))
    for y, L, m in ((.13, .15, 12), (.185, .12, 12)):  # leaves of weed round his hips
        for i in range(m): a = i * 2 * PI / m + (y > .15) * .26; orn.leaf_curl(P, (.172 * np.sin(a), y + .03, .148 * np.cos(a) + .005), a, .046, -L, .05, -.25, 7)
    # the shell: a long trumpet with a twisted tip
    t = np.linspace(0, 1, 40); up_ = unit(np.cross(dirn, A(1, 0, 0))); up_ = up_ if up_[1] > 0 else -up_; c = g0 + np.outer(t * .50, dirn) + np.outer(.16 * t ** 2.2, up_); r = .012 + .105 * t ** 2.4 + .022 * np.exp(-((t - .33) / .13) ** 2); r *= 1 + .12 * np.sin(t * 60) * (t < .8); P.tube(c, r, 16); rim = c[-1]; d = unit(c[-1] - c[-3]); [P.ball(rim + d * .004 + (.108 * (np.cos(a) * up_ + np.sin(a) * np.cross(d, up_))), .016, 6) for a in np.linspace(0, 2 * PI, 14, endpoint=False)]
    bag.pile('fins', P); P = kit.Pile(); c, d, _ = B.handle('L'); d = unit(d); R_ = rotation(A(0, 1, 0), d); q = kit.Pile(); q.tube([(0, -.62, 0), (0, .42, 0)], .014, 8)
    for x in (-1, 0, 1): pts = [(0, .36, 0), (x * .075, .41, 0), (x * .085, .50 + .06 * (x == 0), 0), (x * .08, .60 + .05 * (x == 0), 0)]; q.tube(pts, [.014, .014, .013, .003], 7)
    P.moved(q, c, R_); bag.pile('fins', P); low = -.445; bag.done('triton', low, 1.36, skin=17000, fins=6000)
def regal(B, v, bag, queen):
    """Striped headcloth with its front ends, broad collar, arm rings."""
    import kit; G, Hd, z = B.G['head'], B.P['head'], B.big.get('head', 1.); o = lambda p: (np.asarray(p, float) - B.J['head']) * z @ G.T + Hd; i_ = lambda p: (p - Hd) @ G / z + B.J['head']; h = i_(B.part(v, 'head')); eye = np.mean([B.v0[human.base().joint[k + '-eye']].mean(0) for k in 'lr'], 0); top = h[:, 1].max(); y0 = eye[1] + .035; cz = eye[2] - .078
    n = 90; phi = np.linspace(.98, 2 * PI - .98, n); ys = np.linspace(y0, y0 - .30 - .04 * queen, 64); P = np.zeros((64, n, 3)); stripe = lambda k: .0022 * np.sin(k)
    for i, y in enumerate(ys):
        t = i / 63; a = np.linspace(0, 2 * PI, n); wx = np.interp(t, [0, .3, .62, .80, 1], [.086, .108, .140 - .022 * queen, .150 - .030 * queen, .135 - .020 * queen]); wz = np.interp(t, [0, .4, .8, 1], [.112, .118, .10, .085]); ed = np.interp(t, [0, .25, .5, 1], [.95, .92, .88, .78]); ph = np.linspace(ed, 2 * PI - ed, n); r = 1 / np.sqrt((np.sin(ph) / wx) ** 2 + (np.cos(ph) / wz) ** 2); r += (.0030 * np.sign(np.sin(y * 420))) if not queen else .0035 * np.sin(ph * 34); P[i] = np.stack([r * np.sin(ph), np.full(n, y), cz + r * np.cos(ph) * (1 - .15 * t)], -1)
    vv, f = grid(P); row = np.repeat(np.arange(63), n - 1); s = (np.sin((ys[:-1] + ys[1:])[row] / 2 * 420) > 0) if not queen else np.ones(len(row), bool)
    bag.add('gold', o(vv), f[s]); 
    if (~s).any(): bag.add('blue', o(vv), f[~s])
    # cap
    u = np.linspace(0, 1, 14); cap = np.stack([np.stack([.088 * np.cos(x * PI / 2) ** .8 * np.sin(a), np.full(48, y0 + (top + .012 - y0) * np.sin(x * PI / 2)), cz + .114 * np.cos(x * PI / 2) ** .8 * np.cos(a)], -1) for x in u for a in [np.linspace(0, 2 * PI, 48, endpoint=False)]]); bag.add('gold', *(lambda a, b: (o(a), b))(*grid(cap, True)))
    Q = kit.Pile(); a = np.linspace(-1.5, 1.5, 21); Q.tube(np.stack([.090 * np.sin(a), 0 * a + y0 - .002, cz + .117 * np.cos(a)], -1), .0085, 7); Q.tube([(0, y0, cz + .118), (0, y0 + .03, cz + .135), (0, y0 + .055, cz + .128), (0, y0 + .062, cz + .145)], [.008, .013, .010, .004], 8)
    # front ends on the breast
    ch = B.part(v, 'chest', 'neck', 'spine'); 
    for s in (-1, 1):
        m = np.linspace(0, 1, 30); x0 = s * (.098 - .012 * m); yy = o([0, y0 - .24, 0])[1] - m * (.20 + .06 * queen); sh = []
        for x, y in zip(x0, yy): near = ch[(np.abs(ch[:, 1] - y) < .02) & (np.abs(ch[:, 0] - x) < .03)]; sh.append(near[:, 2].max() if len(near) else .1)
        zz = gaussian_filter1d(np.array(sh), 2.5, mode='nearest') + .016; j = np.linspace(-1, 1, 9); g = np.stack([np.stack([x + .034 * (1 - .15 * k) * j, np.full(9, y), z_ + .010 * (1 - j ** 2) + (.0024 * np.sign(np.sin(y * 420)) if not queen else .003 * np.sin(j * 14))], -1) for x, y, z_, k in zip(x0, yy, zz, m)]); vv, f = grid(g); row = np.repeat(np.arange(29), 8); t_ = np.sin(yy[row] * 420) > 0 if not queen else np.ones(len(row), bool); f = f[:, ::-1] if s else f; bag.add('gold', vv, f[t_]); (~t_).any() and bag.add('blue', vv, f[~t_])
    # collar: rows of beads
    nk = B.P['neck'] + A(0, .018, 0); sk = B.part(v, 'chest', 'neck', 'armL', 'armR', 'spine'); T = cKDTree(sk); al = np.linspace(0, 2 * PI, 61)
    for k, r in enumerate(np.linspace(.085, .165, 6)): q = nk + np.stack([r * 1.12 * np.sin(al), -.10 * ((r - .08) / .08) * (np.cos(al) * .6 + .6) - .012 * np.abs(np.sin(al)), .02 + r * .95 * np.cos(al)], -1); d, i = T.query(q); q = sk[i] + unit(q - nk) * .006; q = gaussian_filter1d(q, 1.2, axis=0, mode='wrap'); K = kit.Pile(); K.tube(q, .0092, 6); bag.pile('blue' if k % 2 else 'gold', K)
    for s in 'LR':
        for bone, tip, t in (('arm', 'fore', .52), ('fore', 'hand', .82)):
            a, b = B.P[bone + s], B.P[tip + s]; d = unit(b - a); c = a + (b - a) * t; near = B.part(v, bone + s); rel = near - c; m = np.abs(rel @ d) < .02; r = np.linalg.norm(rel[m] - np.outer(rel[m] @ d, d), axis=1).max() + .004; Rr = rotation(A(0, 1, 0), d); K = kit.Pile(); K.lathe([(r, -.028), (r + .007, -.026), (r + .007, -.016), (r + .003, -.012), (r + .003, .012), (r + .007, .016), (r + .007, .026), (r, .028)], n=24, cap=False); Q.moved(K, c, Rr)
    bag.pile('gold', Q); return o, eye, top, y0, cz
STAND = dict(thighL=((.05, -1, .30), 0), shinL=((.02, -1., .02), 0), thighR=((-.05, -1, -.06), 0), shinR=((-.02, -1, -.16), 0), footL=rx(0), footR=rx(0))
def king():
    import kit; B = Man('pharaoh', dict(l=FIST, r=FIST)); bag = Bag(); how = dict(STAND, chest=rx(-3), size=dict(head=1.12, handL=1.08, handR=1.08), wide=dict(arm=1.14, fore=1.1, shin=1.12)); how = B.reach(how, 'L', (.30, -.04, .10), (1, 0, -.5), (.05, .25, 1)); how = B.reach(how, 'R', (-.30, .18, .34), (-1, -.2, -.5), (.10, 1, .12)); v = B.pose(how); low = v[np.unique(B.q2)][:, 1].min(); bag.add('skin', *fewer(v, B.q2, 20000)); o, eye, top, y0, cz = regal(B, v, bag, False)
    legs = B.part(v, 'hips', 'spine', 'thighL', 'thighR', 'shinL', 'shinR'); n = 192; ys = np.linspace(.20, -.24, 26); phi, R, C = wrap(legs, ys, n, .012, .022, 2.); t = np.linspace(0, 1, 26)[:, None]; R = R * (1 + .07 * t) + .0055 * np.cos(phi * 48) * np.clip(t * 5, 0, 1); bag.add('cloth', *grid(rings(phi, R, C, ys[:, None] + 0 * R + .05 * t * np.cos(phi) ** 1 * -1 * .3), True)); Q = kit.Pile(); k = np.r_[0:n:4, 0]; bl = rings(phi, R, C, ys)
    for j, r in ((1, .016), (3, .016)): Q.tube(bl[j][k] * [1.015, 1, 1.02], r, 8)
    w = bl[:, 0]; ap = np.stack([np.stack([C[i, 0] + np.linspace(-1, 1, 9) * (.035 + .06 * i / 25), np.full(9, ys[i] - .01), np.full(9, w[i, 2] + .014 + .03 * i / 25) - .012 * np.linspace(-1, 1, 9) ** 2], -1) for i in range(1, 26)]); vv, f = grid(ap); row = np.repeat(np.arange(24), 8) % 4 < 2; bag.add('gold', vv, f[row][:, ::1]); bag.add('blue', vv, f[~row])
    # the double crown, false beard, sceptre
    W, Rd = kit.Pile(), kit.Pile(); c = A(0, y0, cz); pr = [(.086, .0), (.093, .05), (.090, .10), (.074, .16), (.052, .22), (.034, .265), (.030, .285), (.040, .305), (.038, .325), (.018, .345)]; W.lathe(pr, c + A(0, .03, -.012), 32); Rd.lathe([(.100, .015), (.104, .05), (.110, .10), (.113, .12), (.105, .125), (.098, .10)], c + A(0, 0, -.004), 36, cap=False); Rd.tube([c + A(0, .10, -.100), c + A(0, .20, -.112), c + A(0, .33, -.128)], [.040, .034, .022], 8, flat=.35, side=(0, 0, 1)); a = np.linspace(0, 9, 40); rr = .052 * np.exp(-.16 * a); Rd.tube(np.concatenate([[c + A(0, .10, .02)], c + np.stack([0 * a, .25 + rr * np.cos(a), .125 - rr * np.sin(a) * -1], -1)]), .0065, 6)
    for p, k_ in ((W, 'white'), (Rd, 'gold')): p.v = [o(x) for x in p.v]; bag.pile(k_, p)
    b = kit.Pile(); b.tube([(0, eye[1] - .125, eye[2] + .012), (0, eye[1] - .165, eye[2] + .018), (0, eye[1] - .215, eye[2] + .032)], [.017, .019, .024], 10); b.v = [o(x) for x in b.v]; bag.pile('gold', b); c, d, _ = B.handle('R'); d = unit(d); Q.tube([c - d * .62, c + d * .60], .012, 8); e = c + d * .60; a = np.linspace(-.6, 3.6, 14); Q.tube(np.stack([0 * a + e[0], e[1] + .045 * np.sin(a) + .02, e[2] + .05 - .05 * np.cos(a)], -1), .013, 7)
    c, d, _ = B.handle('L'); Q.tube([c - unit(d) * .07, c + unit(d) * .07], .016, 10); bag.pile('gold', Q); bag.done('king', low, 1.72, skin=13000, gold=8500, blue=4500)
def queen():
    import kit; B = Man('', dict(l=FIST, r=FIST), True); bag = Bag(); how = dict(STAND, thighL=((.03, -1, .20), 0), chest=rx(-2), size=dict(head=1.12, handL=1.08, handR=1.08), wide=dict(arm=1.10, fore=1.10)); L = .86
    how = B.reach(how, 'R', (-.245, -.06, .09), (-1, 0, -.5), (-.05, .25, 1)); how = B.reach(how, 'L', (.24, .20, .33), (1, -.2, -.5), (-.10, 1, .12)); v = B.pose(how); low = v[np.unique(B.q2)][:, 1].min(); bag.add('skin', *fewer(v, B.q2, 18000)); o, eye, top, y0, cz = regal(B, v, bag, True)
    # a long close gown up over the breast, pleated, with a knotted shawl
    body = B.part(v, 'hips', 'spine', 'chest', 'thighL', 'thighR', 'shinL', 'shinR'); tp = B.P['armL'][1] - .075; lo = low + .085; n = 168; ys = np.linspace(tp, lo, 60); core = body[np.abs(body[:, 0]) < .21]; phi, R, C = wrap(core, ys, n, .009, .018, 1.4); t = np.linspace(0, 1, 60)[:, None]; fl = np.clip((t - .5) / .5, 0, 1) ** 2; R = R * (1 + .16 * fl) + .0042 * np.cos(phi * 42) * (.4 + .6 * t) + .012 * fl * np.cos(phi * 21); g = rings(phi, R, C, ys); bag.add('cloth', *grid(g, True)); Q, K = kit.Pile(), kit.Pile(); k = np.r_[0:n:4, 0]
    for j, r in ((1, .012), (58, .013), (55, .009)): Q.tube(g[j][k] * [1.01, 1, 1.01], r, 7)
    j = int(np.argmin(np.abs(ys - (B.P['chest'][1] + .03)))); kn = A(0, ys[j], g[j][0][2] + .02); 
    for s in (-1, 1): K.tube([kn, kn + A(s * .05, .05, .005), kn + A(s * .085, .0, -.005), kn + A(s * .04, -.02, .004)], .018, 8, flat=.6); m = np.linspace(0, 1, 16); sh = B.P['arm' + ('L' if s > 0 else 'R')] + A(-s * .075, .070, .05); q = kn[None] * (1 - m)[:, None] + sh[None] * m[:, None]; q[:, 2] += .05 * np.sin(PI * m); [K.tube(q + [s * d_, 0, 0], .016, 7) for d_ in (-.015, .015)]
    for d_ in (-.022, 0, .022): m = np.linspace(0, 1, 30); yy = kn[1] - m * .55; zz = np.array([g[int(np.argmin(np.abs(ys - y)))][0][2] for y in yy]) + .018; K.tube(np.stack([kn[0] + d_ * (1 + m), yy, zz], -1), .0165, 7)
    K.ball(kn + A(0, 0, .008), (.03, .034, .024), 12); bag.pile('gold', K)
    # crown of Isis: horns round the sun, two plumes; lotus staff and ankh
    c = A(0, top + .005, cz - .004); D = kit.Pile(); D.lathe([(.062, 0), (.066, .02), (.058, .045), (.064, .05)], c, 24); sun = c + A(0, .17, 0)
    a = np.linspace(0, 2 * PI, 40, endpoint=False); disc = kit.Pile(); disc.ball(sun, (.085, .085, .022), 24); 
    for s in (-1, 1): q = np.array([(s * .02, .05, .0), (s * .09, .085, 0), (s * .125, .17, 0), (s * .105, .26, 0), (s * .085, .31, 0)]) + c; from scipy.interpolate import CubicSpline; m = np.linspace(0, 4, 20); D.tube(CubicSpline(np.arange(5), q)(m), np.interp(m, [0, 2, 4], [.020, .017, .004]), 9)
    for s in (-1, 1): m = np.linspace(0, 1, 14); D.tube(c + np.stack([s * (.032 + .004 * m), .05 + .40 * m, -.03 - .03 * m ** 2], -1), .036 * np.sin(PI * (m * .80 + .16)) ** .5, 9, flat=.3, side=(0, 0, 1))
    for p, k_ in ((D, 'gold'), (disc, 'red')): p.v = [o(x) for x in p.v]; bag.pile(k_, p)
    c, d, _ = B.handle('L'); d = unit(d); Q.tube([c - d * .62, c + d * .56], .011, 8); e = c + d * .56; [Q.tube([e, e + d * .05 + A(.022 * np.sin(a), 0, .022 * np.cos(a)), e + d * .13 + A(.05 * np.sin(a), 0, .05 * np.cos(a))], [.012, .020, .003], 6) for a in np.linspace(0, 2 * PI, 7)[:-1]]
    c, d, _ = B.handle('R'); d = A(0, 1, 0); m = np.linspace(0, 2 * PI, 20); Q.tube(c + np.stack([0 * m, .0 + .05 * np.cos(m), .032 * np.sin(m)], -1), .010, 7); Q.tube([c + [0, -.04, 0], c + [0, -.21, 0]], .012, 7); Q.tube([c + [0, -.075, -.065], c + [0, -.075, .065]], .012, 7); bag.pile('gold', Q); bag.done('queen', low, 1.60, skin=9000, gold=11000, cloth=11000)
def load(name): d = np.load(f'out/alexandria-{name}.npz'); return {k[:-2]: (d[k], d[k[:-2] + ':f']) for k in d.files if k.endswith(':v')}
if __name__ == '__main__':
    if sys.argv[1:2] == ['see']:
        from kit import *; start(); light('gold'); M = dict(skin=stuff('granite', (.50, .26, .19), .35), cloth=MARBLE(), gold=GOLD(), blue=LAPIS(), white=MARBLE(), red=CRIMSON(), hair=GOLD(), trident=GOLD(), fins=BRONZE())
        for i, n in enumerate(sys.argv[2].split(',')):
            for k, (v, f) in load(n).items(): o = mesh(n, v, f, GOLD() if n == 'poseidon' else BRONZE() if n == 'triton' else M[k], angle=60); place(o, ((i - (len(sys.argv[2].split(',')) - 1) / 2) * 1.0, 0, 0), float(sys.argv[3]))
        camera((0, .9, 6.5), (0, .68, 0), 18); picture('out/alexandria-fig.png', 560, 560, 12); sys.exit()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for n in sys.argv[1:] or ('poseidon', 'triton', 'king', 'queen'): globals()[n]()
