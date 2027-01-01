"""The sculptor's yard of the Mausoleum: robed and armed figures from the free body model, a seated lion, the battle of Greeks and Amazons, the four horses.
python3 halicarnassus_figs.py make NAME... writes out/halicarnassus_NAME.npz (material -> points and triangles); `clay NAME...` shows them.
Figures stand on y = 0, about 1.8 high, x = their left, z = front; scaled when they are set up."""
import sys, os, math, time, numpy as np, human, muscle, pose, people, trimesh, locks
from human import unit
from scipy.ndimage import gaussian_filter1d, gaussian_filter
PI = math.pi; A = lambda *v: np.array(v, float); OUT = os.path.dirname(os.path.abspath(__file__)) + '/out/halicarnassus_'
sst = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
import zeus as _z
people.PEOPLE['hero'] = dict(age=32, muscle=1., weight=.5, race=dict(caucasian=1.), ideal=1., head=1.06, girth=1.02, shape={**{k: x * .55 for k, x in _z.T.items()}, **{k: x * .7 for k, x in _z.FACE.items() if 'age' not in k}})
people.PEOPLE['elder'] = dict(age=52, muscle=.8, weight=.5, race=dict(caucasian=1.), ideal=1., head=1.08, girth=1., shape={**{k: x * .3 for k, x in _z.T.items()}, **_z.FACE})
people.PEOPLE['lady'] = dict(age=27, muscle=.6, weight=.5, race=dict(caucasian=1.), ideal=1., head=1.06, girth=1., shape={'nose/nose-greek-incr': .5, 'eyes/*-eye-scale-incr': .4, 'mouthClose': .1, 'neck/neck-scale-vert-incr': .3})
muscle.MEN['hero'] = (3.4, 8., 1., 4.2, .7); muscle.FLANK['hero'] = 9.; muscle.MEN['elder'] = (2., 9., .8, 2., .8); muscle.FLANK['elder'] = 9.
FIST = {0: (18, 30, 20), 1: (30, 34, 40), 2: (72, 92, 50), 3: (74, 94, 50), 4: (76, 94, 50), 5: (78, 92, 48)}; EASY = {1: (10, 12, 12), 2: (14, 22, 14), 3: (20, 28, 16), 4: (26, 34, 18), 5: (30, 36, 18)}
class Body(pose.Body):
    """pose.Body that can also be a woman."""
    def __init__(o, name, hands):
        o.woman = name == 'lady'
        if o.woman:
            real, h0, s0 = human.target, muscle.height, muscle.soften; human.person.cache_clear(); n2 = human._whole(2)[0].shape[0]; human.target = lambda k: real(k.replace('-male-', '-female-').replace('/male-', '/female-')) if k.startswith('macro') else real(k); muscle.height = lambda n: np.zeros(n2); muscle.soften = lambda h, mm: h
            try: super().__init__(name, hands)
            finally: human.target, muscle.height, muscle.soften = real, h0, s0
        else: super().__init__(name, hands)
class Fig:
    def __init__(o, who, how, hands):
        o.b = Body(who, hands); how = dict(how); o.v = o.b.pose(how); o.q = o.b.q2; lo = o.v[np.unique(o.q)][:, 1].min(); o.up = A(0, -lo, 0); o.v = o.v + o.up; o.W = o.b.S2 @ o.b.W0; o.parts = {}; o.w = lambda *n: o.W[:, [human.BONES.index(x) for x in n]].sum(1); o.J = {k: p + o.up for k, p in o.b.P.items()}; o.n = human.vnormals(o.v, o.q); o.hide = np.zeros(len(o.v), bool); o.woman = o.b.woman
        used = np.zeros(len(o.v), bool); used[np.unique(o.q)] = True; o.used = used; o.core = (o.w('hips', 'spine', 'chest', 'neck', 'thighL', 'thighR', 'shinL', 'shinR') > .5) & used; o.tri = np.r_[o.q[:, :3], o.q[:, [0, 2, 3]]]; o.coremesh = trimesh.Trimesh(o.v, o.tri[o.core[o.tri].all(1)], process=False)
    def add(o, mat, v, f):
        f = np.asarray(f) if not isinstance(f, list) else np.array([t for x in f for t in ([x] if len(x) == 3 else [[x[0], x[i], x[i + 1]] for i in range(1, len(x) - 1)])]); f = f if f.shape[1] == 3 else np.r_[f[:, :3], f[:, [0, 2, 3]]]; o.parts.setdefault(mat, []).append((np.asarray(v, float), f))
    def pile(o, mat, p): o.add(mat, np.concatenate(p.v), p.f)
    def hit(o, mesh, phi, y, c):
        d = np.stack([np.sin(phi), 0 * phi, np.cos(phi)], -1); s = np.stack([c[..., 0] + d[..., 0] * 2, y, c[..., 1] + d[..., 2] * 2], -1); loc, ri, _ = mesh.ray.intersects_location(s.reshape(-1, 3), -d.reshape(-1, 3), multiple_hits=False); r = np.full(phi.size, np.nan); r[ri] = 2 - np.linalg.norm(loc - s.reshape(-1, 3)[ri], axis=1); r[r < .005] = np.nan; return r.reshape(phi.shape)
    def drape(o, NP=240, NY=130, ylow=.03, tight=.45, flare=.05, belt=None, free=None):
        """How far out a cloth hangs that lies over trunk and legs: a table over (height, direction)."""
        ph = np.linspace(-PI, PI, NP, endpoint=False); ytop = o.J['neck'][1] + .03; ys = np.linspace(ylow, ytop, NY); cv = o.v[o.core]; c = []
        for y in ys: m = cv[np.abs(cv[:, 1] - y) < .025]; c.append(((m[:, 0].min() + m[:, 0].max()) / 2, (m[:, 2].min() + m[:, 2].max()) / 2) if len(m) > 3 else c[-1] if c else (0, 0))
        c = gaussian_filter1d(np.array(c), 6, axis=0); PH, Y = np.meshgrid(ph, ys); C = np.repeat(c[:, None], NP, 1); r = o.hit(o.coremesh, PH, Y, C); H = np.zeros_like(r)
        from scipy.spatial import ConvexHull
        for j in range(NY):
            for w in (.012, .04, .12, .3): 
                m = cv[np.abs(cv[:, 1] - ys[j]) < w][:, [0, 2]] - c[j]
                if len(m) > 12: break
            h = ConvexHull(m); e = h.equations; den = np.outer(np.sin(ph), e[:, 0]) + np.outer(np.cos(ph), e[:, 1]); t = np.where(den > 1e-9, -e[:, 2] / np.maximum(den, 1e-9), np.inf); H[j] = t.min(1)
        r = np.where(np.isnan(r), H, np.minimum(r, H)); w = tight * np.ones(NY); w[ys > o.J['chest'][1]] = .30 if o.woman else .6; B = H + (r - H) * w[:, None]; B = gaussian_filter(B, (2.5, 2.5), mode=('nearest', 'wrap')); hip = np.argmin(np.abs(ys - o.J['thighL'][1]))
        for j in range(hip, -1, -1): B[j] = np.maximum(B[j], B[j + 1] * (1 - .0006) + flare * (ys[1] - ys[0]))
        o.ph, o.ys, o.c, o.B, o.H, o.raw = ph, ys, c, B, H, r; return o
    def at(o, ph, y, off=0.):
        from scipy.ndimage import map_coordinates
        i = (y - o.ys[0]) / (o.ys[1] - o.ys[0]); j = (np.mod(ph + PI, 2 * PI)) / (2 * PI) * len(o.ph); r = map_coordinates(o.B, [i, j], order=1, mode='grid-wrap') if 0 else map_coordinates(np.c_[o.B, o.B[:, :2]], [np.clip(i, 0, len(o.ys) - 1), j], order=1) + off
        cx, cz = (np.interp(y, o.ys, o.c[:, k]) for k in (0, 1)); return np.stack([cx + r * np.sin(ph), y, cz + r * np.cos(ph)], -1)
def folds(ph, v, n, rng, wander=.25, sharp=.62, share=.72):
    """Ridges that run down a cloth: value 0 (valley) .. 1 over direction ph and way down v (0..1)."""
    w = np.cumsum(.45 + 1.1 * rng.random(n + 1)); w = (w - w[0]) / (w[-1] - w[0]) * 2 * PI - PI; k = rng.random(6) * 6.28; u = ph + wander / n * 2 * PI * (np.sin(v * 3.1 + 3 * ph + k[0]) + .6 * np.sin(v * 6.3 + 5 * ph + k[1])); u = np.mod(u + PI, 2 * PI) - PI; p = np.interp(u, w, np.arange(n + 1)); i = np.floor(p).astype(int).clip(0, n - 1); f = p - np.floor(p); h = (.55 + .45 * rng.random(n + 1))[i]; lean = (.5 + .22 * (rng.random(n + 1) - .5))[i]; g = np.where(f < lean, f / lean * .5, .5 + (f - lean) / (1 - lean) * .5)
    return h * np.sin(PI * g) ** sharp
def grid(F, mat, P, closed=True, thick=.0):
    m, n = P.shape[:2]; i = np.arange(m * n).reshape(m, n); j = np.roll(i, -1, 1) if closed else i[:, 1:]; k = i if closed else i[:, :-1]; f = np.stack([k[:-1], j[:-1], j[1:], k[1:]], -1).reshape(-1, 4); F.add(mat, P.reshape(-1, 3), f)
def chiton(F, mat, hem=.05, n=26, seed=1, belt=True, amp=.022, free=0, top=(.165, .10), over=None, trim='gold', NP=440, upper=True, flare=.06, tight=.45, loose=True):
    """A woollen dress: belted, deep folds below, a fold of cloth that hangs over the belt. free: +1/-1 the side of the leg that presses through."""
    F.drape(ylow=max(hem - .05, .005), flare=flare, tight=tight); rng = np.random.default_rng(seed); J = F.J; by = J['spine'][1] + .045; ph = np.linspace(-PI, PI, NP, endpoint=False); sh = (J['armL'][1] + J['armR'][1]) / 2 + .035
    c = np.cos(ph); ytop = np.where(c > 0, sh - top[0] * np.abs(c) ** 1.5, sh - top[1] * np.abs(c) ** 1.5); soft = gaussian_filter(F.B, (5, 6), mode=('nearest', 'wrap')); z_ = sst(by, by + .06, F.ys)[:, None]; F.B = F.B * (1 - z_) + (soft + .004) * z_ if loose else F.B
    kn = J['shin' + ('L' if free > 0 else 'R')]; 
    def press(PH, Y):  # where the bent leg pushes the cloth smooth
        if not free: return 0 * Y
        a = np.arctan2(kn[0] - np.interp(Y, F.ys, F.c[:, 0]), kn[2] + .05 - np.interp(Y, F.ys, F.c[:, 1])); d = np.mod(PH - a + PI, 2 * PI) - PI; return np.exp(-(d / .62) ** 2) * sst(kn[1] - .42, kn[1] - .05, Y) * sst(by - .05, by - .25, Y)
    lo = hem + .012 * np.sin(3 * ph) - .01 * c; NY = 90; t = np.linspace(0, 1, NY)[:, None]; PH = np.repeat(ph[None], NY, 0); Y = lo + t * (by - lo); v = (by - Y) / max(by - hem, .1); f = folds(PH, v, n, rng); f2 = folds(PH, v, n * 2 + 3, rng, .2); a = amp * (.25 + 1. * sst(0, .55, v)) * (1 - .80 * press(PH, Y)); P = F.at(PH, Y); N = np.stack([np.sin(PH), 0 * PH, np.cos(PH)], -1); cin = np.exp(-((by - Y) / .05) ** 2) * .012
    P = P + N * (f * a * 1.25 + f2 * a * .30 - .2 * a + .006 - cin)[..., None]; rim = P[0]; inner = rim - N[0] * .02 + A(0, .02, 0); deep = inner - N[0] * .05 + A(0, .10, 0); grid(F, mat, np.concatenate([deep[None], inner[None], P]));
    if trim:  # a gold border above the hem
        q = P[3:7] + N[3:7] * .0035; grid(F, trim, q)
    if upper:
        NU = 60; t = np.linspace(0, 1, NU)[:, None]; Y = by + t * (ytop - by); PH = np.repeat(ph[None], NU, 0); v = t; conv = PH + .55 * np.sin(2 * PH) * t * .6; f = folds(conv, v * .6, n + 4, rng, .25); a = amp * .45 * (.35 + .65 * np.sin(PI * np.clip(t * .9 + .1, 0, 1)) ** .6); P = F.at(PH, Y); N = np.stack([np.sin(PH), .0 * PH, np.cos(PH)], -1); cin = np.exp(-((Y - by) / .04) ** 2) * .012; P = P + N * (f * a * 1.1 + .006 - cin)[..., None]; e = P[-1] - N[-1] * .022; grid(F, mat, np.concatenate([P, e[None]])); F.neck = P[-1]
        if trim: grid(F, trim, P[-4:-1] + N[-4:-1] * .003)
    if over:  # the overfold: a second, shorter skirt over the hips
        y0 = by + .03; y1 = by - over; zig = folds(ph, 0 * ph, n, np.random.default_rng(seed)); lo = y1 + .035 * (1 - zig) * 1 - .02 * np.abs(np.sin(ph)) ; NO = 34; t = np.linspace(0, 1, NO)[:, None]; Y = lo + t * (y0 - lo); PH = np.repeat(ph[None], NO, 0); f = folds(PH, t * .3, n, np.random.default_rng(seed)); P = F.at(PH, Y); N = np.stack([np.sin(PH), 0 * PH, np.cos(PH)], -1); a = amp * (.35 + .8 * (1 - t)); P = P + N * (f * a * 1.2 + .024 * (1 - t) + .014)[..., None]; e = P[0] - N[0] * .016 + A(0, .012, 0); grid(F, mat, np.concatenate([e[None], P]))
        if trim: grid(F, trim, P[1:4] + N[1:4] * .003)
    if belt: 
        k = np.linspace(-PI, PI, 97); from_ = []
        for dy, r in ((.0, .011), (.016, .008), (-.016, .008)): p = F.at(k, np.full(97, by + dy + (.02 if over else 0)), .016 + (.006 if over else 0)); tube(F, belt if isinstance(belt, str) else 'gold', p, r, 7)
    F.by = by; cover = F.core & (F.v[:, 1] > hem + .05) & (F.v[:, 1] < sh - (.105 if loose else .16)); F.hide |= cover; return F
def tube(F, mat, pts, r, n=8, **kw): from kit import Pile; p = Pile(); p.tube(pts, r, n, **kw); F.pile(mat, p)
def himation(F, mat, seed=3, n=17, low=.22, amp=.022, trim='gold', shoulder=1, NP=420, lift=.016):
    """The cloak: from under the right arm, round the back and the legs, and over the left shoulder; deep slanting folds."""
    rng = np.random.default_rng(seed); J = F.J; by = J['spine'][1]; s = shoulder; ph = np.linspace(-PI, PI, NP, endpoint=False); q = ph * s; sh = J['armL'][1] + .045
    up_ = by - .03 + (sh - by + .03) * np.where(q > 0, sst(-.25, 1.10, q) * 1., 0) ; up_ = np.where(q < 0, by - .03 + (sh - by + .03) * np.maximum(sst(-2.05, -3.0, q) * .72, 0) + (0) * q, up_); up_ = np.where(q > 1.15, sh - .30 * (sh - by) * sst(1.9, 3.14, q), up_); up_ = np.where(q < -2.0, by - .03 + .70 * (sh - by + .03) * sst(-2.0, -3.1, q), up_)
    up_ = np.interp(ph, ph, gaussian_filter1d(up_, 5, mode='wrap')); lo = low + .07 * np.sin(q * .5 + .3) + .05 * np.cos(q - .9); NT = 120; t = np.linspace(0, 1, NT)[:, None]; Y = lo + t * (up_ - lo); PH = np.repeat(ph[None], NT, 0); Q = PH * s
    sl = .95; phase = Q - sl * (Y - by) * (.4 + .9 * sst(by - .5, by + .1, Y)) * 2.1 * np.exp(-((Q - .2) / 1.5) ** 2); f = folds(np.mod(phase + PI, 2 * PI) - PI, 1 - t, n, rng, .35, .7); f2 = folds(np.mod(phase + PI, 2 * PI) - PI, t, n * 2 + 1, rng, .3); a = amp * (.55 + .45 * (1 - t)); P = F.at(PH, Y); N = np.stack([np.sin(PH), 0 * PH, np.cos(PH)], -1); P = P + N * (f * a * 1.2 + f2 * a * .25 + lift)[..., None]
    e = P[0] - N[0] * .022 + A(0, .012, 0); e2 = e - N[0] * .05 + A(0, .06, 0); top = P[-1] - N[-1] * .02; grid(F, mat, np.concatenate([e2[None], e[None], P, top[None]]))
    if trim: grid(F, trim, P[3:7] + N[3:7] * .0035)
    k = np.r_[np.arange(NP), 0]; roll = P[-3][k]; w = Q[0][k]; 
    for d, r in ((0, .020), (-.026, .017), (-.05, .013)): tube(F, mat, roll + np.stack([N[0][k][:, 0] * .008, np.full(NP + 1, d), N[0][k][:, 2] * .008], -1)[:], r * (1 + .25 * np.sin(w * 9 + d * 60)), 9)
    # the end that falls in front of the shoulder
    for x0, L, k0 in ((.62, .62, 0),):
        pa = np.linspace(-.20, .20, 40); tt = np.linspace(0, 1, 50)[:, None]; zz = np.abs(np.mod(np.linspace(0, 4, 40), 1) - .5) * 2; Yp = sh - .01 - tt * (L + .10 * zz[None] * tt); q0 = s * (x0 + .12 * (1 - tt)) ; PP = F.at(np.broadcast_to(q0 + pa[None] * (.55 + .55 * tt), (50, 40)), Yp); NN = np.stack([np.sin(q0 + 0 * pa[None]), 0 * Yp, np.cos(q0 + 0 * pa[None])], -1); PP = PP + NN * (.040 + .020 * np.sin(np.linspace(0, 8 * PI, 40))[None] * (.5 + .5 * tt))[..., None]; back = PP[::-1] - NN * .012; grid(F, mat, PP, False); grid(F, mat, back, False)
        if trim: grid(F, trim, PP[-5:-2] + NN[-5:-2] * .003, False)
    F.hide |= F.core & (F.v[:, 1] > lo.max() + .03) & (F.v[:, 1] < by); return F
def skin(F, mat='marble', keep=None):
    """What still shows of the body, and the eyes."""
    from kit import Pile; H = head_of(F); p = Pile(); [p.ball(H.out(H.eye[s]) + F.up, .0158 * F.b.p.p.get('head', 1.), 14) for s in 'lr']; F.add(mat, np.concatenate(p.v), p.f)
    used = ~F.hide if keep is None else keep & ~F.hide; f = F.tri[used[F.tri].any(1)]; u, i = np.unique(f, return_inverse=True); F.add(mat, F.v[u], i.reshape(-1, 3))
def head_of(F): return locks.Head(F.b, F.v - F.up)
def bearded(F, mat='marble', seed=4):
    H = head_of(F); p = locks.build(H, seed); 
    [F.add(mat + '.hair', p[k][0] + F.up, p[k][1]) for k in ('hair', 'beard')]; F.add(mat, p['brow'][0][::1] + F.up, p['brow'][1]) if 0 else None
    return H
def ladyhair(F, mat='marble', crown='gold', knot=True, seed=1):
    """Waved hair parted in the middle, a knot behind, a diadem."""
    from kit import Pile
    H = head_of(F); ey = (H.eye['l'] + H.eye['r']) / 2; f = F.tri[np.isin(F.tri, H.skin).all(1)]; u, i = np.unique(f, return_inverse=True); v, n = H.v[u], H.n[u]; x, y, z = v[:, 0], v[:, 1] - ey[1], v[:, 2] - ey[2]; line = .052 - 1.25 * np.clip(np.abs(x) - .022, 0, 1) + .0; a = sst(-.008, .012, np.where(z > -.075, y - line, .05 * np.ones_like(y) * np.where(y > -.055, 1, -1) + np.minimum(y + .055, 0))); a *= (z < .09)
    ang = np.arctan2(y - .02, -(z + .085)); w = .5 + .5 * np.sin(np.abs(x) * 190 + 9 * np.sin(ang * 3) * .35 + ang * 5); wave = .5 + .5 * np.sin(ang * 15 + np.abs(x) * 40); part = np.exp(-(x / .005) ** 2) * (y > 0); k = a * (.017 + .0060 * w + .0035 * wave - .008 * part); v2 = v + n * k[:, None]; keep = (a[i.reshape(-1, 3)] > .02).any(1); F.add(mat, H.out(v2) + F.up, i.reshape(-1, 3)[keep])
    P = Pile(); r = np.random.default_rng(seed); c = A(0, ey[1] + .012, ey[2] - .205)
    for m in range(9 if knot else 0): t = np.linspace(0, 2.2 * PI, 34); b = m * .7; q = np.stack([.040 * np.sin(t + b) * (1 - .05 * t), .036 * np.cos(t + b) * (1 - .05 * t), .012 * np.cos(t * .5 + m) - .005 * m * .5], -1) + c; P.tube(H.out(q) + F.up, .014, 8)
    for s in (-1, 1):  # two locks that fall on the shoulders
        for m in range(2): t = np.linspace(0, 1, 24); q = np.stack([s * (.066 + .010 * m + .016 * t + .006 * np.sin(t * 22 + m)), ey[1] - .035 - .165 * t, ey[2] - .115 + .065 * t ** .8 + .006 * np.cos(t * 22 + m) + .012 * m], -1); q = H.keep(q, .012); P.tube(H.out(q) + F.up, .0115 * (1 - .55 * t), 8)
    F.pile(mat, P)
    if crown:
        P = Pile(); t = np.linspace(-2.2, 2.2, 61); q = np.stack([.088 * np.sin(t), ey[1] + .062 - .020 * np.abs(t) / 2.2, ey[2] - .085 + .108 * np.cos(t)], -1); q = H.keep(q, .026); P.tube(H.out(q) + F.up, .0055, 7)
        for j in range(13): b = (j - 6) / 6 * 1.15; hgt = .050 - .022 * abs(b); m = np.interp(b, t, np.arange(61)); p0 = np.array([np.interp(m, np.arange(61), q[:, d]) for d in range(3)]); tt = np.linspace(0, 1, 7)[:, None]; P.tube(H.out(p0 + tt * A(.12 * math.sin(b) * hgt, hgt, .1 * hgt)) + F.up, .0095 * np.sin(PI * np.clip(tt[:, 0] * .85 + .15, 0, 1)) ** .7, 7)
        F.pile(crown, P)
    return H
def veil(F, mat, H, seed=5, NP=150, NT=120, low=.55, amp=.018):
    """A veil from the crown of the head over the shoulders down the back."""
    from scipy.spatial import cKDTree
    rng = np.random.default_rng(seed); ey = (H.eye['l'] + H.eye['r']) / 2; top = H.out(A(0, ey[1] + .11, ey[2] - .06)) + F.up; ph = np.linspace(-1, 1, NP); pts = np.r_[F.v[np.unique(F.q)][::2]] ; nn = F.n[np.unique(F.q)][::2]; T = cKDTree(pts); P = np.zeros((NT, NP, 3)); a = ph * 2.05 + PI
    hc = H.out(A(0, ey[1] + .02, ey[2] - .08)) + F.up; t0 = np.linspace(0, 1, 30)
    for j in range(NP):
        d = A(math.sin(a[j]), 0, math.cos(a[j])); R = .112 + .030 * abs(math.cos(a[j])); arc = np.stack([hc[0] + d[0] * R * np.sin(t0 * PI / 2), hc[1] + .135 * np.cos(t0 * PI / 2), hc[2] + d[2] * R * np.sin(t0 * PI / 2)], -1); yy = np.linspace(arc[-1, 1], low, NT - 30 + 1)[1:]; s = (arc[-1, 1] - yy); out = R + .125 * sst(.05, .22, s) * abs(math.sin(a[j])) ** 1.2 + .03 * s; fall = np.stack([hc[0] + d[0] * out, yy, hc[2] + d[2] * out - .03 * sst(.1, .3, s)], -1); P[:, j] = np.r_[arc, fall]
    f = folds(np.repeat(ph[None] * PI, NT, 0), np.linspace(0, 1, NT)[:, None], 13, rng, .2); g = np.r_[np.zeros(26), np.linspace(0, 1, NT - 26)][:, None]; C = A(*[hc[0], 0, hc[2]]); N = unit((P - C) * A(1, 0, 1)); P = P + N * (f * amp * g * 2.4)[..., None]
    for _ in range(3): d, i = T.query(P.reshape(-1, 3)); sd = ((P.reshape(-1, 3) - pts[i]) * nn[i]).sum(1); X = P.reshape(-1, 3); X += nn[i] * (np.clip(.016 - sd, 0, .05) * (d < .09))[:, None]; P = X.reshape(NT, NP, 3); P = P * .6 + .4 * gaussian_filter(P, (1, 1, 0), mode='nearest')
    grid(F, mat, P, False); grid(F, mat, P[:, ::-1] - N[:, ::-1] * .008, False); return F
def cuirass(F, mat='gold', strips='marble', hem=.20):
    """A bronze breastplate shaped like the chest under it, with leather strips below and on the shoulders."""
    from kit import Pile
    J = F.J; by = J['spine'][1] - .035; t = (F.w('hips', 'spine', 'chest') > .55) & (F.v[:, 1] > by) ; sh = J['armL'][1]; t &= F.v[:, 1] < sh + .055 - .0 * np.abs(F.v[:, 0]); neckhole = np.hypot(F.v[:, 0], (F.v[:, 2] - J['neck'][2])) < .082 ; t &= ~(neckhole & (F.v[:, 1] > sh + .0)); f = F.tri[t[F.tri].all(1)]; u, i = np.unique(f, return_inverse=True); F.add(mat, F.v[u] + F.n[u] * .014, i.reshape(-1, 3)); F.hide |= t & (F.v[:, 1] < sh - .03)
    F.drape(ylow=.3); k = np.linspace(-PI, PI, 97); 
    for dy, r in ((.0, .014), (.03, .007)): tube(F, mat, F.at(k, np.full(97, by + dy), .012), r, 8)
    P, G = Pile(), Pile(); n = 24
    for row, (L, off, m) in enumerate(((hem, .012, 24), (hem * .62, .024, 24))):
        for j in range(m):
            a = (j + .5 * row) / m * 2 * PI; w = .0235; tt = np.linspace(0, 1, 7); y = by - .005 - L * tt; c = F.at(np.full(7, a), y, off + .018 * tt); s = A(math.cos(a), 0, -math.sin(a)); o_ = A(math.sin(a), 0, math.cos(a)); V = np.concatenate([c - s * w + o_ * 0, c - s * w * .8 + o_ * .006, c + s * w * .8 + o_ * .006, c + s * w]); P.add(V, [[g * 7 + q + 1, g * 7 + q, (g + 1) * 7 + q, (g + 1) * 7 + q + 1] for g in range(3) for q in range(6)]); G.ball(c[-1] + o_ * .006 + A(0, .012, 0), (.014, .014, .010), 6)
    F.pile(strips, P); F.pile(mat, G)
    for s in 'LR':  # strips over the upper arm
        a, e = J['arm' + s], J['fore' + s]; d = unit(e - a); u0 = unit(np.cross(d, A(0, 0, 1))); w0 = np.cross(d, u0); V = F.v[F.w('arm' + s) > .5]; P = Pile(); G = Pile()
        for j in range(11):
            b = j / 11 * 2 * PI; o_ = np.cos(b) * u0 + np.sin(b) * w0; s_ = np.cross(d, o_); tt = np.linspace(.02, .13, 5); c = a + np.outer(tt, d) + np.outer(.066 + .05 * tt, o_); w = .018; VV = np.concatenate([c - s_ * w, c - s_ * w * .7 + o_ * .005, c + s_ * w * .7 + o_ * .005, c + s_ * w]); P.add(VV, [[g * 5 + q + 1, g * 5 + q, (g + 1) * 5 + q, (g + 1) * 5 + q + 1] for g in range(3) for q in range(4)] + [[g * 5 + q, g * 5 + q + 1, (g + 1) * 5 + q + 1, (g + 1) * 5 + q] for g in range(3) for q in range(4)])
        F.pile(strips, P); ca = a + d * .012; tube(F, mat, [ca + (np.cos(b) * u0 + np.sin(b) * w0) * .068 for b in np.linspace(0, 2 * PI, 33)], .010, 7)
    return F
def greaves(F, mat='gold'):
    for s in 'LR':
        a, e = F.J['shin' + s], F.J['foot' + s]; d = e - a; t = ((F.v - a) @ d) / (d @ d); m = (F.w('shin' + s, 'thigh' + s) > .6) & (t > -.13) & (t < .86); f = F.tri[m[F.tri].all(1)]; u, i = np.unique(f, return_inverse=True); F.add(mat, F.v[u] + F.n[u] * .008, i.reshape(-1, 3))
def helmet(F, mat='gold', crest='crimson', open_=True, H=None):
    """A Corinthian helmet with a horsehair crest; open_: pushed up from the face by leaving the eyes and mouth free."""
    from kit import Pile
    H = H or head_of(F); ey = (H.eye['l'] + H.eye['r']) / 2; mo = ey[1] - .070; f = F.tri[np.isin(F.tri, H.skin).all(1)]; c = A(0, ey[1] + .015, ey[2] - .085); n1, n2 = 72, 46; az = np.linspace(-PI, PI, n1, endpoint=False); el = np.linspace(PI / 2 - .02, -1.24, n2); E, Z = np.meshgrid(el, az, indexing='ij'); R = A(.103, .135, .124); D = np.stack([np.cos(E) * np.sin(Z), np.sin(E), np.cos(E) * np.cos(Z)], -1); P = c + D * R; 
    low = np.clip(-(D[..., 1]), 0, 1); P += np.stack([D[..., 0] * .010 * low, 0 * low, np.where(D[..., 2] < 0, D[..., 2] * .05 * low ** 1.5, D[..., 2] * .020 * low)], -1); x, y = P[..., 0], P[..., 1] - ey[1]; front = D[..., 2] > 0
    eye = ((np.abs(x) - .034) / .024) ** 2 + ((y - .000 - .12 * (np.abs(x) - .034)) / .0165) ** 2 < 1; slot = (np.abs(x) < .013 + .18 * np.clip(-y - .05, 0, 1)) & (y < -.030); ear = (np.hypot(P[..., 2] - (c[2] - .0), y + .03) < .0); hole = front & (eye | slot); nose = front & (np.abs(x) < .010) & (y < .01) & (y > -.045); hole &= ~nose; i = np.arange(n1 * n2).reshape(n2, n1); j = np.roll(i, -1, 1); q = np.stack([i[:-1], i[1:], j[1:], j[:-1]], -1).reshape(-1, 4); q = q[~hole.ravel()[q].any(1)]; P[nose, 2] += .014; P = P.reshape(-1, 3); F.add(mat, H.out(P) + F.up, q); F.add(mat, H.out(c + (P - c) * .955) + F.up, q[:, ::-1])
    e = Pile(); 
    for s in (-1, 1): a = np.linspace(0, 2 * PI, 25); e.tube(H.out(np.stack([s * (.034 + .026 * np.cos(a)), ey[1] + .0185 * np.sin(a) + .12 * .026 * np.cos(a), c[2] + .121 * np.sqrt(np.clip(1 - ((.034 + .026 * np.cos(a)) / .103) ** 2, 0, 1)) + .004], -1)) + F.up, .0035, 6)
    k = np.linspace(-1.25, 1.25, 31); e.tube(H.out(np.stack([.105 * np.sin(k), ey[1] + .034 + .020 * np.cos(k * 2), c[2] + .125 * np.cos(k)], -1)) + F.up, .0045, 6); F.pile(mat, e)
    t = np.linspace(.95, -2.3, 46); h = .070 * np.sin(PI * np.clip((t + 2.3) / 3.25 * .86 + .12, 0, 1)) ** .5 + .012; ridge = np.stack([0 * t, c[1] + .137 * np.cos(t), c[2] + .127 * np.sin(t)], -1); u = np.stack([0 * t, np.cos(t), np.sin(t)], -1); tail = np.clip(-t - 1.2, 0, 2)[:, None] * A(0, -.055, -.02); w = .0135 * (1 + .25 * np.sin(np.arange(46) * 2.1)); b = ridge + u * .010; tp = b + u * h[:, None] + tail; md = (b + tp) / 2 + 0 * u; V = np.concatenate([np.concatenate([b + [s * .009, 0, 0], md + np.c_[s * w, 0 * w, 0 * w], tp + np.c_[s * w * .7, 0 * w, 0 * w]]) for s in (1, -1)] ); m = 46; Fa = []
    for g in range(2): Fa += [[g * m + q, g * m + q + 1, (g + 1) * m + q + 1, (g + 1) * m + q] for q in range(m - 1)]; Fa += [[3 * m + g * m + q + 1, 3 * m + g * m + q, 3 * m + (g + 1) * m + q, 3 * m + (g + 1) * m + q + 1] for q in range(m - 1)]
    Fa += [[2 * m + q, 2 * m + q + 1, 5 * m + q + 1, 5 * m + q] for q in range(m - 1)] + [[0, m, 4 * m, 3 * m], [m, 2 * m, 5 * m, 4 * m], [m - 1, 4 * m - 1, 5 * m - 1, 2 * m - 1], [2 * m - 1, 5 * m - 1, 6 * m - 1, 3 * m - 1]]; F.add(crest, H.out(V) + F.up, Fa); g = Pile(); g.tube(H.out(ridge + u * .008) + F.up, .011, 7); F.pile(mat, g); return H
def chlamys(F, mat, low=.45, seed=7, n=9, amp=.03, trim='gold', wind=0.):
    """A cloak fastened on the shoulders that falls behind."""
    rng = np.random.default_rng(seed); J = F.J; sh = J['armL'][1] + .05; NT, NP = 90, 130; u = np.linspace(-1, 1, NP); t = np.linspace(0, 1, NT)[:, None]; Y = sh - .01 - t * (sh - low) - .035 * (1 - np.abs(u)) * (1 - t); half = .195 + .11 * t ** .8; X = u * half * (1 + .0 * t); back = np.interp(Y, F.ys, [np.nanmin(np.where(np.abs(F.ph) > 2.6, -F.B[j], 0)) + F.c[j, 1] for j in range(len(F.ys))]); ab = np.minimum.accumulate(back, 0); Zz = ab - .035 - .05 * t + .135 * np.abs(u) ** 2.4 * (1 - .5 * t) + .05 * np.exp(-t * 14); f = folds(np.repeat(u[None] * PI, NT, 0), t, n, rng, .3); P = np.stack([X + wind * t ** 2, Y, Zz - f * amp * (.3 + .9 * t) - wind * .25 * t ** 2], -1); grid(F, mat, P[:, ::-1], False); grid(F, mat, P + A(0, 0, .010), False)
    if trim: grid(F, trim, P[-5:-2][:, ::-1] + A(0, 0, -.003), False)
    for s in (-1, 1): from kit import Pile; p = Pile(); p.ball(A(s * .150, sh + .005, J['armL'][2] + .055), (.024, .024, .014), 12); F.pile('gold', p)
def aspis(F, c, normal, r=.36, mat='gold', face='lapis', up_=(0, 1, 0)):
    """A round shield with a sun."""
    from kit import Pile; n = unit(A(*normal)); u = unit(A(*up_) - n * (A(*up_) @ n)); R = np.stack([np.cross(u, n), u, n], 1); g, b = Pile(), Pile(); m = 48; a = np.linspace(0, 2 * PI, m, endpoint=False)
    def disc(o, pr): o.add((np.concatenate([np.stack([x * r * np.cos(a), x * r * np.sin(a), np.full(m, z * r)], -1) for x, z in pr])) @ R.T + A(*c), [[j * m + i, j * m + (i + 1) % m, (j + 1) * m + (i + 1) % m, (j + 1) * m + i] for j in range(len(pr) - 1) for i in range(m)] + [[(len(pr) - 1) * m + i for i in range(m)]])
    disc(g, [(.80, -.06), (1, -.02), (1.02, .02), (.98, .07), (.86, .07), (.83, .05)]); disc(b, [(.85, .05), (.6, .15), (.3, .20), (.02, .215)]); disc(g, [(.02, -.02), (.8, -.06)][::-1]); g2 = Pile(); g2.ball((0, 0, .215 * r), (r * .17, r * .17, r * .08), 14)
    for i in range(16): k = i * PI / 8; L = .70 if i % 2 == 0 else .52; t = np.linspace(.18, L, 6); g2.tube(np.stack([t * r * np.sin(k), t * r * np.cos(k), r * (.235 - .22 * t ** 1.6)], -1), r * .055 * (1 - ((t - .18) / (L - .18)) ** 1.2) + .002, 6)
    g.moved(g2, c, R); F.pile(mat, g); F.pile(face, b)
def staff(F, side, length, mat='gold', tip='spear', r=.0125, foot=None):
    from kit import Pile; c, d, _ = F.b.handle(side); c = c + F.up; d = unit(d); d = d if d[1] > 0 else -d; lo = c - d * ((c[1] - .01) / d[1]) if foot is None else c - d * foot; hi = lo + d * length; P = Pile(); P.tube([lo, lo + (hi - lo) * .5, hi], r, 9); R = human.rotation(A(0, 1, 0), d); q = Pile()
    if tip == 'spear': s = np.linspace(0, 1, 9); w = .034 * np.sin(PI * np.clip(s * .86 + .14, 0, 1)) ** 1.1; q.add(np.concatenate([np.c_[w, s * .24, 0 * s], np.c_[0 * s, s * .24, .009 * (1 - s) + .001], np.c_[-w, s * .24, 0 * s], np.c_[0 * s, s * .24, -.009 * (1 - s) - .001]]), [[((g + 1) % 4) * 9 + i, g * 9 + i, g * 9 + i + 1, ((g + 1) % 4) * 9 + i + 1] for g in range(4) for i in range(8)]); q.ball((0, -.01, 0), (.020, .03, .020), 8)
    elif tip == 'orb': q.ball((0, .03, 0), .034, 14); q.ball((0, .075, 0), .016, 10); q.ball((0, -.02, 0), (.028, .010, .028), 10)
    P.moved(q, hi, R); F.pile(mat, P); return c, d
def sandals(F, mat='gold'): pass
def save(F, name, budget):
    """Gathers each material into one mesh, thins it out to the budget (triangles per material) and writes it."""
    import bpy; o = {}
    def thin(V, T, b, voxel=None):
        me = bpy.data.meshes.new('x'); t = trimesh.Trimesh(V, T, process=True); V, T = t.vertices, t.faces; me.from_pydata(V.tolist(), [], T.tolist()); ob = bpy.data.objects.new('x', me); bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob
        if voxel: d = ob.modifiers.new('r', 'REMESH'); d.mode = 'VOXEL'; d.voxel_size = voxel; bpy.ops.object.modifier_apply(modifier='r'); ob.data.calc_loop_triangles(); n = len(ob.data.loop_triangles)
        else: n = len(T)
        d = ob.modifiers.new('d', 'DECIMATE'); d.ratio = min(1, b / n); bpy.ops.object.modifier_apply(modifier='d'); me = ob.data; me.calc_loop_triangles(); V = np.array([x.co for x in me.vertices]); T = np.array([x.vertices for x in me.loop_triangles]); bpy.data.objects.remove(ob); return V, T
    for m, L in F.parts.items():
        k = 0; V, T = [], []
        for v, f in L: V.append(v); T.append(f + k); k += len(v)
        V, T = np.concatenate(V), np.concatenate(T); n0 = len(T); b = budget.get(m, budget.get('*', 1e9))
        if n0 > b: V, T = thin(V, T, b, .0032 if m.endswith('hair') else None)
        print(name, m, n0, '->', len(T)); m = m.split('.')[0]
        if m + '_v' in o: T = T + len(o[m + '_v']); V = np.r_[o[m + '_v'], V]; T = np.r_[o[m + '_f'], T]
        o[m + '_v'], o[m + '_f'] = V.astype(np.float32), T.astype(np.int32)
    np.savez_compressed(OUT + name + '.npz', **o)
# ---- who they are
STAND = dict(chest=pose.rz(-6) @ pose.ry(4), spine=pose.rz(5), hips=pose.rz(-4), neck=pose.ry(6), head=pose.ry(8) @ pose.rx(3), thighL=((.17, -1., .34), 14), shinL=((.07, -1., -.30), 0), thighR=((-.05, -1., .02), 0), shinR=((.02, -1., -.02), 0), footL=pose.rx(8))
def mirrored(h):
    o = {}
    for k, x in h.items():
        K = k[:-1] + {'L': 'R', 'R': 'L'}[k[-1]] if k[-1] in 'LR' else k; f = lambda d: (-d[0], d[1], d[2]); M = np.diag([-1., 1, 1]); o[K] = (M @ x @ M) if isinstance(x, np.ndarray) and x.shape == (3, 3) else (f(x[0]), -x[1]) if isinstance(x[0], tuple) else f(x)
    return o
def warrior():
    F = Fig('hero', dict(STAND, armR=((-.52, -.60, .30), 0), foreR=((-.30, .55, .62), 0), gripR=(-.03, 1., .03), armL=((.40, -1., .08), 0), foreL=((.22, -.80, .55), 0), gripL=(.1, .15, 1.), size=dict(handL=1.1, handR=1.1)), dict(l=FIST, r=FIST)); chiton(F, 'marble', hem=.62, n=24, seed=2, belt=None, trim=None, upper=False, amp=.018); cuirass(F, hem=.19); greaves(F); H = helmet(F); chlamys(F, 'marble', .32); staff(F, 'R', 2.25); c = F.J['handL']; aspis(F, c + A(.10, -.06, .06), (.72, .05, .70), .36); skin(F); save(F, 'warrior', dict(marble=7000, gold=6000, crimson=300, lapis=300)); return F
def lady():
    F = Fig('lady', dict(mirrored(STAND), armL=((.34, -.92, .12), 0), foreL=((.10, .22, .95), 0), gripL=(-.9, .25, .1), armR=((-.26, -1., .10), 0), foreR=((-.05, -.88, .32), 0)), dict(l=EASY, r=EASY)); chiton(F, 'marble', hem=.035, n=25, seed=4, free=-1, over=.24, amp=.024, top=(.085, .07)); H = ladyhair(F); skin(F)
    from kit import Pile; p = Pile(); c = F.b.handle('L')[0] + F.up + A(0, .030, .012); p.lathe([(.022, -.012), (.028, 0), (.012, .014), (.05, .03), (.085, .055), (.095, .075), (.090, .075), (.05, .045), (.005, .035)], c, 28); F.pile('gold', p); save(F, 'lady', dict(marble=10000, gold=2600)); return F
def queen():
    F = Fig('lady', dict(STAND, armR=((-.30, -.86, .28), 0), foreR=((.42, .55, .70), 0), gripR=(-.1, .95, .2), armL=((.30, -1., .05), 0), foreL=((.02, -.55, .80), 0)), dict(l=EASY, r=EASY)); chiton(F, 'marble', hem=.035, n=27, seed=9, free=1, amp=.022, top=(.085, .07)); himation(F, 'marble', seed=8, low=.34); H = ladyhair(F, knot=False); veil(F, 'marble', H); skin(F); save(F, 'queen', dict(marble=10500, gold=2400)); return F
def elder():
    F = Fig('elder', dict(STAND, armR=((-.50, -.72, .22), 0), foreR=((-.20, .50, .62), 0), gripR=(-.02, 1., .0), armL=((.28, -1., .06), 0), foreL=((-.06, -.10, .95), 0), gripL=(.1, .9, .3)), dict(l=FIST, r=FIST)); chiton(F, 'marble', hem=.06, n=24, seed=6, free=1, amp=.020, top=(.10, .08)); himation(F, 'marble', seed=3, low=.20); bearded(F); staff(F, 'R', 1.95, tip='orb'); skin(F)
    from kit import Pile; p = Pile(); c, d, _ = F.b.handle('L'); c = c + F.up; d = unit(d); p.tube([c - d * .14, c + d * .14], .021, 12); [p.tube([c + d * s * .135, c + d * s * .15], .027, 12) for s in (-1, 1)]; F.pile('gold', p); save(F, 'elder', {'marble': 8500, 'marble.hair': 3500, 'gold': 1800}); return F
# ---- beasts
def rcone(P, a, b, ra, rb):
    a, b = A(*a), A(*b); d = b - a; t = np.clip(((P - a) @ d) / (d @ d), 0, 1); return np.linalg.norm(P - a - t[..., None] * d, axis=-1) - (ra + (rb - ra) * t)
def egg(P, c, r, R=None): q = P - A(*c); q = q @ R if R is not None else q; r = A(*r); k0 = np.linalg.norm(q / r, axis=-1); k1 = np.linalg.norm(q / r ** 2, axis=-1); return k0 * (k0 - 1) / np.maximum(k1, 1e-9)
def su(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25
def solid(f, lo, hi, step):
    from skimage.measure import marching_cubes
    g = [np.arange(l, h, step) for l, h in zip(lo, hi)]; P = np.stack(np.meshgrid(*g, indexing='ij'), -1); D = f(P); v, t, _, _ = marching_cubes(D, 0., spacing=(step,) * 3); return v + A(*lo), t[:, ::-1]
def part_of(name, pick, trans=None):
    q = trimesh.load(f'{os.path.dirname(os.path.abspath(__file__))}/models/{name}/{name}.gltf').to_geometry(); q.merge_vertices(merge_tex=True, merge_norm=True); c = q.split(only_watertight=False); return [x for x in c if pick(x)], c
class Heap:
    def __init__(o): o.parts = {}
    add, pile = Fig.add, Fig.pile
def lionbody(P):
    X = P * A(1, 1, 1); M = X.copy(); M[..., 0] = np.abs(M[..., 0]); d = rcone(X, (0, .34, -.40), (0, .62, -.16), .225, .205); d = su(d, rcone(X, (0, .62, -.16), (0, .90, .10), .205, .275), .12); d = su(d, rcone(X, (0, .92, .08), (0, 1.16, .17), .25, .20), .15)
    d = su(d, egg(M, (.16, .80, .14), (.125, .25, .17)), .07); leg = rcone(M, (.175, .66, .14), (.172, .42, .13), .110, .082); leg = su(leg, rcone(M, (.172, .42, .13), (.168, .13, .20), .078, .060), .05); paw = egg(M, (.17, .062, .275), (.088, .062, .125)); leg = su(leg, paw, .06)
    for i in range(4): leg = su(leg, egg(M, (.112 + .039 * i, .045, .375 - .012 * abs(i - 1.5)), (.0225, .042, .050)), .012)
    d = su(d, leg, .07); R = np.stack([A(1, 0, 0), human.unit(A(0, .55, .85)), human.unit(A(0, .85, -.55))], 1); th = egg(M, (.235, .30, -.22), (.125, .31, .23), R); th = su(th, rcone(M, (.255, .40, -.02), (.27, .10, -.36), .105, .065), .08); foot = rcone(M, (.285, .065, -.36), (.29, .055, .02), .065, .058); foot = su(foot, egg(M, (.29, .058, .08), (.080, .058, .115)), .05)
    for i in range(4): foot = su(foot, egg(M, (.238 + .035 * i, .042, .175 - .012 * abs(i - 1.5)), (.0205, .038, .046)), .012)
    th = su(th, foot, .05); d = su(d, th, .035); w = .5 + .5 * np.sin((P[..., 1] * .8 - P[..., 2] * .6) * 62); rib = np.exp(-((P[..., 1] - .62) / .14) ** 2 - ((P[..., 2] + .10) / .13) ** 2); d = d - .006 * w * rib
    t = np.linspace(0, 1, 14); tail = np.stack([.12 + .34 * np.sin(t * 2.2), .07 + .03 * np.sin(t * 9), -.66 + .62 * t ** 1.3], -1); 
    for i in range(13): d = su(d, rcone(P, tail[i], tail[i + 1], .038 + .03 * (i > 10) * (i - 10) / 2, .038 + .03 * (i > 9) * (i - 9) / 2), .03)
    return d
def lion():
    F = Heap(); v, t = solid(lionbody, (-.45, -.03, -.78), (.55, 1.42, .50), .0125); F.add('marble', v, t); c, allc = part_of('lion_head', lambda x: x.bounds[1][1] > .15); print([(len(x.faces), x.bounds.round(3).tolist()) for x in allc])
    h = max(c, key=lambda x: len(x.faces)); hv = h.vertices.copy(); lo, hi = hv.min(0), hv.max(0); k = .98 / (hi[1] - lo[1]); hv = (hv - A((lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2)) * k; hv = hv @ pose.rx(6).T + A(0, .60, .24); F.add('marble.head', hv, h.faces); from kit import Pile; M = Pile(); rng = np.random.default_rng(2)
    for row, (r0, z0, L, m) in enumerate(((.36, .17, .34, 17), (.30, .06, .42, 15), (.19, -.02, .50, 10))):  # the mane runs on over neck and shoulders
        for i in range(m):
            a = (i - (m - 1) / 2) / (m - 1) * (4.2 - row * .5); d = A(math.sin(a), math.cos(a), 0); p0 = A(0, 1.10, z0) + d * r0 * A(.95, 1.02, 1); l = L * rng.uniform(.8, 1.2); t = np.linspace(0, 1, 11)[:, None]; w = A(d[0] * .10, -.62 - .25 * max(d[1], 0), -.55 * max(d[1], .15)); pts = p0 + t * l * (d * .28 * (1 - t) + w) + np.sin(t * 7 + rng.random() * 6) * .018 * A(math.cos(a), 0, .6)
            for _ in range(3): D = lionbody(pts); e = .01; G = np.stack([lionbody(pts + A(*(e * np.eye(3)[q]))) - D for q in range(3)], -1) / e; pts = pts + G * np.clip(.022 - D, -.05, .25)[:, None]
            M.tube(pts, .050 * np.clip(np.sin(PI * (t[:, 0] * .80 + .18)), .02, 1) ** .8 * rng.uniform(.85, 1.2), 8, flat=.8)
    F.pile('marble.mane', M); save(F, 'lion', {'marble': 4000, 'marble.head': 6000, 'marble.mane': 3500}); return F
def horses():
    """The rearing horse, in four carriages of head and body; facing z."""
    c, _ = part_of('horse_statue_01', lambda x: len(x.faces) > 5000); h = c[0]; v = h.vertices.copy(); lo = v.min(0); v = v - A(0, lo[1], 0); v = v * (1.72 / v[:, 1].max()); v = np.stack([v[:, 2] * 1., v[:, 1], -v[:, 0]], -1); hoof = v[v[:, 1] < .05]; v -= A(hoof[:, 0].mean(), 0, 0); f = h.faces; print('horse', v.min(0), v.max(0), 'hoof', hoof.min(0), hoof.max(0))
    for n, (pitch, turn, neck, flip) in enumerate(((0, 0, 0, 1), (13, 6, -14, -1))):
        w = v.copy(); hip = A(0, .78, -.22); k = sst(.15, .78, w[:, 1] + .5 * np.clip(w[:, 2] + .2, -.2, .3))[:, None]; tail = sst(-.30, -.50, w[:, 2])[:, None]; k = k * (1 - tail * sst(.8, .4, w[:, 1])[:, None]); r = (w - hip) @ pose.rx(pitch).T + hip; w = w * (1 - k) + r * k; nk = A(0, 1.2, .1); q = sst(1.15, 1.45, v[:, 1])[:, None]; R = pose.ry(turn * 2) @ pose.rx(neck * .6); w = w * (1 - q) + ((w - nk) @ R.T + nk) * q; F = Heap(); w[:, 0] *= flip; F.add('gold', w, f[:, ::flip]); save(F, f'horse{n}', dict(gold=11000))
# ---- the battle of Greeks and Amazons: a run of figures in relief, 3.4 long and 1.15 high before it is scaled; x along the wall, z out of it
def fighter(who, how, hem, seed, helm, turn, shieldat=None, weapon='sword', hair=True, body=2000):
    from kit import Pile
    F = Fig(who, dict(dict(chest=pose.ry(0), head=pose.ry(0), size=dict(handL=1.15, handR=1.15, head=1.10)), **how), dict(l=FIST, r=FIST)); by = F.J['spine'][1]; chiton(F, 'gold', hem=by - hem, n=17, seed=seed, belt='gold', trim=None, amp=.034, flare=.25, tight=.5, NP=300, top=(.095, .08)); H = None
    if helm: H = helmet(F, 'gold', 'gold')
    elif F.woman: H = ladyhair(F, 'gold', None)
    c, d, k = F.b.handle('R'); c = c + F.up; d = unit(d); P = Pile()
    if weapon == 'sword': P.tube([c - d * .07, c + d * .05], .016, 7); P.tube([c + d * .05, c + d * .30, c + d * .56, c + d * .64], [.040, .045, .038, .004], 8, flat=.5); P.ball(c - d * .08, .024, 8)
    elif weapon == 'axe': P.tube([c - d * .25, c + d * .55], .022, 6); e = unit(np.cross(d, A(0, 0, 1))); [P.tube([c + d * .48, c + d * .48 + e * s * .10, c + d * .48 + e * s * .17], [.02, .05, .10], 8, flat=.25, side=(0, 0, 1)) for s in (-1, 1)]
    elif weapon == 'spear': P.tube([c - d * .8, c + d * .95], .021, 6); P.tube([c + d * .95, c + d * 1.02, c + d * 1.25], [.015, .045, .003], 6)
    F.pile('gold', P)
    if shieldat: cL = F.J['handL'] * .6 + F.J['foreL'] * .4; aspis(F, cL + A(*shieldat[0]), shieldat[0], shieldat[1], 'gold', 'gold')
    skin(F, 'gold'); V, T, k = [], [], 0; R = pose.ry(turn)
    for L in F.parts.values():
        for v, f in L: V.append(v @ R.T); T.append(f + k); k += len(v)
    return np.concatenate(V), np.concatenate(T)
def frieze():
    from kit import Pile
    lunge = dict(thighL=((.10, -.62, 1.), 0), shinL=((.0, -1., -.10), 0), thighR=((-.10, -1., -.55), 0), shinR=((-.04, -.85, -.75), 0), spine=pose.rx(8), chest=pose.rx(6))
    cut = dict(lunge, armR=((-.75, .62, -.30), 0), foreR=((.25, .9, -.35), 0), gripR=(.1, .45, -.9), armL=((.35, -.35, .9), 0), foreL=((-.55, .35, .75), 0))
    chop = dict(lunge, armR=((-.55, .85, .10), 0), foreR=((.45, .8, -.45), 0), gripR=(.15, .5, -.85), armL=((.60, .35, .5), 0), foreL=((-.2, .5, .8), 0))
    thrust = dict(lunge, armR=((-.80, .05, -.35), 0), foreR=((-.1, .55, .75), 0), gripR=(.05, -.15, 1.), armL=((.45, -.45, .8), 0), foreL=((-.6, .15, .75), 0))
    kneel = dict(thighL=((.15, -.15, 1.), 0), shinL=((.0, -1., -.05), 0), thighR=((-.10, -1., .05), 0), shinR=((-.0, -.10, -1.), 0), spine=pose.rx(-6), chest=pose.rx(-8), head=pose.rx(-12), armL=((.40, .30, .85), 0), foreL=((-.40, .60, .6), 0), armR=((-.5, -.75, -.6), 0), foreR=((-.1, -.2, 1.), 0), gripR=(0, .5, .9), footR=pose.rx(50))
    ride = dict(thighL=((.55, -.55, .75), 0), shinL=((.0, -1., -.35), 0), thighR=((-.55, -.55, .75), 0), shinR=((-.0, -1., -.35), 0), spine=pose.rx(4), armR=((-.6, .75, -.35), 0), foreR=((.1, .7, .6), 0), gripR=(.1, -.35, 1.), armL=((.3, -.7, .7), 0), foreL=((-.2, -.1, 1.), 0))
    f = [fighter('hero', cut, .36, 1, True, 62, ((.1, .05, .5), .33)), fighter('lady', chop, .38, 2, False, -58, None, 'axe'), fighter('hero', thrust, .36, 3, True, 58, ((.1, .05, .5), .33), 'spear'), fighter('hero', kneel, .30, 4, True, 65, ((.05, .25, .5), .33)), fighter('lady', ride, .20, 5, False, -72, None, 'spear'), fighter('lady', cut, .38, 6, False, -62, ((.1, .05, .5), .24))]
    hz = np.load(OUT + 'horse0.npz'); hv = hz['gold_v'].astype(float); ok = hv[:, 1] > .055; hf = hz['gold_f']; hf = hf[ok[hf].all(1)]; hv = hv - A(0, .05, 0); mir = lambda o: (o[0] * A(-1, 1, 1), o[1][:, ::-1]); horse = (hv @ pose.ry(-78).T * 1.05, hf)
    def unit_(name, who):
        F = Heap()
        for (v, t), x, y, s in who: v = v * s + A(x, y, 0); v[:, 2] = (v[:, 2] - np.median(v[:, 2])) * .42; v[:, 2] += .02 - np.quantile(v[:, 2], .2); keep = (v[:, 2] > -.05)[t].any(1); F.add('gold.%d' % len(F.parts), v, t[keep])
        save(F, name, {'*': 1900})
    unit_('battle0', [(f[0], -1.62, 0, 1), (f[1], -.72, 0, 1), (f[3], .22, 0, 1), (horse, 1.15, 0, 1), (f[4], 1.28, .42, .92)])
    unit_('battle1', [(mir(f[5]), -1.60, 0, 1), (mir(f[2]), -.55, 0, 1), (f[2], .45, 0, 1), (f[5], 1.42, 0, 1)])
def king():
    """Mausolus as he drives: both hands forward with the reins, a crown."""
    F = Fig('elder', dict(STAND, head=pose.ry(-4) @ pose.rx(2), armR=((-.24, -.80, .58), 0), foreR=((.14, .10, 1.), 0), gripR=(.75, .45, .1), armL=((.24, -.80, .58), 0), foreL=((-.14, .02, 1.), 0), gripL=(-.75, .45, .1)), dict(l=FIST, r=FIST)); chiton(F, 'marble', hem=.06, n=24, seed=6, free=1, amp=.020, top=(.10, .08)); himation(F, 'marble', seed=3, low=.20); H = bearded(F); skin(F)
    ey = (H.eye['l'] + H.eye['r']) / 2; t = np.linspace(0, 2 * PI, 61); q = H.keep(np.stack([.10 * np.sin(t), ey[1] + .058 - .012 * np.cos(t + PI), ey[2] - .078 + .122 * np.cos(t)], -1), .028); tube(F, 'gold', H.out(q) + F.up, .008, 7)
    for i in range(0, 60, 4): d = unit((q[i] - A(0, ey[1] + .058, ey[2] - .078)) * A(1, 0, 1)); h = .062 if abs(i - 30) > 26 or i == 0 else .045; tube(F, 'gold', H.out(np.array([q[i], q[i] + A(0, h * .5, 0) + d * .004, q[i] + A(0, h, 0) + d * .010])) + F.up, [.009, .012, .002], 6)
    print('hands', [np.round(F.b.handle(s)[0] + F.up, 3).tolist() for s in 'LR']); save(F, 'king', {'marble': 8000, 'marble.hair': 3500, 'gold': 1000}); return F
def small():
    """Lighter copies for the ring of columns and the edge of the roof."""
    for n, k in (('warrior', .46), ('lady', .46), ('queen', .44), ('elder', .44), ('lion', .30)):
        z = np.load(OUT + n + '.npz'); F = Heap(); [F.add(m[:-2], z[m].astype(float), z[m[:-2] + '_f']) for m in z.files if m.endswith('_v')]; save(F, n + 's', {m[:-2]: int(len(z[m]) * k) for m in z.files if m.endswith('_f')})
MAKE = dict(warrior=warrior, lady=lady, queen=queen, elder=elder, lion=lion, horses=horses, frieze=frieze, king=king, small=small)
def clay(names, out='out/halicarnassus-clay.png', turns=(0, .7), colours=True, h=560, size=1.8, each=1.05):
    from kit import start, light, stuff, mesh, place, camera, picture, GOLD, LAPIS, CRIMSON
    start(); light('day', exposure=.35, sky='qwantani_sunset_puresky'); M = dict(marble=stuff('clay', (.80, .74, .64), .45, hollow=.75, hollowsize=.10, dirt=(.35, .2, .1)), gold=GOLD(), lapis=LAPIS(), crimson=CRIMSON()); k = 0; n = len(names) * len(turns)
    for a in names:
        z = np.load(OUT + a + '.npz')
        for t in turns:
            for m in {x[:-2] for x in z.files}: o = mesh(a + m, z[m + '_v'], z[m + '_f'], M[m], angle=60); place(o, ((k - (n - 1) / 2) * each, 0, 0), t)
            k += 1
    d = 12; fov = 2 * math.degrees(math.atan(size * 1.16 / 2 / d)); camera((0, size * .6, d), (0, size * .53, 0), fov); picture(out, int(h * each * n / (size * 1.16)), h, 14)
if __name__ == '__main__':
    import bpy; bpy.ops.wm.read_factory_settings(use_empty=True); t = time.time()
    if sys.argv[1] == 'make':
        for n in sys.argv[2:]: MAKE[n](); print(n, round(time.time() - t, 1), 's', flush=True)
    else: clay(sys.argv[2:])
