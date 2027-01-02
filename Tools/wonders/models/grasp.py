"""A hand that takes hold of a round bar as a real one does: the bar lies across the palm, every finger bends joint by joint until it touches, and the thumb comes round from the other side and lies on the fingers.
   hold(v, side, r): v = the whole body at rest, r = the bar's radius there. Gives the new points and the bar: (middle, direction towards the thumb, the way the forearm should point)."""
import numpy as np, human
from human import unit, about
from scipy.spatial import cKDTree
from scipy.optimize import minimize
def parts(s):
    n, w = human.mhweights(); S = s.upper(); return {(f, i): w[:, n.index(f'finger{f}-{i}.{S}')] for f in range(1, 6) for i in (1, 2, 3)}
def skin_normals(v): b = human.base(); q = b.q[b.part('body')]; return human.vnormals(v, q)
def heavier(v, s, finger=1.32, palm=1.16, wrist=1.14):
    """Thicker fingers, palm and wrist, the length unchanged."""
    b = human.base(); J = lambda k: v[b.joint[f'{s}-{k}']].mean(0); W = parts(s); out = v.copy(); n, w = human.mhweights(); S = s.upper()
    for (f, i), x in W.items():
        a, c = J(f'finger-{f}-{i}'), J(f'finger-{f}-{i + 1}'); d = unit(c - a); k = x > 0; p = v[k] - a; r = p - (p @ d)[:, None] * d; g = finger * (1.04 if f == 1 else 1); out[k] += x[k, None] * r * (g - 1)
    x = np.clip(sum(w[:, n.index(f'metacarpal{i}.{S}')] for i in (1, 2, 3, 4)) + w[:, n.index(f'wrist.{S}')], 0, 1); a, c = J('hand'), J('finger-3-1'); d = unit(c - a); k = x > 0; p = v[k] - a; r = p - (p @ d)[:, None] * d; out[k] += x[k, None] * r * (palm - 1)
    a, c = J('elbow'), J('hand'); L = np.linalg.norm(c - a); d = (c - a) / L; p = v - a; t = p @ d / L; r = p - (t * L)[:, None] * d; x = np.clip((t - .62) / .33, 0, 1) * np.clip(1 - (t - 1.0) / .25, 0, 1); x = x * x * (3 - 2 * x) * (np.linalg.norm(r, axis=1) < .07) * np.clip(1 - x * 0, 0, 1); own = np.clip(w[:, n.index(f'lowerarm02.{S}')] + w[:, n.index(f'lowerarm01.{S}')], 0, 1); out += (x * own)[:, None] * r * (wrist - 1); return out
def hold(v, s, r, slant=.13, extend=16., deep=.016, soft=.002, press=.0025, log=False):
    b = human.base(); J = lambda k, u=None: (v if u is None else u)[b.joint[f'{s}-{k}']].mean(0); W = parts(s); own = {k: np.nonzero(x > .55)[0] for k, x in W.items()}; body = np.unique(b.q[b.part('body')]); isb = np.zeros(len(v), bool); isb[body] = True; own = {k: i[isb[i]] for k, i in own.items()}
    across = unit(J('finger-2-1') - J('finger-5-1')); down = unit(J('finger-3-2') - J('hand')); palm = unit(np.cross(across, down) * (-1 if s == 'l' else 1)); down = unit(np.cross(palm, across)) ; down = down * np.sign(down @ (J('finger-3-1') - J('hand')))
    h = unit(across + slant * down); M = np.mean([J(f'finger-{f}-1') for f in (2, 3, 4, 5)], 0) - deep * down; x = v[body] - M; near = (np.abs(x @ down) < .016) & (np.abs(x @ across) < .034) & (np.abs(x @ palm) < .05); top = np.percentile((x @ palm)[near], 97); c = M + palm * (top + r - soft)
    gap = lambda u, i: np.linalg.norm((u[i] - c) - ((u[i] - c) @ h)[:, None] * h, axis=1).min() - r
    b_ = J('finger-3-3') - J('finger-3-1'); straight = np.arctan2(b_ @ across, b_ @ down); v = v.copy(); v0 = v.copy()
    for f, lean in ((2, .02), (4, -.02), (5, -.05)):   # the fingers lie side by side, not spread
        o = J(f'finger-{f}-1', v0); e = J(f'finger-{f}-3', v0) - o; a = np.degrees(np.arctan2(e @ across, e @ down) - straight - lean); M_ = min((about(palm, g) for g in (a, -a)), key=lambda m: abs(np.arctan2(m @ e @ across, m @ e @ down) - straight - lean)); x = np.clip(W[f, 1] + W[f, 2] + W[f, 3], 0, 1)[:, None]; v += x * ((v0 - o) @ M_.T + o - v0)
    out = v.copy(); degs = {}
    Y = unit(down - h * (down @ h)); Z = unit(palm - h * (palm @ h)); like = np.array([62., 78., 42.])
    for f in (2, 3, 4, 5):   # each finger finds the bend at which all three of its parts lie on the bar, a little pressed in, as near as it can to how hands usually bend
        ba = [J(f'finger-{f}-{i}') for i in (1, 2, 3, 4)]; th = [np.percentile(np.linalg.norm((v[own[f, i]] - ba[i - 1]) - ((v[own[f, i]] - ba[i - 1]) @ unit(ba[i] - ba[i - 1]))[:, None] * unit(ba[i] - ba[i - 1]), axis=1), 70) for i in (1, 2, 3)]
        def lie(a):   # the bar's middle has to lie on the inner side of every part of the finger, its radius and half a finger away
            u = human.curl(v, {f: tuple(a)}, s); p = np.array([J(f'finger-{f}-{i}', u) - c for i in (1, 2, 3, 4)]); p = np.stack([p @ Y, p @ Z], 1); e = unit(np.diff(p, axis=0)); sd = e[:, 1] * p[:-1, 0] - e[:, 0] * p[:-1, 1]; g = (sd - (r + np.array(th) - press)) * 100
            return (g * g * [.5, 1., 1.] * np.where(g < 0, 3, 1)).sum() + 2.5e-5 * (((np.array(a) - like) / [1, 1, .8]) ** 2).sum() + 5e-3 * sum(max(0, x - m) ** 2 + max(0, 5 - x) ** 2 for x, m in zip(a, (88, 105, 65)))
        z = min((minimize(lie, x0, method='Nelder-Mead', options=dict(maxiter=200, xatol=.5, fatol=1e-4)) for x0 in (like, like * .5)), key=lambda z: z.fun); degs[f] = tuple(float(x) for x in z.x.round(1)); out = human.curl(out, {f: degs[f]}, s)
    # the thumb: over the first two fingers, without going into them or into the bar
    n = skin_normals(out); F = np.concatenate([own[f, i] for f in (2, 3) for i in (1, 2, 3)]); tree = cKDTree(out[F]); goal = c + Z * (r + .0125) + Y * .006 + h * (((J('finger-2-4', out) + J('finger-3-4', out)) / 2 - c) @ h + .004); T = np.concatenate([own[1, i] for i in (2, 3)])
    from scipy.spatial.transform import Rotation
    o1, o2, o3, o4 = (J(f'finger-1-{i}', out) for i in (1, 2, 3, 4)); nail = unit(palm * .55 - across * .85); sgn = -np.sign(np.cross(Y, Z) @ h); ax = [unit(sgn * h - (sgn * h @ unit(y - x)) * unit(y - x)) for x, y in ((o2, o3), (o3, o4))]; ix = np.nonzero(W[1, 1] + W[1, 2] + W[1, 3] > 0)[0]; ix = np.unique(np.r_[ix, [i for k in (1, 2, 3, 4) for i in np.atleast_1d(b.joint[f'{s}-finger-1-{k}'])]])
    def thumb(p):
        R1 = Rotation.from_rotvec(np.radians(p[:3])).as_matrix(); R2, R3 = about(ax[0], p[3]), about(ax[1], p[4]); x = out[ix]; a = (x - o1) @ R1.T + o1; b2 = ((x - o2) @ R2.T + o2 - o1) @ R1.T + o1; c3 = ((((x - o3) @ R3.T + o3) - o2) @ R2.T + o2 - o1) @ R1.T + o1
        u = out.copy(); w1, w2, w3 = (W[1, i][ix, None] for i in (1, 2, 3)); u[ix] = x + w1 * (a - x) + w2 * (b2 - x) + w3 * (c3 - x); return u
    def cost(p, full=False):
        u = thumb(p); t4, t3, t2 = J('finger-1-4', u), J('finger-1-3', u), J('finger-1-2', u); tip = .6 * t4 + .4 * t3; d, k = tree.query(u[T]); k = F[k]; dep = -((u[T] - out[k]) * n[k]).sum(1); dep = np.where(d < .012, np.clip(dep, 0, None), 0); g = np.clip(-min(gap(u, own[1, 2]), gap(u, own[1, 3])) - press, 0, None)
        e = np.linalg.norm((tip - goal) - .75 * ((tip - goal) @ h) * h) + .8 * abs(gap(u, own[1, 3]) + press) + .4 * abs(gap(u, own[1, 2]) + press) + 2.5 * dep.max() + 2.5 * g + 1.5e-6 * (p[:3] ** 2).sum() + 1e-6 * ((p[3] - 20) ** 2 + (p[4] - 30) ** 2) + 2e-4 * sum(max(0, -5 - x) + max(0, x - m) for x, m in zip(p[3:], (60, 75))) + 2e-4 * max(0, np.linalg.norm(p[:3]) - 60)
        return (e, np.linalg.norm(tip - goal), dep.max(), g) if full else e
    best = min((minimize(cost, np.array(x0, float), method='Nelder-Mead', options=dict(maxiter=500, xatol=.3, fatol=2e-5, initial_simplex=np.array(x0, float) + np.r_[np.zeros((1, 5)), np.eye(5) * 15])) for x0 in [(*(unit(x) * 30), 15, 20) for x in (down, -down, palm, -palm, across, -across)]), key=lambda z: z.fun); p = best.x; out = thumb(p)
    e = np.radians(extend); k0 = down * np.cos(e) + palm * np.sin(e); k0 = unit(k0 - h * (k0 @ h))
    if log: print(s, 'fingers', degs, 'thumb', p.round(), [round(float(x), 4) for x in cost(p, True)])
    return out, (c, h, k0)
