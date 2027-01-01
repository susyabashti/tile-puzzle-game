"""Figures for the temple of Artemis: robed women and men, stags and does, made once and kept in cache/ephesus_figures.npz.
Each figure is {part: (points, faces)} with parts skin, cloth, gold, hair. Metres, x = the figure's left, y up, z front; feet (or the lowest point) at y = 0."""
import os, sys, math, numpy as np, trimesh, human, pose
from human import unit, about
from pose import rx, ry, rz
from scipy.ndimage import gaussian_filter, gaussian_filter1d
HERE = os.path.dirname(os.path.abspath(__file__)); STORE = HERE + '/cache/ephesus_figures.npz'
A = lambda *v: np.array(v, float); PI = math.pi
HOLD = {0: (18, 30, 20), 1: (30, 34, 40), 2: (66, 86, 46), 3: (68, 88, 46), 4: (70, 88, 46), 5: (72, 86, 44)}; SOFT = {1: (8, 10, 12), 2: (10, 18, 12), 3: (16, 24, 14), 4: (20, 28, 16), 5: (24, 30, 18)}
def macro(sex, muscle=.6, weight=.5, age='young'):
    o = human.target(f'macrodetails/caucasian-{sex}-{age}').copy(); M = {'average': 1 - abs(2 * muscle - 1), 'max': max(0, 2 * muscle - 1), 'min': max(0, 1 - 2 * muscle)}; W = {'average': 1 - abs(2 * weight - 1), 'max': max(0, 2 * weight - 1), 'min': max(0, 1 - 2 * weight)}
    for m, a in M.items():
        for w, b in W.items():
            if a * b: o += a * b * (human.target(f'macrodetails/universal-{sex}-{age}-{m}muscle-{w}weight') + .9 * human.target(f'macrodetails/proportions/{sex}-{age}-{m}muscle-{w}weight-idealproportions'))
    return o
LEGS = 1.17
class Who(pose.Body):
    def __init__(o, sex='female', hands=None, **kw):
        b = human.base(); v = b.v + macro(sex, **kw)
        for s in 'lr': v = human.curl(v, (hands or {}).get(s, SOFT), s)
        o.W0 = human.gameweights(); J = pose.joints(v); hy = J['hips'][1]; lg = o.W0[:, [human.BONES.index(x + s) for x in ('thigh', 'shin', 'foot') for s in 'LR']].sum(1)  # longer legs, a longer neck and a small head: how sculptors draw gods
        ya = J['footL'][1]; yl = v[:, 1].copy(); t = np.clip((yl - ya) / (hy - ya), 0, 1); v = v.copy(); v[:, 1] = yl + (LEGS - 1) * (hy - ya) * (t * lg + (1 - lg)); nk = J['neck'][1] + (LEGS - 1) * (hy - ya); v[:, 1] += .022 * np.clip((v[:, 1] - nk) / .07, 0, 1) * (1 - o.W0[:, [human.BONES.index(x + s) for x in ('arm', 'fore', 'hand') for s in 'LR']].sum(1)); tr = 1 - lg
        o.J = pose.joints(v); o.v0 = v; o.S2, o.q2 = human._whole(2); o.sex = sex
    def pose(o, how):
        v = pose.Body.pose(o, how, fine=False); o.v = o.S2 @ v; o.r = o.S2 @ o.v0; o.w = o.S2 @ o.W0; o.n = human.vnormals(o.v, o.q2); return o
    def share(o, *b): return o.w[:, [human.BONES.index(x) for x in b]].sum(1)
def ridge(p, sharp=.75): return np.abs(np.sin(PI * p)) ** sharp
def widths(n, seed, lo=.55): r = np.random.default_rng(seed); w = np.cumsum(lo + (2 - 2 * lo) * r.random(n + 1)); return (w - w[0]) / (w[-1] - w[0]), .45 + .55 * r.random(n + 1)
def sheet(v, NT, NP, wrap=True):
    i = np.arange(NT * NP).reshape(NT, NP); j = np.roll(i, -1, 1) if wrap else i[:, 1:]; i = i if wrap else i[:, :-1]; return np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4)
def garment(tri, C, N, F, NP=180, pleats=26, off=.010, amp=(.004, .024), flare=None, seed=1, swirl=0., loose=1., smooth=(1.5, 2.)):
    """A skirt along the path C (planes N, front F): round the limbs, bridging what lies between, with folds that deepen where it hangs free."""
    NT = len(C); N = unit(N); F = unit(F - N * (F * N).sum(1, keepdims=True)); W = np.cross(N, F); ph = np.linspace(0, 2 * PI, NP, endpoint=False); D = np.cos(ph)[None, :, None] * F[:, None] + np.sin(ph)[None, :, None] * W[:, None]; O = C[:, None] + D * .42
    loc, ri, _ = tri.ray.intersects_location(O.reshape(-1, 3), -D.reshape(-1, 3), multiple_hits=False); r = np.full(NT * NP, 0.); r[ri] = .42 - np.linalg.norm(loc - O.reshape(-1, 3)[ri], axis=1); r = r.reshape(NT, NP); r[r < 0] = 0; full = (r > 0).mean(1); big = np.array([x[x > 0].mean() if (x > 0).any() else 0 for x in r]); ok = [i for i in range(NT) if full[i] > .22 and big[i] > .05]; r = np.stack([r[min(ok, key=lambda j: abs(j - i))] for i in range(NT)])
    h = np.zeros_like(r); cs, sn = np.cos(ph), np.sin(ph)
    for t in range(NT):  # the convex hull in polar form: 1/r is the largest over chords; through the support function
        s = np.array([(r[t] * np.cos(ph - a)).max() for a in ph]); h[t] = np.array([(s / np.maximum(np.cos(ph - a), 1e-3))[np.cos(ph - a) > .05].min() for a in ph])
    h = gaussian_filter(h, smooth, mode=('nearest', 'wrap')); gap = np.clip((h - gaussian_filter(r, (1, 1.5), mode=('nearest', 'wrap'))) / .035, 0, 1); gap = gaussian_filter(gap, (2, 3), mode=('nearest', 'wrap'))
    t = np.linspace(0, 1, NT)[:, None]; w, hg = widths(pleats, seed); u = (ph[None] / (2 * PI) + swirl * t + .006 * np.sin(t * 9 + ph[None] * 3)) % 1; p = np.interp(u, w, np.arange(pleats + 1)); k = hg[np.floor(p).astype(int) % pleats]; f = ridge(p) * k
    a = (amp[0] + (amp[1] - amp[0]) * np.clip(t * 1.5, 0, 1) ** .9) * (.45 + .55 * gap * loose + .0); R = h + off + a * f + (flare(t) if flare else 0); P = C[:, None] + D * R[..., None]; return P.reshape(-1, 3), sheet(P, NT, NP), R
def ring(pts, r, n=7, closed=True):
    p = np.asarray(pts, float); m = len(p); t = np.roll(p, -1, 0) - np.roll(p, 1, 0) if closed else np.gradient(p, axis=0); t = unit(t); u = np.tile(A(0, 1, 0), (m, 1)); u = np.where(np.abs(t[:, 1:2]) > .9, A(1, 0, 0), u); u = unit(u - t * (u * t).sum(1, keepdims=True)); w = np.cross(t, u); a = np.linspace(0, 2 * PI, n, endpoint=False); rr = np.broadcast_to(r, m)[:, None, None]; V = p[:, None] + rr * (np.cos(a)[None, :, None] * u[:, None] + np.sin(a)[None, :, None] * w[:, None]); i = np.arange(m * n).reshape(m, n); j = np.roll(i, -1, 1); i2, j2 = (np.roll(i, -1, 0), np.roll(j, -1, 0)) if closed else (i[1:], j[1:]); e = m if closed else m - 1; return V.reshape(-1, 3), np.stack([i[:e], j[:e], j2[:e], i2[:e]], -1).reshape(-1, 4)
def lathe(prof, c, R=np.eye(3), n=16): a = np.linspace(0, 2 * PI, n, endpoint=False); P = np.concatenate([np.stack([r * np.sin(a), np.full(n, h), r * np.cos(a)], -1) for r, h in prof]); return P @ np.asarray(R).T + np.asarray(c, float), sheet(P, len(prof), n)
def quads(f): f = np.asarray(f); return f if f.shape[1] == 4 else np.c_[f, f[:, 2]]
def pack(parts):
    """[(part, v, f)] -> {part: (v, f)}"""
    o = {}
    for k, v, f in parts: o.setdefault(k, []).append((np.asarray(v, float), quads(f)))
    r = {}
    for k, L in o.items():
        V, F, n = [], [], 0
        for v, f in L: V.append(v); F.append(f + n); n += len(v)
        r[k] = np.concatenate(V), np.concatenate(F)
    return r
def used(v, f): i = np.unique(f); m = np.full(len(v), -1); m[i] = np.arange(len(i)); return v[i], m[f]
def dress(b, legs='long', belt=.10, over=True, seed=1, flow=None, pleats=26, amp=(.004, .024), swirl=0., hem=None, top='chiton', lean=None, seat=None):
    """Clothes, hair and jewels on a posed figure. legs: how far the skirt goes (long, knee). belt: height of the girdle over the hips' joint at rest."""
    out = []; v, n, r, q = b.v, b.n, b.r, b.q2; J, P, G = b.J, b.P, b.G; hipy = J['hips'][1]; by = hipy + belt
    limb = b.share('armL', 'armR', 'foreL', 'foreR', 'handL', 'handR'); leg = b.share('hips', 'thighL', 'thighR', 'shinL', 'shinR', 'footL', 'footR'); trunk = 1 - limb; low = b.share('thighL', 'shinL', 'footL', 'thighR', 'shinR', 'footR')
    # bodice: the body itself, clad; neckline round the throat, straps over the shoulders
    neck = J['neck']; rel = r - neck; nl = np.hypot(rel[:, 0] * .78, (rel[:, 1] + .01) * 1.15 - .15 * (rel[:, 2] > 0) * 0); shoulder = np.abs(r[:, 0]) / J['armL'][0]
    clad = (limb < .45) & (b.share('head') < .2) & (nl > .098) & (r[:, 1] < neck[1] + .06) & (shoulder < 1.02)
    if top == 'bare': clad &= (r[:, 1] < by) | ((r[:, 0] * 1. - (r[:, 1] - by) * .55 + .05 > 0))
    if top == 'none': clad &= r[:, 1] < by
    w, hg = widths(17, seed + 7); span = .5 + r[:, 0] / (.42 + .25 * np.clip(r[:, 1] - by, 0, 1)) + .03 * np.sin(r[:, 1] * 20); p = np.interp(span % 1, w, np.arange(18)); fold = ridge(p) * hg[np.floor(p).astype(int).clip(0, 17)]; vb = v + n * (.008 + .012 * fold * np.clip((r[:, 1] - by + .2) * 5, .3, 1))[:, None]
    fc = clad[q].all(1); under = fc & (r[q][:, :, 1].max(1) < by - .03); out.append(('cloth', *used(vb, q[fc & ~under])))
    # the path of the skirt: from girdle over the hips, knees to the feet
    up_ = G['hips'] @ A(0, 1, 0); front = G['hips'] @ A(0, 0, 1); S = P['hips'] + G['hips'] @ (A(0, by, J['hips'][2]) - J['hips']); kn = (P['shinL'] + P['shinR']) / 2; an = (P['footL'] + P['footR']) / 2; hp = (P['thighL'] + P['thighR']) / 2; kd = unit(kn - hp); ad = unit(an - kn)
    pts = [S, hp, hp * .45 + kn * .55, kn]; nn = [-up_, unit(-up_ + kd * .8), kd, unit(kd + ad)]; fr = [front, front, front, front]
    low_ = an + ad * ((b.J['footL'][1] - b.r[:, 1].min()) * .60); K = dict(long=low_, knee=kn + ad * -.02, calf=kn * .5 + an * .5)[legs] if hem is None else hem
    if legs != 'knee': pts += [kn * .5 + an * .5, K]; nn += [ad, ad]; fr += [front, front]
    else: pts = pts[:3] + [K]
    fr = [f if seat is None else np.asarray(seat, float) for f in fr]; fr[0] = front
    pts, nn, fr = np.array(pts), np.array(nn), np.array(fr); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]; NT = 56 if legs == 'long' else 36; s = np.linspace(0, d[-1], NT); C = np.stack([np.interp(s, d, pts[:, i]) for i in range(3)], 1); C = gaussian_filter1d(C, 2, axis=0, mode='nearest'); C[0], C[-1] = pts[0], pts[-1]; N = gaussian_filter1d(np.stack([np.interp(s, d, nn[:, i]) for i in range(3)], 1), 3, axis=0, mode='nearest'); F = np.stack([np.interp(s, d, fr[:, i]) for i in range(3)], 1)
    tq = q[(trunk[q] > .6).all(1) & (b.share('footL', 'footR')[q] < .5).all(1)]; tri = trimesh.Trimesh(v, np.r_[tq[:, :3], tq[:, [0, 2, 3]]], process=False)
    V, Q, R = garment(tri, C, N, F, pleats=pleats, amp=amp, flare=flow or (lambda t: .035 * t), seed=seed, swirl=swirl); NP = 180; out.append(('cloth', V, Q)); g = V.reshape(NT, NP, 3)
    lo = ('gold', *ring(g[-1][::2], .010, 6)); out.append(lo); out.append(('gold', *ring(g[-5][::2] + 0 * g[-1][::2], .005, 5)))
    c = g[-1].mean(0); m = np.concatenate([g[-1], g[-1] * .93 + c * .07 + (C[-2] - C[-1]) * .8]); out.append(('cloth', m, sheet(m, 2, NP)))  # turned-in hem
    if over:  # the overfold that hangs from the girdle over the hips
        k = 11; i = np.linspace(0, d[2] * .62, k); Co = np.stack([np.interp(i, s, C[:, x]) for x in range(3)], 1); No = np.stack([np.interp(i, s, N[:, x]) for x in range(3)], 1); Fo = np.stack([np.interp(i, s, F[:, x]) for x in range(3)], 1); ov, oq, _ = garment(tri, Co, No, Fo, pleats=pleats - 6, off=.024, amp=(.006, .022), flare=lambda t: .022 * t, seed=seed + 3)
        oz = ov.reshape(k, NP, 3); oz[-1] += (oz[-1] - oz[-2]) * (.9 * np.abs(np.sin(np.linspace(0, PI * 5, NP)))[:, None]); out.append(('cloth', oz.reshape(-1, 3), oq)); out.append(('gold', *ring(oz[-1][::2], .0065, 5)))
    bl = g[0]; c = bl.mean(0); rad = np.linalg.norm(bl - c, axis=1); bl = c + (bl - c) * (gaussian_filter1d(rad, 6, mode='wrap') / rad)[:, None]
    for e in (-.016, .0, .016): out.append(('gold', *ring((c + (bl - c) * 1.03 + up_ * (e + .008))[::3], .0105, 6)))
    buck = bl[0] + up_ * .008 + front * .012; out.append(('gold', *lathe([(.001, -.006), (.030, -.004), (.032, .004), (.020, .010), (.001, .012)], buck, human.rotation(A(0, 1, 0), front))))
    for s_ in 'LR':  # brooches on the shoulders
        if top == 'chiton' or s_ == 'L' and top == 'bare': i = np.argmin(np.linalg.norm(r - A((1 if s_ == 'L' else -1) * J['armL'][0] * .80, neck[1] + .022, J['armL'][2]), axis=1)); out.append(('gold', *lathe([(.001, .012), (.020, .014), (.016, .024), (.001, .028)], v[i], human.rotation(A(0, 1, 0), n[i]))))
    # skin: what the cloth leaves free
    hide = np.zeros(len(v), bool); T = pts
    zone = (low > .5) | (b.share('hips') > .5); cut = b.P; kl = {}
    for S_ in 'LR': a, e = P['thigh' + S_], P['shin' + S_]
    along = np.full(len(v), 0.); x = ((v[:, None] - C[None, ::3]) ** 2).sum(-1).argmin(1) / (len(C[::3]) - 1); inside = ((v - C[-1]) * N[-1]).sum(1) < -.02; hide = zone & inside & (x < .97); hide |= (r[:, 1] < by) & (limb < .4) & (low < .5)
    head = b.share('head', 'neck') > .5; B = human.base(); ey = (b.v0[B.joint['l-eye']].mean(0) + b.v0[B.joint['r-eye']].mean(0)) / 2; x, y, z = (r - ey).T; ax = np.abs(x); scalp = ((y > .058 - .9 * np.clip(ax - .040, 0, 1)) & (z < .075) | (z < -.060) & (y > -.055) | (y > .0) & (z < -.040)) & (b.share('head') > .5)
    if b.sex == 'male' : scalp |= (b.share('head') > .5) & (y < -.045 - .6 * np.clip(.055 - ax, 0, 1)) & (z > -.07) & ~((ax < .028) & (y > -.085))
    m = scalp.astype(float); e = np.r_[q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 3]], q[:, [3, 0]]]; cnt = np.bincount(e.ravel(), minlength=len(v)).clip(1)
    for _ in range(5): m = .4 * m + .6 * (np.bincount(e[:, 0], m[e[:, 1]], len(v)) + np.bincount(e[:, 1], m[e[:, 0]], len(v))) / cnt
    an_ = np.arctan2(x, y + .02); wav = ridge(an_ * 5.5 + .35 * np.sin(z * 55) + 3 * np.clip(-z - .1, 0, 1), .7); th = np.clip((m - .30) / .4, 0, 1); vh = v + n * (th * (.012 + .012 * wav))[:, None]; hf = (m[q] > .30).all(1); out.append(('hair', *used(vh, q[hf])))
    at = lambda p: G['head'] @ ((A(*p) + ey - J['head']) * b.big.get('head', 1.)) + P['head']
    if b.sex == 'female':
        for c_, rr, tl in ((at((0, .012, -.205)), .050, 0),): 
            ph = np.linspace(0, 2 * PI, 26, endpoint=False); la = np.linspace(-PI / 2 + .05, PI / 2 - .05, 13); U = np.array([[np.cos(b_) * np.cos(a_), np.cos(b_) * np.sin(a_), np.sin(b_)] for b_ in la for a_ in ph]); k = 1 + .10 * np.sin(np.repeat(la, 26) * 2 + np.tile(ph, 13) * 7); out.append(('hair', c_ + (U * (rr * k)[:, None]) @ G['head'].T, sheet(U, 13, 26)))
        a = np.linspace(-1.75, 1.75, 34); D = np.array([at((.083 * np.sin(x_) * 1.02, .070 + .024 * np.cos(x_), -.075 + .105 * np.cos(x_))) for x_ in a]); out.append(('gold', *ring(D, .0065 + .004 * np.cos(a * .9), 6, closed=False)))  # diadem
    skin = ~hide; fs = skin[q].any(1) & ~(fc & ~under) & ~(hf & (m[q] > .55).all(1)); fs &= ~(hide[q].all(1)); out.append(('skin', *used(v, q[fs]))); b.at = at; b.C, b.hemring = C, g[-1]; return out
def sole(parts, seat=None):
    low = min(v[:, 1].min() for v, f in parts.values()); return {k: (v - [0, low, 0], f) for k, (v, f) in parts.items()}, low
def moved(o, v): return v
# ---------------------------------------------------------------- who stands there
def artemis():
    """The huntress: a short chiton that flies behind her, bow in her left hand, her right hand at the quiver, a crescent on her brow."""
    b = Who('female', dict(l=HOLD), muscle=.72, weight=.42)
    b.pose(dict(hips=ry(8) @ rx(2), spine=rx(-2), chest=rx(-5) @ ry(-10), neck=ry(-8), head=ry(-16) @ rx(3), size=dict(head=.98), thighL=((.16, -.95, .42), 0), shinL=((.03, -1., -.10), 0), thighR=((-.13, -1., -.16), 0), shinR=((-.05, -.90, -.52), 0), footR=rx(24), footL=rx(0),
        armL=((.96, -.28, .30), 0), foreL=((.86, .14, .50), 0), gripL=(.10, 1., .06), armR=((-.90, .30, -.02), 0), foreR=((.52, .80, -.34), 0)))
    o = dress(b, 'knee', .13, True, 5, lambda t: .075 * t ** 1.2, 22, (.004, .040), .03); c, d, k = b.handle('L'); d = unit(d)
    # bow: a double curve of gold with a string
    t = np.linspace(-1, 1, 41); fwd = unit(k - d * (k @ d)) if True else A(0, 0, 1); side = A(1, 0, 0); side = unit(side - d * (side @ d)); prof = .16 * (1 - np.abs(t) ** 1.7) - .07 * np.clip((np.abs(t) - .78) / .22, 0, 1) ** 2 * -1; Bw = c + np.outer(t * .58, d) + np.outer(prof - .16, side); o.append(('gold', *ring(Bw, .016 * (1 - .55 * np.abs(t)) + .006 * (np.abs(t) < .09), 8, False))); o.append(('gold', *ring(np.array([Bw[1], (Bw[1] + Bw[-2]) / 2, Bw[-2]]), .0035, 5, False)))
    # quiver on her back with arrows
    G = b.G['chest']; c0 = b.P['chest'] + G @ A(-.03, .08, -.17); u = unit(G @ A(-.42, 1., .0)); R = human.rotation(A(0, 1, 0), u); o.append(('gold', *lathe([(.02, -.30), (.040, -.29), (.046, -.05), (.058, .22), (.066, .24), (.060, .26), (.02, .25)], c0, R, 16)))
    for i in range(6): p = c0 + R @ A(.030 * math.cos(i * 1.05), .25, .030 * math.sin(i * 1.05)); o.append(('gold', *ring(np.array([p, p + u * .05, p + u * .07, p + u * .13, p + u * .14]), np.array([.005, .005, .016, .014, .003]), 6, False)))
    k_ = b.share('chest', 'spine', 'neck') > .5; pk, nk_ = b.v[k_], b.n[k_]; S0 = b.P['chest'] + np.array([G @ A(-.12 + .26 * u_, .25 - .34 * u_, .02 + .16 * math.sin(PI * min(u_ * 1.15, 1))) for u_ in np.linspace(0, 1, 15)]); i_ = ((S0[:, None] - pk[None]) ** 2).sum(-1).argmin(1); S0 = gaussian_filter1d(pk[i_] + nk_[i_] * .026, 1, axis=0, mode='nearest'); o.append(('gold', *ring(S0, .010, 6, False)))
    low = b.share('shinL', 'footL', 'shinR', 'footR') > .5; top_ = b.J['footL'][1] + .24 + .018 * np.cos(np.arctan2(b.r[:, 0] - np.sign(b.r[:, 0]) * b.J['footL'][0], b.r[:, 2] - b.J['footL'][2]) * 1.); bt = low & (b.r[:, 1] < top_); bf = bt[b.q2].all(1); o.append(('gold', *used(b.v + b.n * .007, b.q2[bf])))  # hunting boots
    for S_ in 'LR':
        a, e = b.P['shin' + S_], b.P['foot' + S_]; d_ = unit(e - a); k_ = b.share('shin' + S_) > .5; m = e - d_ * .235; h_ = (b.v - m) @ d_; c_ = b.v[k_ & (np.abs(h_) < .012)]; c0 = c_.mean(0); rr = np.linalg.norm(c_ - c0, axis=1).mean() + .012; R = human.rotation(A(0, 1, 0), -d_); o.append(('gold', *ring([c0 + R @ A(rr * math.sin(x), .012 * math.cos(x), rr * math.cos(x)) for x in np.linspace(0, 2 * PI, 20, endpoint=False)], .013, 6)))
    a = np.linspace(-2.2, 2.2, 21); o.append(('gold', *ring(np.array([b.at((.062 * math.sin(x), .175 - .062 * math.cos(x), .018)) for x in a]), .0125 * np.cos(a / 2.3 * 1.5).clip(.12), 7, False)))
    return sole(pack(o))[0]
def nike():
    """Victory: she alights with her dress blown back, a wreath held high."""
    b = Who('female', dict(r=HOLD), muscle=.62, weight=.45)
    b.pose(dict(hips=rx(8), spine=rx(0), chest=rx(-8), neck=rx(-4), head=rx(4), size=dict(head=.98), thighL=((.07, -.95, .36), 0), shinL=((.02, -1., -.22), 0), thighR=((-.05, -1., -.05), 0), shinR=((-.02, -.92, -.40), 0), footL=rx(28), footR=rx(34), armR=((-.70, .62, .26), 0), foreR=((-.22, .93, .34), 0), gripR=(-.1, .5, .9), armL=((.72, -.66, .10), 0), foreL=((.62, -.52, .55), 0)))
    o = dress(b, 'long', .15, True, 9, lambda t: .11 * t ** 1.5, 24, (.004, .050), .04); c, d, k = b.handle('R'); w = c + A(0, .13, .02); a = np.linspace(0, 2 * PI, 30, endpoint=False); o.append(('gold', *ring([w + .115 * A(math.sin(x), math.cos(x), 0) for x in a], .016, 7)))
    for i in range(30): x = a[i]; p = w + .115 * A(math.sin(x), math.cos(x), 0); s = 1 if x < PI else -1; t_ = A(-math.cos(x), math.sin(x), 0) * (-s); q = unit(t_ * .8 + A(math.sin(x), math.cos(x), .3) * (.9 if i % 2 else -.7)); o.append(('gold', *ring(np.array([p, p + q * .022, p + q * .05]), np.array([.004, .013, .002]), 5, False)))
    return sole(pack(o))[0]
def nymph():
    """Seated on a rock, turned to the middle, a hand raised in wonder."""
    b = Who('female', muscle=.58, weight=.52)
    b.pose(dict(hips=rx(-6), spine=rx(4), chest=ry(-18) @ rx(4), neck=ry(-14), head=ry(-16) @ rx(-4), size=dict(head=.98), thighL=((.12, -.05, 1.), 0), shinL=((.0, -1., .12), 0), thighR=((-.16, -.16, 1.), 0), shinR=((.02, -1., -.30), 0), footR=rx(14), armL=((.42, -.86, .28), 0), foreL=((-.16, -.30, .94), 0), armR=((-.72, -.24, .62), 0), foreR=((-.34, .80, .50), 0)))
    o = dress(b, 'long', .14, False, 13, lambda t: .020 + .03 * t, 26, (.006, .034), .10, seat=(0, .75, .65)); return sole(pack(o))[0]
def recline(seed=21, top='chiton'):
    """Lying along the floor of the gable, propped on an elbow: head towards -x, feet towards +x."""
    b = Who('female', muscle=.55, weight=.55)
    b.pose(dict(hips=ry(24) @ rz(62), spine=rz(-12), chest=rz(-16) @ ry(-10), neck=rz(-10) @ ry(6), head=rz(-10) @ ry(10), size=dict(head=.98), thighL=((.80, .46, .42), 0), shinL=((.74, -.66, .06), 0), thighR=((.97, .02, .26), 0), shinR=((.98, -.10, -.12), 0), footL=rx(28), footR=rx(36), armR=((-.20, -.96, .20), 0), foreR=((-.30, -.06, .95), 0), armL=((.62, -.30, .72), 0), foreL=((.86, .10, .30), 0)))
    o = dress(b, 'long', .10, False, seed, lambda t: .018 + .02 * t, 24, (.006, .034), .22, top=top, seat=(.1, .8, .6)); return sole(pack(o))[0]
def stander(kind):
    if kind == 'maiden':
        b = Who('female', muscle=.55, weight=.5); b.pose(dict(hips=rz(2), chest=rz(-3), head=ry(14) @ rx(6), size=dict(head=.98), thighL=((.05, -1., .14), 0), shinL=((.03, -1., -.14), 0), thighR=((-.04, -1., .0), 0), shinR=((-.02, -1., -.02), 0), footL=rx(0), armR=((-.34, -.92, .18), 0), foreR=((.46, .52, .62), 0), armL=((.26, -1., .05), 0), foreL=((.16, -.98, .30), 0))); o = dress(b, 'long', .15, True, 31, lambda t: .03 * t, 20, (.006, .034))
    elif kind == 'priest':
        b = Who('male', dict(r=HOLD), muscle=.7, weight=.5); b.pose(dict(hips=rz(-2), chest=rz(3), head=ry(-16), size=dict(head=.98), thighL=((.05, -1., .0), 0), shinL=((.02, -1., -.02), 0), thighR=((-.08, -1., .15), 0), shinR=((-.02, -1., -.15), 0), footR=rx(0), armR=((-.52, -.60, .50), 0), foreR=((-.20, .90, .45), 0), gripR=(-.04, 1., .0), armL=((.24, -.96, .22), 0), foreL=((-.55, .10, .74), 0))); o = dress(b, 'calf', .12, False, 37, lambda t: .03 * t, 18, (.008, .036), .12, top='bare'); c, d, k = b.handle('R'); d = unit(d); o.append(('gold', *ring(np.array([c - d * (c[1] - .02) / d[1], c, c + d * .55]), .013, 7, False))); o.append(('gold', *lathe([(.002, .5), (.045, .56), (.045, .62), (.002, .70)], c, human.rotation(A(0, 1, 0), d), 10)))
    else:
        b = Who('female', muscle=.6, weight=.48); b.pose(dict(hips=rz(-2), chest=rz(3) @ ry(8), head=ry(-20) @ rx(4), size=dict(head=.98), thighL=((.03, -1., .02), 0), shinL=((.02, -1., -.02), 0), thighR=((-.07, -1., .2), 0), shinR=((-.03, -1., -.2), 0), armL=((.46, .78, .30), 0), foreL=((-.40, .84, .30), 0), armR=((-.30, -.95, .1), 0), foreR=((-.10, -.96, .25), 0))); o = dress(b, 'long', .15, True, 41, lambda t: .04 * t, 20, (.006, .038), .05)
        c = b.at((0, .205, -.07)); o.append(('gold', *lathe([(.03, -.085), (.05, -.08), (.11, .0), (.125, .05), (.12, .055), (.002, .05)], c, n=18))); [o.append(('gold', *lathe([(.002, -.03), (.028, -.015), (.03, .01), (.002, .03)], c + A(.07 * math.sin(i * 1.05), .07, .07 * math.cos(i * 1.05)), n=8))) for i in range(6)]
    return sole(pack(o))[0]
def cult():
    """The goddess' own image: only head, throat and the arms that bless; the rest is built round her."""
    b = Who('female', dict(l={k: (4, 6, 4) for k in range(1, 6)}, r={k: (4, 6, 4) for k in range(1, 6)}), muscle=.5, weight=.5); b.pose(dict(head=rx(3), size=dict(head=1.0, handL=1.1, handR=1.1), armL=((.30, -1., .12), 0), foreL=((.62, .10, .78), 0), armR=((-.30, -1., .12), 0), foreR=((-.62, .10, .78), 0))); o = dress(b, 'long', .15, False, 51, lambda t: .0, 20, (.002, .006)); p = pack(o); low = min(v[:, 1].min() for v, f in p.values()); p = {k: (v - [0, low, 0], f) for k, (v, f) in p.items()}; p['mark'] = (np.array([b.at((0, .0, 0)) - [0, low, 0], b.P['chest'] - [0, low, 0], b.P['neck'] - [0, low, 0], b.P['handL'] - [0, low, 0]]), np.zeros((0, 4), int)); return p
# ---------------------------------------------------------------- deer
def mane(v, f, ne, hd):
    """Shaggy throat and chest, ribs that show a little."""
    a, b = A(.42, .86, 0), np.array(hd) - [.05, .05, 0]; u = b - a; t = np.clip((v - a) @ u / (u @ u), 0, 1); d = v - a - t[:, None] * u; fr = np.clip(1.15 - np.linalg.norm(d, axis=1) / .24, 0, 1) * np.clip((v[:, 1] - .70) / .10, 0, 1) * np.clip((t - .0) / .05 + .5, 0, 1) * np.clip((.97 - t) / .15, 0, 1); n = human.vnormals(v, np.c_[f, f[:, 2]]); n = n if (n * (v - v.mean(0))).sum() > 0 else -n
    an = np.arctan2(v[:, 2], (d @ unit(A(u[1], -u[0], 0)))); s = .5 + .5 * np.sin(an * 11 + 3.2 * np.sin(t * 15) + t * 4); front = np.clip(d @ unit(A(u[1], -u[0], 0)) / .10 + .6, 0, 1); return v + n * (fr * (.016 * (s - .35) + .022 * front))[:, None] + n * (.0035 * np.sin(v[:, 0] * 62) * np.exp(-((v[:, 0] - .02) / .13) ** 2) * np.exp(-((v[:, 1] - .84) / .09) ** 2))[:, None]
def deer(how='proud', stag=True, vox=.0095):
    """A red deer, facing +x, its shoulder 1 high. how: proud (a foreleg lifted, looking out at us), run."""
    from skimage.measure import marching_cubes
    lo, hi = A(-.95, -.10, -.34), A(1.35, 1.85, .46); ax = [np.arange(lo[i], hi[i], vox, dtype=np.float32) for i in range(3)]; X = np.stack(np.meshgrid(*ax, indexing='ij'), -1)
    su = lambda a, b, k: np.minimum(a, b) - np.maximum(k - np.abs(a - b), 0) ** 2 / k * .25
    def ell(c, r, R=np.eye(3)): y = (X - A(*c).astype(np.float32)) @ np.asarray(R, np.float32) / A(*r).astype(np.float32); k = np.sqrt((y ** 2).sum(-1)); return (k - 1) * min(r)
    def cone(a, b, ra, rb, flat=1.): a, b = A(*a), A(*b); u = b - a; y = X - a.astype(np.float32); t = np.clip(y @ u.astype(np.float32) / (u @ u), 0, 1); d = y - t[..., None] * u.astype(np.float32); return np.sqrt((d ** 2).sum(-1)) - (ra + (rb - ra) * t)
    run = how == 'run'; D = ell((.27, .84, 0), (.25, .215, .145)); D = su(D, ell((.0, .83, 0), (.36, .165, .128)), .10); D = su(D, ell((-.33, .86, 0), (.23, .195, .140)), .10); D = su(D, cone((-.25, .98, 0), (.28, 1.0, 0), .05, .06), .10); D = su(D, cone((.36, .78, 0), (.50, 1.0, 0), .15, .115), .10)
    if run: hd, ne = A(.86, 1.30, 0), A(.62, 1.10, 0)
    else: hd, ne = A(.64, 1.46, .0), A(.57, 1.20, 0)
    D = su(D, cone((.44, .95, 0), ne, .135, .095), .10); D = su(D, cone(ne, hd + [-.02, -.01, 0], .098, .068), .06); R = ry(0 if run else -38) @ rz(-20 if run else -24); hp = lambda *p: hd + R @ A(*p)
    D = su(D, ell(hd, (.095, .075, .066), R), .05); D = su(D, cone(hp(.03, -.008, 0), hp(.25, -.022, 0), .058, .031), .04); D = su(D, cone(hp(-.01, -.040, 0), hp(.20, -.050, 0), .040, .021), .03); D = su(D, cone(hp(.235, -.012, 0), hp(.262, -.024, 0), .028, .026), .02)
    for s in (-1, 1): D = su(D, cone(hp(.045, .030, s * .046), hp(.085, .022, s * .042), .020, .017), .02); D = su(D, ell(hp(-.075, .070, s * .115), (.030, .018, .095), R @ rx(s * 24)), .02); D = np.maximum(D, -ell(hp(-.050, .078, s * .125), (.016, .012, .070), R @ rx(s * 24)))
    D = su(D, cone((-.53, .96, 0), (-.63, .84, 0), .045, .022), .05)
    def legs(pts, rad, k):
        nonlocal D
        L = None
        for a, b, ra, rb in zip(pts, pts[1:], rad, rad[1:]): c = cone(a, b, ra, rb); L = c if L is None else su(L, c, .025)
        D = su(D, L, k)
    fr, br = (.098, .062, .034, .026, .020, .027, .024), (.135, .092, .042, .034, .022, .028, .024)
    if run: F = [((.33, .80, .07), (.44, .62, .08), (.72, .60, .08), (.74, .58, .08), (.92, .40, .08), (.95, .38, .08), (1.00, .35, .08)), ((.33, .80, -.07), (.40, .60, -.08), (.60, .46, -.08), (.60, .44, -.08), (.50, .22, -.08), (.49, .20, -.08), (.47, .15, -.08))]; H = [((-.36, .86, .08), (-.36, .64, .09), (-.68, .56, .09), (-.70, .54, .09), (-.90, .32, .09), (-.90, .30, .09), (-.91, .24, .09)), ((-.36, .86, -.08), (-.28, .62, -.09), (-.54, .46, -.09), (-.56, .44, -.09), (-.72, .18, -.09), (-.72, .16, -.09), (-.72, .10, -.09))]
    else: F = [((.33, .80, .07), (.44, .66, .085), (.66, .58, .085), (.68, .56, .085), (.60, .32, .085), (.59, .30, .085), (.61, .24, .085)), ((.33, .80, -.07), (.30, .60, -.085), (.335, .36, -.085), (.335, .33, -.085), (.325, .10, -.085), (.33, .08, -.085), (.36, .03, -.085))]; H = [((-.36, .86, .08), (-.24, .64, .095), (-.47, .42, .09), (-.48, .39, .09), (-.43, .10, .09), (-.425, .08, .09), (-.395, .03, .09)), ((-.36, .86, -.08), (-.33, .64, -.095), (-.60, .44, -.09), (-.61, .41, -.09), (-.60, .10, -.09), (-.595, .08, -.09), (-.565, .03, -.09))]
    for s in (-1, 1): D = su(D, ell((.30, .84, s * .075), (.125, .20, .078), rz(-14)), .035); D = su(D, ell((-.345, .83, s * .072), (.165, .20, .082), rz(16)), .035)
    for p in F: legs(p, fr, .045)
    for p in H: legs(p, br, .07)
    v, f, _, _ = marching_cubes(D, 0., spacing=(vox,) * 3); v = v + lo; v = mane(v, f, ne, hd); a, b_, c = (v[f[:, i]] for i in range(3)); f = f[:, ::-1] if np.einsum('ij,ij->i', a, np.cross(b_, c)).sum() < 0 else f; o = [('body', v, f)]
    if stag:
        for s in (-1, 1):
            def w(*p): return hp(p[0], p[1], s * p[2])
            beam = np.array([w(-.045, .055, .035), w(-.08, .16, .085), w(-.13, .30, .18), w(-.14, .44, .245), w(-.10, .58, .255), w(-.03, .68, .22)]); from sdf import spline
            o.append(('body', *ring(spline(beam, 22), np.r_[np.linspace(.027, .012, 20), .009, .006, .002], 8, False)))
            for a, tip, k in (((-.065, .10, .055), (.10, .22, .10), .016), ((-.09, .19, .105), (.07, .33, .15), .014), ((-.135, .33, .195), (.02, .47, .24), .014), ((-.125, .50, .255), (-.20, .68, .33), .013), ((-.10, .58, .255), (-.10, .76, .30), .012)):
                a, tip = A(*a), A(*tip); m = (a + tip) / 2 - A(-.03, .05, 0); o.append(('body', *ring(spline(np.array([w(*a), w(*m), w(*tip)]), 9), np.r_[np.linspace(k, .005, 9), .002], 7, False)))
    return pack(o)
def lighter(parts, keep):
    """Fewer triangles; keep = {part: number}."""
    import bpy; o = {}
    for k, (v, f) in parts.items():
        f = np.asarray(f); t = [list(dict.fromkeys(map(int, x))) for x in f]; t = [x for x in t if len(x) > 2]; n = sum(len(x) - 2 for x in t); m = bpy.data.meshes.new(k); m.from_pydata(v.tolist(), [], t); m.update(); b = bpy.data.objects.new(k, m); bpy.context.scene.collection.objects.link(b); lim = keep.get(k, 0)
        if k == 'mark': o[k] = v, np.zeros((0, 3), int); continue
        w = b.modifiers.new('w', 'WELD'); w.merge_threshold = 1e-4; w = b.modifiers.new('t', 'TRIANGULATE')
        if lim and n > lim: d = b.modifiers.new('d', 'DECIMATE'); d.ratio = lim / n
        e = b.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); co = np.empty(len(e.vertices) * 3); e.vertices.foreach_get('co', co); e.calc_loop_triangles(); i = np.empty(len(e.loop_triangles) * 3, np.int32); e.loop_triangles.foreach_get('vertices', i); o[k] = co.reshape(-1, 3), i.reshape(-1, 3); bpy.data.objects.remove(b)
    return o
SIZES = dict(artemis=dict(skin=9000, cloth=15000, gold=7000, hair=3500), nike=dict(skin=5000, cloth=11000, gold=5000, hair=2200), nymph=dict(skin=5500, cloth=12000, gold=2500, hair=2500), recline=dict(skin=6500, cloth=12000, gold=2500, hair=2500), maiden=dict(skin=520, cloth=1080, gold=150, hair=170), priest=dict(skin=620, cloth=980, gold=190, hair=190), basket=dict(skin=520, cloth=1080, gold=230, hair=130), cult=dict(skin=9000, cloth=3000, hair=2500, gold=1500), stag=dict(body=13000), doe=dict(body=1250))
MAKE = dict(artemis=artemis, nike=nike, nymph=nymph, recline=recline, maiden=lambda: stander('maiden'), priest=lambda: stander('priest'), basket=lambda: stander('basket'), cult=cult, stag=lambda: deer('proud', True), doe=lambda: deer('run', False))
def figures(only=None):
    """{name: {part: (points, triangles)}}, from the store or made now."""
    have = dict(np.load(STORE)) if os.path.exists(STORE) else {}
    for n in (only or [m for m in MAKE if not any(k.startswith(m + '/') for k in have)]):
        import time; t = time.time(); p = lighter(MAKE[n](), SIZES[n]); have = {k: x for k, x in have.items() if not k.startswith(n + '/')}
        for k, (v, f) in p.items(): have[f'{n}/{k}/v'] = v.astype(np.float32); have[f'{n}/{k}/f'] = f.astype(np.int32)
        print(n, {k: len(f) for k, (v, f) in p.items()}, round(time.time() - t, 1), 's', flush=True); np.savez(STORE, **have)
    o = {}
    for k in have:
        n, part, w = k.split('/')
        if w == 'v': o.setdefault(n, {})[part] = have[k].astype(float), have[f'{n}/{part}/f']
    return o
if __name__ == '__main__':
    figures(sys.argv[1].split(',') if len(sys.argv) > 1 and sys.argv[1] != 'all' else (list(MAKE) if len(sys.argv) > 1 else None))
