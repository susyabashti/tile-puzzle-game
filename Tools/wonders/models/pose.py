"""Puts a body into a pose: smooth skinning on the model's own rest pose, evened out, and only then the muscles on top, so that they stay crisp.
coordinates: x = the figure's left, y up, z front, metres."""
import numpy as np, human, hair, muscle, zeus
from human import unit, about
B = human.BONES; A = lambda *v: np.array(v, float)
PARENT = dict(hips=None, spine='hips', chest='spine', neck='chest', head='neck')
for s in 'LR': PARENT |= {'arm' + s: 'chest', 'fore' + s: 'arm' + s, 'hand' + s: 'fore' + s, 'thigh' + s: 'hips', 'shin' + s: 'thigh' + s, 'foot' + s: 'shin' + s}
def rx(d): return about(A(1, 0, 0), d)
def ry(d): return about(A(0, 1, 0), d)
def rz(d): return about(A(0, 0, 1), d)
def joints(v):
    b = human.base(); J = lambda k: v[b.joint[k]].mean(0); mid = lambda a: (J('l-' + a) + J('r-' + a)) / 2
    o = dict(hips=mid('upper-leg') * A(0, 1, 1), neck=J('neck') * A(0, 1, 1), head=J('head') * A(0, 1, 1)); sh = mid('shoulder') * A(0, 1, 1)
    o['spine'] = o['hips'] + (sh - o['hips']) * .22; o['chest'] = o['hips'] + (sh - o['hips']) * .50
    for s, S in (('l', 'L'), ('r', 'R')): o |= {'arm' + S: J(s + '-shoulder'), 'fore' + S: J(s + '-elbow'), 'hand' + S: J(s + '-hand'), 'thigh' + S: J(s + '-upper-leg'), 'shin' + S: J(s + '-knee'), 'foot' + S: J(s + '-ankle')}
    return o
def frames(J, how, k=1.):
    """World turn of every bone. how: trunk bones get turns relative to their parent; limbs a direction in the world, or (direction, roll in degrees)."""
    G, P = {}, {}
    tip = {'arm': 'fore', 'fore': 'hand', 'thigh': 'shin', 'shin': 'foot'}
    for n in ['hips', 'spine', 'chest', 'neck', 'head'] + [x + s for s in 'LR' for x in ('arm', 'fore', 'hand', 'thigh', 'shin', 'foot')]:
        p = PARENT[n]; Gp = G[p] if p else np.eye(3); h = how.get(n)
        P[n] = P[p] + Gp @ (J[n] - J[p]) if p else J[n] + np.array(how.get('lift', (0, 0, 0))) * k
        if n[:3] == 'arm' and 'drop' in how: P[n] = P[n] + np.array([(-1 if n[-1] == 'L' else 1) * how['drop'][0], -how['drop'][1], how['drop'][2]]) * k  # relaxed shoulders hang lower than in the stance with spread arms
        if n[:4] == 'hand' and 'grip' + n[-1] in how:  # closed round something that points that way: the forearm turns as far as it must
            s = n[-1]; h0, k0 = how['_hand' + s]; H = unit(np.array(how['grip' + s], float)); f = unit(Gp @ (J[n] - J[p])); K = unit(f - H * (f @ H)); R = np.stack([H, K, np.cross(H, K)], 1) @ np.stack([h0, k0, np.cross(h0, k0)], 1).T
            e = unit(J[n] - J[p]); L = Gp.T @ R; q = A(L[2, 1] - L[1, 2], L[0, 2] - L[2, 0], L[1, 0] - L[0, 1]); how['turn' + s] = np.degrees(2 * np.arctan2(q @ e / 2, 1 + np.trace(L))) ; G[n] = R; continue
        if n[:4] == 'hand' and 'turn' + n[-1] in how: s = n[-1]; e = J[n] - J[p]; Gp = Gp @ about(e, how['turn' + s] * k)
        if h is None: G[n] = Gp; continue
        if isinstance(h, np.ndarray) and h.shape == (3, 3):  # a turn relative to the parent
            w = h; c = np.clip((np.trace(w) - 1) / 2, -1, 1); a = np.arccos(c); ax = A(w[2, 1] - w[1, 2], w[0, 2] - w[2, 0], w[1, 0] - w[0, 1]); G[n] = Gp @ (about(ax, np.degrees(a) * k) if np.linalg.norm(ax) > 1e-9 else np.eye(3)); continue
        d, roll = (h if isinstance(h, tuple) else (h, 0)); u = unit(J[tip[n[:-1]] + n[-1]] - J[n]); now = Gp @ u; R = human.rotation(now, unit(np.array(d, float)), k); G[n] = about(R @ now, roll * k) @ R @ Gp
    return G, P
def skinned(v0, J, how, W, k=1.):
    G, P = frames(J, how, k); o = np.zeros_like(v0)
    import scipy.sparse
    # the forearm turns with the hand little by little
    big, wide = how.get('size', {}), how.get('wide', {})
    for j, n in enumerate(B):
        w = W[:, j]; i = np.nonzero(w > 1e-5)[0]; x = (v0[i] - J[n]) * big.get(n, 1.)
        if n[:-1] in wide:
            e = unit(J[dict(arm='fore', fore='hand', thigh='shin', shin='foot')[n[:-1]] + n[-1]] - J[n]); l = (x @ e)[:, None] * e; x = l + (x - l) * wide[n[:-1]]
        if n[:4] == 'fore' and 'turn' + n[-1] in how:  # the forearm turns with the hand, little by little
            e = J['hand' + n[-1]] - J[n]; l = np.linalg.norm(e); e = e / l; t = np.clip(x @ e / l, 0, 1) * np.radians(how['turn' + n[-1]] * k); c, s = np.cos(t)[:, None], np.sin(t)[:, None]
            x = x * c + np.cross(e, x) * s + e * (x @ e)[:, None] * (1 - c)
        o[i] += w[i, None] * (x @ G[n].T + P[n])
    return o, G, P
def mush(rest, posed, q, W, steps=14):
    """Evens out the folds that skinning leaves, keeping the detail of the rest form (delta mush)."""
    from scipy.sparse import csr_matrix, diags
    m = len(rest); e = np.r_[q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 3]], q[:, [3, 0]]]; M = csr_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (m, m)); M.data[:] = 1; M = diags(1 / np.maximum(np.asarray(M.sum(1)).ravel(), 1)) @ M
    def sm(x):
        for _ in range(steps): x = .5 * x + .5 * (M @ x)
        return x
    def frame(p):
        n = human.vnormals(p, q); t = np.zeros((m, 3)); np.add.at(t, q[:, 0], p[q[:, 1]] - p[q[:, 0]]); t = unit(t - n * (t * n).sum(1, keepdims=True)); return np.stack([t, np.cross(n, t), n], 2)
    a, b = sm(rest), sm(posed); d = np.einsum('nji,nj->ni', frame(a), rest - a); out = b + np.einsum('nij,nj->ni', frame(b), d)
    return out
class Body:
    def __init__(o, name, hands=None):
        o.p = human.person(name); b = human.base(); v = o.p.flat
        for s, how in (hands or {}).items(): v = human.curl(v, how, s)
        o.J = joints(v); o.v0 = v; W = human.gameweights(); o.W0 = W; S2, o.q2 = human._whole(2); o.S2 = S2; S1, o.q1 = human._whole(1); o.S1 = S1; h = muscle.height(name); o.h = h + .8 * (h - muscle.soften(h, 24.))  # drawn clearer than life, as sculptors do
        o.full, o.qfull = b.q[np.isin(b.g, ['body'])], None
    def hold(o, s):
        b = human.base(); J = lambda k: o.v0[b.joint[f'{s.lower()}-finger-{k}']].mean(0); ring = [np.mean([J(f'{f}-{i}') for i in (1, 2, 3, 4)], 0) for f in (2, 3, 4, 5)]; c = np.mean(ring, 0); h = unit(ring[0] - ring[3]); k = np.mean([J(f'{f}-1') for f in (2, 3, 4, 5)], 0) - c; return c, h, unit(k - h * (k @ h))
    def pose(o, how, k=1., flex=None, fine=True):
        how = dict(how, **{'_hand' + s: o.hold(s)[1:] for s in 'LR'})
        v, G, P = skinned(o.v0, o.J, how, o.W0, k); q = o.q0 = human.base().q[human.base().part('body')]
        v = mush(o.v0, v, q, o.W0, 6) * 1.; o.G, o.P, o.big = G, P, how.get('size', {})
        if not fine: return v
        v2 = o.S2 @ v; n = human.vnormals(v2, o.q2); h = o.h * (1 if flex is None else flex(o)); return v2 + n * h[:, None]

    def handle(o, s):
        """Where something round lies in the closed hand, in the pose: its middle, its direction (towards the thumb), and the way out of the palm."""
        c, h, k = o.hold(s); n = 'hand' + s; z = o.big.get(n, 1.)
        return o.G[n] @ (c - o.J[n]) * z + o.P[n], o.G[n] @ h, o.G[n] @ k
