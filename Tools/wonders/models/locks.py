"""Hair, beard, moustache and brows as sculpted locks: bundles that run from their root along the combed way, fall, and never sink into head, neck or shoulders."""
import os, numpy as np, human, pose; from human import unit
from scipy.spatial import cKDTree
A = lambda *v: np.array(v, float)
def lock(P, r, side, n=int(os.environ.get('SIDES', 40)), flat=.55, ridges=4, twist=0., seed=0., tip=.12):
    """One bundle along the points P; r = half width per point. Its surface is furrowed lengthwise like combed strands."""
    m = len(P); t = unit(np.gradient(P, axis=0)); a = np.linspace(0, 2 * np.pi, n, endpoint=False); V = []; u = side
    for i in range(m):
        u = u - t[i] * (u @ t[i]); u = u / max(np.linalg.norm(u), 1e-9); w = np.cross(t[i], u); b = a + twist * i / m; q = (a * (ridges + 2) + seed + .9 * np.sin(i * .30 + seed)) / (2 * np.pi) % 1; big = 1 + .10 * np.sin(3 * a + seed * 1.7 + .05 * i); k = big * (.80 + .27 * np.sin(np.pi * q) ** .55)
        V.append(P[i] + r[i] * k[:, None] * (np.cos(b)[:, None] * w + flat * np.sin(b)[:, None] * u))
    F = np.array([[j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i] for j in range(m - 1) for i in range(n)]); return np.concatenate(V), F
class Head:
    def __init__(o, b, v2, more=None):
        """b: the posed Body, v2: its finished skin, more: other surfaces hair lies on (v, n)."""
        o.G, o.P, o.z, o.J = b.G['head'], b.P['head'], b.big.get('head', 1.), b.J['head']; L = o.into(v2); n = human.vnormals(v2, b.q2) @ o.G
        o.v, o.n = L, n; used = np.unique(b.q2); w = (b.S2 @ b.W0[:, human.BONES.index('head')]); pts, nn = L[used], n[used]
        if more: pts = np.r_[pts, o.into(more[0])]; nn = np.r_[nn, more[1] @ o.G]
        o.solid = pts, nn, cKDTree(pts); o.skin = used[w[used] > .6]; B = human.base(); o.eye = {s: b.v0[B.joint[f'{s}-eye']].mean(0) for s in 'lr'}; o.b = b
        hv = b.v0; o.mouth = hv[B.joint['mouth']].mean(0) if 'mouth' in B.joint else None
    def into(o, v): return (v - o.P) @ o.G / o.z + o.J
    def out(o, v): return (v - o.J) * o.z @ o.G.T + o.P
    def keep(o, p, off):
        """Pushed out until it lies `off` above whatever is under it."""
        pts, n, t = o.solid; d, i = t.query(p); s = ((p - pts[i]) * n[i]).sum(-1); near = d < .05; k = np.where(near, np.clip(off - s, 0, .03), 0); return p + n[i] * k[..., None]
    def grow(o, roots, dirs, length, off, comb, fall, wave, steps=22, rng=None, hold=.5):
        """All locks at once. comb(p) -> direction; fall: 0..1, how soon they follow their weight; off: how high above the skin; wave: (size, waves)."""
        p = roots.copy(); d = unit(dirs); S = [p.copy()]; h = length / steps
        for k in range(steps):
            t = k / steps; g = A(0, -1, 0) + 0 * p; c = comb(p); f = np.clip(t * 1.6 * fall, 0, 1)[:, None] if np.ndim(fall) else np.clip(t * 1.6 * fall, 0, 1); d = unit(hold * d + (1 - hold) * unit(c * (1 - f) + g * f)); p = p + d * h[:, None]; q = o.keep(p, off * np.clip((k + 1) / 4, .3, 1)); d = unit(d + (q - p) / h[:, None] * .6); p = q; S.append(p.copy())
        S = np.stack(S, 1); T = unit(np.gradient(S, axis=1)); i = o.solid[2].query(S)[1]; N = o.solid[1][i]; W = np.cross(T, N); ph = (rng.random(len(S)) * 6.28 if wave[1] < 1.5 and steps < 30 else 1.1 * rng.random(len(S)) + roots @ A(38., 30., 34.)); u = np.linspace(0, 1, steps + 1)[None]; a = wave[0] * np.clip(u * 2, 0, 1) * (1 + .6 * u)
        S = S + W * (a * np.sin(ph[:, None] + u * 6.28 * wave[1]))[..., None] + N * (a * .55 * np.cos(ph[:, None] + u * 6.28 * wave[1]))[..., None]; return S, N[:, 0]
def curled(S, N, at, turns, rng, size=1., out=.0):
    """The last part of every lock winds up into a snail that faces outwards, as on the Zeus of Otricoli. at: where it begins (0..1)."""
    m = S.shape[1]; k0 = int(at * (m - 1)); S = S.copy(); T = unit(S[:, k0] - S[:, k0 - 2]); W = unit(np.cross(T, N)) * np.where(rng.random(len(S)) < .5, -1, 1)[:, None]; ds = np.linalg.norm(np.diff(S, axis=1), axis=2).mean(1) * size; p = S[:, k0].copy(); tu = turns * rng.uniform(.75, 1.25, len(S))
    for i in range(k0 + 1, m): x = (i - k0) / (m - 1 - k0); a = 2 * np.pi * tu * x ** 1.35; p = p + (ds * (1.15 - .55 * x))[:, None] * (np.cos(a)[:, None] * T + np.sin(a)[:, None] * W) + N * (out * ds)[:, None]; S[:, i] = p
    return S
def build(H, seed=4):
    rng = np.random.default_rng(seed); ey = (H.eye['l'] + H.eye['r']) / 2; v, n = H.v[H.skin], H.n[H.skin]; x, y, z = v[:, 0], v[:, 1] - ey[1], v[:, 2] - ey[2]; top = y.max(); ax = np.abs(x); parts = {}
    print('eyes', ey.round(3), 'top', round(top, 3), 'front', round(z.max(), 3), 'back', round(z.min(), 3), 'wide', round(ax.max(), 3), 'low', round(y.min(), 3))
    def pick(mask, k, apart):
        i = np.nonzero(mask)[0]; rng.shuffle(i); out = []; 
        for j in i:
            if len(out) >= k: break
            if not out or (np.linalg.norm(v[out] - v[j], axis=1) > apart).all(): out.append(j)
        return np.array(out)
    def made(S, N, r, name, prof, flat=.50, ridges=3, tw=.5):
        V, F, C, k = [], [], [], 0
        for i in range(len(S)): a, f = lock(S[i], r[i] * prof, N[i], flat=flat, ridges=ridges, twist=rng.normal(0, tw), seed=rng.random() * 6); V.append(a); F.append(f + k); k += len(a); C.append(np.full(len(a), rng.random()))
        q = (np.concatenate(V), np.concatenate(F), np.concatenate(C)); parts.setdefault(name, []).append(q)
    K = int(os.environ.get('STEPS', 34)); u = np.linspace(0, 1, K + 1); body = np.clip(u / .10, .3, 1) ** .6 * np.clip((1 - u) / .45, 0, 1) ** .55 * (1 - .15 * u) + .04; snail = np.clip(u / .10, .3, 1) ** .6 * (1 - .50 * u) * np.clip((1.03 - u) / .10, 0, 1) ** .5
    # the scalp: thick waving locks, parted over the forehead, that rise a little and fall to the shoulders
    line = .066 - .9 * np.clip(ax - .045, 0, 1); scalp = (y > line) & (z < .075) | (z < -.062) & (y > -.065) | (y > .0) & (z < -.045)
    comb = lambda p: unit(np.stack([p[:, 0] * 14. + np.sign(p[:, 0]) * .10, .30 - 9 * np.clip(-(p[:, 2] - ey[2]) - .04, 0, .2), np.full(len(p), -1.)], 1))
    for k, apart, off, ln, rad, fall, wv in ((230, .0085, .003, (.18, .24), .0125, .9, .0060), (150, .0120, .010, (.18, .25), .0140, .8, .0075), (80, .0165, .017, (.16, .24), .0135, .75, .0085)):
        i = pick(scalp if off < .02 else scalp & (y > .01), k, apart); L = rng.uniform(*ln, len(i)) * (1 - .10 * (y[i] < 0)); S, N = H.grow(v[i], n[i] * .7 + comb(v[i]), L, off, comb, fall, (wv, 2.3), K, rng=rng); S = curled(S, N, .76, .62, rng, 1.0, .12); made(S, N, rad * rng.uniform(.8, 1.15, len(i)), 'hair', body, .46, 6, .30)
    # the beard: cheeks, jaw, chin: short locks that end in snails
    m = -.070
    cheek = (y < -.034 - .75 * np.clip(.060 - ax, 0, 1)) & (y > m - .075) & (z > -.062) & ~((ax < .030) & (y > m - .010)); cheek &= (n[:, 2] > -.5) 
    cb = lambda p: unit(np.stack([p[:, 0] * 5.5, np.full(len(p), -1.), .55 * np.ones(len(p))], 1))
    chin = lambda i: np.clip(1 - ax[i] / .065, 0, 1)
    for k, apart, off, ln, rad, at in ((230, .0066, .003, .050, .0074, .64), (120, .0100, .009, .066, .0088, .62), (60, .0140, .015, .076, .0094, .62)):
        i = pick(cheek if off < .019 else cheek & (y < m + .016), k, apart); L = ln * (.66 + .75 * chin(i)) * rng.uniform(.85, 1.15, len(i)); S, N = H.grow(v[i], n[i] * .8 + cb(v[i]), L, off, cb, .7, (.0055, 1.5), K, rng=rng); S = curled(S, N, at, .95, rng, .90, .16); made(S, N, rad * rng.uniform(.8, 1.15, len(i)), 'beard', .5 * snail + .5 * body, .62, 5, .25)
    lip = (y > m + .005) & (y < m + .0155) & (ax < .034) & (z > .0)  # a strip on the upper lip only, clear of the nose
    mb = lambda p: unit(np.stack([np.sign(p[:, 0]) * 1., -.50 - 22 * np.clip(np.abs(p[:, 0]) - .014, 0, .05), -.05 + 0 * p[:, 0]], 1))
    for k, apart, off in ((70, .0026, .0008), (26, .0050, .0032)): i = pick(lip, k, apart); L = rng.uniform(.034, .046, len(i)); S, N = H.grow(v[i], n[i] * .15 + mb(v[i]), L, off, mb, .30, (.0012, 1.2), K, rng=rng); made(S, N, .0040 * rng.uniform(.85, 1.15, len(i)), 'beard', body, .5, 5, .2)
    # heavy brows
    br = (y > .012) & (y < .027) & (ax > .012) & (ax < .056) & (z > -.01); bb = lambda p: unit(np.stack([np.sign(p[:, 0]), .35 - 12 * np.clip(np.abs(p[:, 0]) - .03, 0, .05), .15 + 0 * p[:, 0]], 1))
    i = pick(br, 46, .0036); S, N = H.grow(v[i], n[i] * .25 + bb(v[i]), rng.uniform(.017, .024, len(i)), .0012, bb, .1, (.0006, 1.), K, rng=rng); made(S, N, .0036 * rng.uniform(.85, 1.15, len(i)), 'brow', body, .55, 2, .1)
    out = {}
    for k, L in parts.items():
        o, V, F, C = 0, [], [], []
        for a, f, c in L: V.append(a); F.append(f + o); C.append(c); o += len(a)
        out[k] = (H.out(np.concatenate(V)), np.concatenate(F), np.concatenate(C))
    return out
def wreath(H, rng=np.random.default_rng(8)):
    """Laurel: two branches from behind that meet over the forehead, clear of the curls, leaves in pairs."""
    ey = (H.eye['l'] + H.eye['r']) / 2; V, F, k = [], [], 0; stem = []
    for s in (-1, 1):
        a = np.linspace(2.9, .17, 52); rx, rz = .112, .139; c = A(0, ey[1] + .060, ey[2] - .078); p = np.stack([s * rx * np.sin(a), .012 * np.sin(a * 1.1) + .016 * np.cos(a), rz * np.cos(a)], 1) + c; p = H.keep(p, .034); p = H.keep(p, .034); stem.append(H.out(p))
        t = unit(np.gradient(p, axis=0)); n = unit((p - c) * A(1, .0, 1))
        for i in range(3, 51, 2):
            for side in (-1, 1, 0):
                up_ = np.cross(t[i], n[i]); d = unit(t[i] * .9 + up_ * side * .62 + n[i] * (.22 + .25 * rng.random() + .25 * (side == 0)) + rng.normal(0, .05, 3)); ln = rng.uniform(.040, .050) * (1 if 4 < i < 45 else .75); w = ln * .25; u = unit(np.cross(d, n[i])); m = np.cross(u, d); m = m if m @ n[i] > 0 else -m; q = np.linspace(0, 1, 12); wd = w * np.sin(np.pi * q ** .75) ** .85; bend = -.22 * ln * q ** 2; r5 = np.linspace(-1, 1, 7)
                P = np.concatenate([p[i] + np.outer(q * ln, d) + np.outer(bend, m) + np.outer(wd * e, u) + np.outer(wd * (.30 * abs(e) - .16 * (e == 0)) + .0009, m) for e in r5]); V.append(P); F += [[k + a_ * 12 + j, k + a_ * 12 + j + 1, k + a_ * 12 + j + 13, k + a_ * 12 + j + 12] for a_ in range(6) for j in range(11)]; k += 84
    return H.out(np.concatenate(V)), np.array(F), stem
