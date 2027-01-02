"""Helios' hair: thick comma-shaped curls as the ancient bronzes wear them, brushed up over the forehead; fine brows. -> out/rhodes-head.npz"""
import numpy as np, human, locks, rhodes_body as RB; from human import unit
A = lambda *v: np.array(v, float)
def build(H, seed=7):
    rng = np.random.default_rng(seed); ey = (H.eye['l'] + H.eye['r']) / 2; v, n = H.v[H.skin], H.n[H.skin]; x, y, z = v[:, 0], v[:, 1] - ey[1], v[:, 2] - ey[2]; ax = np.abs(x); print('top', y.max(), 'front', z.max(), 'back', z.min(), 'wide', ax.max())
    def pick(mask, k, apart):
        i = np.nonzero(mask)[0]; rng.shuffle(i); out = []
        for j in i:
            if len(out) >= k: break
            if not out or (np.linalg.norm(v[out] - v[j], axis=1) > apart).all(): out.append(j)
        return np.array(out)
    line = .062 - 1.1 * np.clip(ax - .040, 0, 1); scalp = ((y > line) & (z < .05)) | ((z < -.085) & (y > -.050)) | ((y > .015) & (z < -.062))
    whorl = A(0, ey[1] + .115, ey[2] - .115)
    def comb(p):  # out from the whorl, up and aside at the forehead
        d = p - whorl; d[:, 1] *= .8; fr = np.clip((p[:, 2] - ey[2] + .045) / .03, 0, 1)[:, None]; up = np.stack([np.sign(p[:, 0] + 1e-4) * .8, .9 + 0 * p[:, 0], .35 + 0 * p[:, 0]], 1); return unit(unit(d) * (1 - fr) + unit(up) * fr)
    V, F, C, k = [], [], [], 0; steps = 15; u = np.linspace(0, 1, steps + 1); prof = np.clip(u / .14, .35, 1) ** .7 * np.clip((1 - u) / .62, 0, 1) ** .75 + .02
    for count, apart, off, ln, rad, turn in ((300, .0108, .004, (.045, .065), .0080, 210), (250, .0120, .011, (.048, .070), .0082, 280), (170, .0135, .018, (.045, .065), .0078, 330)):
        i = pick(scalp if off < .015 else scalp & (y > .02), count, apart); m = len(i); p = H.keep(v[i] + n[i] * .003, off * .5); d = comb(p); hand = np.sign(rng.random(m) - .5); front = (z[i] > -.035); hand = np.where(front, np.sign(x[i] + rng.normal(0, .006, m)), hand); L = rng.uniform(*ln, m); h = L / steps; tr = np.radians(turn * rng.uniform(.75, 1.25, m)); S, Ns = [p.copy()], []
        pts, nn, T = H.solid
        for s in range(steps):
            t = (s + .5) / steps; N_ = unit(nn[T.query(p)[1]] + 0); Ns.append(N_); a = hand * tr * (2.2 * t ** 1.2) / steps; d = unit(d - N_ * (d * N_).sum(1, keepdims=True)); d = d * np.cos(a)[:, None] + np.cross(N_, d) * np.sin(a)[:, None]
            if s < 3: d = unit(d + .45 * N_)
            p = p + d * h[:, None]; p = H.keep(p, off * np.clip(.45 + 1.4 * np.sin(np.pi * min(t * 1.1, 1)), .4, 1.2)); S.append(p.copy())
        S = np.stack(S, 1); N0 = np.stack(Ns + [Ns[-1]], 1)
        for j in range(m): a, f = locks.lock(S[j], rad * rng.uniform(.8, 1.2) * prof, N0[j, 0], n=10, flat=.74, ridges=3, twist=rng.normal(0, .4), seed=rng.random() * 6); V.append(a); F.append(f + k); k += len(a); C.append(np.full(len(a), rng.random()))
    out = dict(hair=(H.out(np.concatenate(V)), np.concatenate(F)))
    br = (y > .012) & (y < .025) & (ax > .012) & (ax < .054) & (z > -.01); bb = lambda p: unit(np.stack([np.sign(p[:, 0]), .30 - 12 * np.clip(np.abs(p[:, 0]) - .032, 0, .05), .15 + 0 * p[:, 0]], 1)); i = pick(br, 110, .0019); S, N = H.grow(v[i], n[i] * .4 + bb(v[i]), rng.uniform(.009, .014, len(i)), .0006, bb, .1, (.0004, 1.), steps=9, rng=rng); V, F, k = [], [], 0; u = np.linspace(0, 1, 10); pr = np.sin(np.pi * np.clip(u * .9 + .08, 0, 1)) ** .7
    for j in range(len(S)): a, f = locks.lock(S[j],   .0013 * pr, N[j], n=6, ridges=2); V.append(a); F.append(f + k); k += len(a)
    out['brow'] = H.out(np.concatenate(V)), np.concatenate(F)
    # the band the rays stand on: a ring round the head just behind the hairline, tilted back
    a = np.linspace(0, 2 * np.pi, 96, endpoint=False); c = A(0, ey[1] + .066, ey[2] - .088); ring = []
    for q in a:
        d = A(np.sin(q), 0, np.cos(q)); o = c + A(0, .018 * np.cos(q), 0); t = np.linspace(0, .16, 200); X = o + t[:, None] * d; pts, nn, T = H.solid; dist, j = T.query(X); s = ((X - pts[j]) * nn[j]).sum(1); ins = np.nonzero(s < 0)[0]; ring.append(t[ins[-1]] if len(ins) else .09)
    from scipy.ndimage import gaussian_filter1d as gf
    r = gf(np.array(ring), 5, mode='wrap') + .021; out['band'] = np.stack([c + A(np.sin(q) * x_, .018 * np.cos(q), np.cos(q) * x_) for q, x_ in zip(a, r)]), np.zeros((1, 4), int); out['centre'] = c[None], np.zeros((1, 4), int); return out
if __name__ == '__main__':
    b = RB.body(); v = b.pose(RB.STANCE); H = locks.Head(b, v); o = build(H); band = H.out(o['band'][0]); ce = H.out(o['centre'][0]); print({k: len(x[1]) for k, x in o.items()})
    np.savez('out/rhodes-head.npz', hair_v=o['hair'][0], hair_f=o['hair'][1], brow_v=o['brow'][0], brow_f=o['brow'][1], band=band, centre=ce, look=b.G['head'], eyes=np.array([H.out(H.eye[s]) for s in 'lr']))
