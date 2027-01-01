"""Real people from the free MakeHuman body model (CC0, data/mpfb2 and data/faceunits01, shipped in the Python package `anny`).

  person(name) -> Person: v (n,3) the figure in the game's rest pose, metres, x = its left, y up, z front (joints of the game's Person.swift,
  unchanged); w (n,17) weights over rig.BONES; morphs {face unit: (n,3) offsets}; faces, uv and groups shared by all (see Base).
Who they are is written down in people.py. All heads are close to life size (HEAD times), so faces have normal human proportions."""
import os, re, gzip, json, functools, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); D = HERE + '/data/mpfb2/'; FU = HERE + '/data/faceunits01/targets/faceunits/'
BONES = ['hips', 'spine', 'chest', 'neck', 'head', 'armL', 'foreL', 'handL', 'armR', 'foreR', 'handR', 'thighL', 'shinL', 'footL', 'thighR', 'shinR', 'footR']
A = lambda *v: np.array(v, float)
RIG = dict(pelvis=A(0, .9, 0), spine=A(0, 1.01, 0), chest=A(0, 1.16, -.005), neck=A(0, 1.395, -.02), head=A(0, 1.475, -.002), shoulder=A(.194, 1.352, -.022), elbow=A(.354, 1.142, -.028), wrist=A(.494, .957, .01), hip=A(.098, .865, 0), knee=A(.116, .475, .012), ankle=A(.126, .082, -.025))
def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)

@functools.lru_cache(None)
def base():
    """The shared mesh: v (19158,3) in metres, quads (m,4), uv corners, group name per quad."""
    v, vt, q, t, g, cur = [], [], [], [], [], ''
    for l in open(D + '3dobjs/base.obj'):
        s = l.split()
        if not s: continue
        if s[0] == 'v': v.append([float(x) for x in s[1:4]])
        elif s[0] == 'vt': vt.append([float(x) for x in s[1:3]])
        elif s[0] == 'g': cur = s[1]
        elif s[0] == 'f':
            c = [x.split('/') for x in s[1:]]; c = c if len(c) == 4 else c + c[-1:]; q.append([int(x[0]) - 1 for x in c]); t.append([int(x[1]) - 1 for x in c]); g.append(cur)
    class B: pass
    b = B(); b.v = np.array(v) * .1; b.vt = np.array(vt); b.q = np.array(q); b.t = np.array(t); b.g = np.array(g); b.n = len(v)
    b.joint = {k[6:]: np.unique(b.q[b.g == k]) for k in set(g) if k.startswith('joint-')}
    b.part = lambda *names: np.nonzero(np.isin(b.g, names))[0]
    return b

@functools.lru_cache(None)
def target(name):
    """Offsets of one shape control, in metres. name: a path under targets/, or a face unit."""
    f = D + 'targets/' + name + '.target.gz'; o = np.zeros((base().n, 3)); f = f if os.path.exists(f) else FU + name + '.target'
    for l in (gzip.open(f, 'rt') if f.endswith('gz') else open(f)):
        s = l.split()
        if len(s) == 4 and s[0].isdigit(): o[int(s[0])] = [float(x) for x in s[1:]]
    return o * .1

def macro(age, muscle, weight, race, height=.5, ideal=0.):
    """age in years (25..90), muscle and weight 0..1 with .5 = average, race = dict of shares, height .5 = average."""
    k = np.clip((age - 25) / 65, 0, 1); ages = dict(young=1 - k, old=k); o = np.zeros((base().n, 3))
    three = lambda x, n: {'min' + n: max(0, 1 - 2 * x), 'average' + n: 1 - abs(2 * x - 1), 'max' + n: max(0, 2 * x - 1)}
    M, W = three(muscle, 'muscle'), three(weight, 'weight')
    for a, ka in ages.items():
        for r, kr in race.items():
            if ka * kr: o += ka * kr * target(f'macrodetails/{r}-male-{a}')
        for m, km in M.items():
            for w, kw in W.items():
                f = ka * km * kw
                if f:
                    o += f * target(f'macrodetails/universal-male-{a}-{m}-{w}')
                    if height != .5: o += f * abs(2 * height - 1) * target(f"macrodetails/height/male-{a}-{m}-{w}-{'max' if height > .5 else 'min'}height")
                    if ideal: o += f * abs(ideal) * target(f"macrodetails/proportions/male-{a}-{m}-{w}-{'ideal' if ideal > 0 else 'uncommon'}proportions")
    return o

@functools.lru_cache(None)
def mhweights():
    d = json.load(open(D + 'rigs/standard/weights.default.json'))['weights']; names = sorted(d); w = np.zeros((base().n, len(names)))
    for j, k in enumerate(names):
        a = np.array(d[k]); 
        if len(a): w[a[:, 0].astype(int), j] = a[:, 1]
    return names, w / np.maximum(w.sum(1, keepdims=True), 1e-9)

def owner(k):
    """Which of the game's bones a bone of the model belongs to; numbers share it out."""
    s = k[-1] if k[-2:] in ('.L', '.R') else ''
    for a, b in (('finger', 'hand'), ('metacarpal', 'hand'), ('wrist', 'hand'), ('lowerarm', 'fore'), ('upperarm', 'arm'), ('upperleg', 'thigh'), ('lowerleg', 'shin'), ('foot', 'foot'), ('toe', 'foot')):
        if k.startswith(a): return {b + s: 1.}
    if k.startswith('shoulder01'): return {'chest': .55, 'arm' + s: .45}
    if k.startswith('clavicle') or k.startswith('breast') or k in ('spine01', 'spine02'): return {'chest': 1.}
    if k == 'spine03': return {'chest': .35, 'spine': .65}
    if k == 'spine04': return {'spine': .8, 'hips': .2}
    if k in ('spine05', 'root') or k.startswith('pelvis'): return {'hips': 1.}
    if k == 'neck01': return {'neck': .7, 'chest': .3}
    if k == 'neck02': return {'neck': 1.}
    if k == 'neck03': return {'neck': .55, 'head': .45}
    return {'head': 1.}

@functools.lru_cache(None)
def gameweights():
    names, w = mhweights(); o = np.zeros((len(w), 17))
    for j, k in enumerate(names):
        for b, s in owner(k).items(): o[:, BONES.index(b)] += s * w[:, j]
    return o

def rotation(a, b, k=1.):
    """The shortest turn that takes direction a to b (k of the way)."""
    a, b = unit(a), unit(b); x = np.cross(a, b); s = np.linalg.norm(x); t = np.arctan2(s, a @ b) * k; x = x / max(s, 1e-12); K = np.array([[0, -x[2], x[1]], [x[2], 0, -x[0]], [-x[1], x[0], 0]]); return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K
def about(x, deg): x = unit(x); t = np.radians(deg); K = np.array([[0, -x[2], x[1]], [x[2], 0, -x[0]], [-x[1], x[0], 0]]); return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K

HEAD = 1.10  # heads a tenth over life size: still normal people, and their faces read from further away
CURL = {1: (8, 10, 12), 2: (16, 24, 14), 3: (20, 28, 16), 4: (24, 32, 18), 5: (28, 34, 18)}  # how far the fingers of a hanging hand are bent at each joint; 1 = thumb

def curl(v, how, side):
    """Fingers bent at their three joints: how = {finger: (degrees, degrees, degrees)}. 0: how far the thumb lies nearer to the fingers, in the plane of the palm, at the first two joints, and how far it is lifted off it."""
    b = base(); names, w = mhweights(); s = side; J = lambda k: v[b.joint[f'{s}-{k}']].mean(0); out = v.copy(); S = s.upper()
    across = unit(J('finger-2-1') - J('finger-5-1')); down = unit(J('finger-3-2') - J('hand')); palm = np.cross(across, down) * (-1 if s == 'l' else 1)
    for f, degs in how.items():
        if f == 0: continue
        R, t = np.eye(3), np.zeros(3)
        for i, deg in enumerate(degs, 1):
            o = J(f'finger-{f}-{i}'); d = J(f'finger-{f}-{min(i + 1, 4)}') - o; ax = np.cross(d, palm if f > 1 else unit(palm * .55 - across * .85)); r = about(ax, deg)
            if f == 1 and i < 3 and 0 in how: r = about(np.cross(d, down) @ palm * palm, how[0][i - 1]) @ (about(np.cross(d, palm), -how[0][2]) if i == 1 else np.eye(3)) @ r
            t = R @ (o - r @ o) + t; R = R @ r; k = f'finger{f}-{i}.{S}'
            if k in names: x = w[:, names.index(k)][:, None]; out += x * (v @ R.T + t - v)
    return out

class Person:
    def posed(o, how):
        v = o.flat
        for s in 'lr': v = curl(v, how, s)
        v, jac = fit(v, o.p.get('head', HEAD), o.p.get('girth', 1.)); return v + o.lift, jac

def fit(v, head=HEAD, girth=1.):
    """Moves a figure from the model's own stance and measures to the game's joints: every bone turned and stretched to its place, blended with the
    weights. The trunk goes from the hips to the shoulders; neck and skull follow on in their own proportions, so their real joints lie a little
    above the game's (which turn them all the same)."""
    b = base(); J = lambda k: v[b.joint[k]].mean(0); names, mw = mhweights(); g = gameweights(); R = RIG; m = lambda q: q * A(-1, 1, 1); up = lambda q: A(0, q[1], q[2])
    def bone(o, e, O, E, wide=None):
        """Takes o to O, the direction o->e to O->E, and stretches along it; wide = the scale across."""
        l, L = np.linalg.norm(e - o), np.linalg.norm(E - O); s = L / l; u = unit(e - o); wide = s if wide is None else wide
        M = rotation(e - o, E - O) @ (np.eye(3) * wide + np.outer(u, u) * (s - wide)); return M, O - M @ o
    H = R['hip'] * A(0, 1, 1); a = up((J('l-upper-leg') + J('r-upper-leg')) / 2); c = up((J('l-shoulder') + J('r-shoulder')) / 2); O = up(R['shoulder']); k = (O[1] - H[1]) / (c[1] - a[1])
    M = np.diag([girth * k, k, girth * k]); M[2, 1] = ((O - H)[2] - M[2, 2] * (c - a)[2]) / (c[1] - a[1]); trunk = (M, H - M @ a)
    hd = up(J('head')); N = up(J('neck')); Hd = trunk[0] @ hd + trunk[1]; Hd[2] = R['head'][2] - .004; Nk = trunk[0] @ N + trunk[1]; Mh = np.eye(3) * k * head; T = {'trunk': trunk, 'neck': bone(N, hd, Nk, Hd, k * girth ** .5 * (1 + head) / 2), 'head': (Mh, Hd - Mh @ hd)}
    for s, S, f in (('l', 'L', lambda q: q), ('r', 'R', m)):
        sho, elb, wri = J(s + '-shoulder'), J(s + '-elbow'), J(s + '-hand'); w = k * girth; fo = f(R['wrist'] - R['elbow'])
        T['arm' + S] = bone(sho, elb, f(R['shoulder']), f(R['elbow']), w); F1 = bone(elb, wri, f(R['elbow']), f(R['wrist']), w)
        # the hand: fingers along the forearm, palm towards the body, as the game expects it; the forearm turns with it, more and more towards the wrist
        fi = unit(J(s + '-finger-3-1') - wri); ac = J(s + '-finger-2-1') - J(s + '-finger-5-1'); ac = unit(ac - fi * (ac @ fi)); FI = unit(fo); PA = unit(f(A(-1, 0, 0)) - FI * (f(A(-1, 0, 0)) @ FI)); AC = np.cross(PA, FI); AC = AC if AC[2] > 0 else -AC
        fr = lambda x, y: np.stack([x, y, np.cross(x, y)], 1); Rh = fr(FI, AC) @ fr(fi, ac).T; T['hand' + S] = (Rh * w, f(R['wrist']) - Rh * w @ wri)
        tw = Rh @ rotation(FI, Rh @ rotation(FI, fi).T @ FI).T; r1 = rotation(wri - elb, fo) @ ac; r1 = unit(r1 - FI * (r1 @ FI)); ang = np.degrees(np.arctan2(np.cross(r1, AC) @ FI, r1 @ AC))
        for n, q in (('fore' + S, .22), ('fore2' + S, .72)): X = about(FI, ang * q); T[n] = (X @ F1[0], f(R['elbow']) - X @ F1[0] @ elb)
        hip, kn, an = J(s + '-upper-leg'), J(s + '-knee'), J(s + '-ankle'); T['thigh' + S] = bone(hip, kn, f(R['hip']), f(R['knee']), w); T['shin' + S] = bone(kn, an, f(R['knee']), f(R['ankle']), w)
        gr = v[b.joint['ground']].mean(0)[1]; q = R['ankle'][1] / (an[1] - gr); Mf = np.diag([w, q, w]); T['foot' + S] = (Mf, f(R['ankle']) - Mf @ an)
    out = np.zeros_like(v); jac = np.zeros((len(v), 3, 3))
    def add(n, x): M, t = T[n]; out[:] += x[:, None] * (v @ M.T + t); jac[:] += x[:, None, None] * M
    for j, n in enumerate(BONES):
        if n in ('hips', 'spine', 'chest'): add('trunk', g[:, j])
        elif n[:4] == 'fore': second = mw[:, names.index('lowerarm02.' + n[-1])]; add(n, g[:, j] - second); add('fore2' + n[-1], second)
        else: add(n, g[:, j])
    return out, jac

@functools.lru_cache(None)
def person(name):
    import people
    p = {**people.COMMON, **people.PEOPLE[name]}; b = base(); v = b.v + macro(p['age'], p['muscle'], p['weight'], p['race'], p['height'], p['ideal'])
    for k, x in p['shape'].items():
        for q in ([k.replace('*', 'l'), k.replace('*', 'r')] if '*' in k else [k]): v = v + x * target(q)
    import muscle; o = Person(); o.name, o.p = name, p; o.flat = v; o.lift = muscle.lift(name) if name in muscle.MEN else 0.  # muscles and bones under the skin
    o.v, o.jac = o.posed(CURL); o.w = gameweights(); return o

GRIP = {1: (26, 30, 34), 2: (62, 84, 44), 3: (66, 86, 46), 4: (68, 86, 46), 5: (70, 84, 44)}  # round a handle 3.4 cm thick
def grip(name):
    """Positions of the base mesh with both hands closed round a handle: a morph like the face units."""
    return person(name).posed(GRIP)[0]
def grip_frame(name, side):
    """(centre, axes as columns) of a round handle in the closed hand, side 'L' or 'R', rest space: along the handle, out on the thumb side; towards the knuckles; the third square to both."""
    v = grip(name); b = base(); s = side.lower(); J = lambda k: v[b.joint[f'{s}-finger-{k}']].mean(0); ring = [np.mean([J(f'{f}-{i}') for i in (1, 2, 3, 4)], 0) for f in (2, 3, 4, 5)]
    c = np.mean(ring, 0); h = unit(ring[0] - ring[3]); k = np.mean([J(f'{f}-1') for f in (2, 3, 4, 5)], 0) - c; k = unit(k - h * (k @ h)); return c, np.stack([h, k, np.cross(h, k)], 1)

def unitmorph(o, name):
    """A face unit as offsets on a finished person."""
    return np.einsum('nij,nj->ni', o.jac, target(name))

def subdivide(v, q, t=None, extra=()):
    """One step of Catmull-Clark on quads. t: uv corner indices are split alike. Returns v, q, and extras interpolated the same way."""
    raise NotImplementedError

def refine(q, n):
    """One Catmull-Clark step on quads over n points: sparse matrix new x old, and the new quads (corner, next edge, face, previous edge)."""
    from scipy.sparse import coo_matrix, csr_matrix, vstack, diags
    m = len(q); a, c = q.ravel(), np.roll(q, -1, 1).ravel(); key = np.minimum(a, c) * n + np.maximum(a, c); uk, first, inv, cnt = np.unique(key, return_index=True, return_inverse=True, return_counts=True); ne = len(uk); e0, e1 = uk // n, uk % n
    Fm = csr_matrix((np.full(4 * m, .25), (np.repeat(np.arange(m), 4), q.ravel())), (m, n)); fid = np.repeat(np.arange(m), 4)
    mid = csr_matrix((np.full(2 * ne, .5), (np.r_[np.arange(ne), np.arange(ne)], np.r_[e0, e1])), (ne, n)); EF = csr_matrix((np.ones(4 * m), (inv.ravel(), fid)), (ne, m)); bd = cnt < 2
    Em = diags(np.where(bd, 1., .5)) @ mid + diags(np.where(bd, 0., .5 / np.maximum(cnt, 1))) @ EF @ Fm
    VF = csr_matrix((np.ones(4 * m), (q.ravel(), fid)), (n, m)); val = np.asarray(VF.sum(1)).ravel(); VE = csr_matrix((np.ones(2 * ne), (np.r_[e0, e1], np.r_[np.arange(ne), np.arange(ne)])), (n, ne)); ve = np.asarray(VE.sum(1)).ravel()
    I = diags(np.ones(n)); k = np.maximum(val, 1); Vm = diags((k - 3) / k) @ I + diags(2 / k / np.maximum(ve, 1)) @ VE @ mid + diags(1 / k / k) @ VF @ Fm
    onb = np.zeros(n, bool); onb[e0[bd]] = onb[e1[bd]] = True; B = csr_matrix((np.ones(2 * bd.sum()), (np.r_[e0[bd], e1[bd]], np.r_[np.nonzero(bd)[0], np.nonzero(bd)[0]])), (n, ne)); Bm = diags(.75 * np.ones(n)) @ I + diags(.25 / np.maximum(np.asarray(B.sum(1)).ravel(), 1)) @ B @ mid * 1.0
    Bm = .5 * I + diags(.5 / np.maximum(np.asarray(B.sum(1)).ravel(), 1)) @ B @ mid; free = val == 0
    Vm = diags((~onb & ~free).astype(float)) @ Vm + diags((onb & ~free).astype(float)) @ Bm + diags(free.astype(float)) @ I
    E = inv.reshape(m, 4) + n; Fi = np.arange(m)[:, None] + n + ne; q2 = np.stack([np.c_[q[:, i], E[:, i], Fi[:, 0], E[:, (i - 1) % 4]] for i in range(4)], 1).reshape(-1, 4)
    return vstack([Vm, Em, Fm]).tocsr(), q2

def refine_uv(q, n):
    from scipy.sparse import csr_matrix, vstack, identity
    m = len(q); a, c = q.ravel(), np.roll(q, -1, 1).ravel(); key = np.minimum(a, c) * n + np.maximum(a, c); uk, inv = np.unique(key, return_inverse=True); ne = len(uk)
    mid = csr_matrix((np.full(2 * ne, .5), (np.r_[np.arange(ne), np.arange(ne)], np.r_[uk // n, uk % n])), (ne, n)); Fm = csr_matrix((np.full(4 * m, .25), (np.repeat(np.arange(m), 4), q.ravel())), (m, n))
    E = inv.reshape(m, 4) + n; Fi = np.arange(m) + n + ne; return vstack([identity(n), mid, Fm]).tocsr(), np.stack([np.c_[q[:, i], E[:, i], Fi, E[:, (i - 1) % 4]] for i in range(4)], 1).reshape(-1, 4)

# The head gets a texture of its own: its big island fills the sheet above v = .1, the inside of the mouth and the two eye sockets lie in the strip below.
HEADBOX = ((.6412, .1487, .9935, .8176), (.002, .104, .998, .998))
SMALL = {'mouth': ((.7576, .0119, .9237, .1364), (.01, .005, .13, .095)), 'socketR': ((.0118, .5474, .0768, .6329), (.15, .005, .22, .095)), 'socketL': ((.0861, .5474, .1512, .6329), (.24, .005, .31, .095))}
@functools.lru_cache(None)
def islands():
    """Per quad of the skin: 'head', 'mouth', 'socketL', 'socketR' or 'body'."""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    b = base(); t = b.t[b.part('body')]; n = len(b.vt); r = t.ravel(); _, l = connected_components(coo_matrix((np.ones(len(r)), (r, np.roll(t, -1, 1).ravel())), (n, n)), directed=False); L = l[t[:, 0]]; o = np.full(len(t), 'body', object)
    for c in np.unique(L):
        k = b.vt[t[L == c]].reshape(-1, 2).min(0)
        for m, (box, _) in {'head': HEADBOX, **SMALL}.items():
            if abs(k - box[:2]).max() < .002: o[L == c] = m
    return o
PARTS = dict(head=('body',), body=('body',), eyeL=('helper-l-eye',), eyeR=('helper-r-eye',), teeth=('helper-upper-teeth', 'helper-lower-teeth'), tongue=('helper-tongue',), lashes=('helper-l-eyelashes-1', 'helper-l-eyelashes-2', 'helper-r-eyelashes-1', 'helper-r-eyelashes-2'))

@functools.lru_cache(None)
def topology(part, level=1):
    """What all five share for one part: src (sparse, its vertices from the base's), f (triangles), uv (0..1 on the part's own texture, v up), pos (index of the
    vertex in space: vertices along a uv seam share it), quads."""
    b = base(); i = b.part(*PARTS[part]); q, t = b.q[i], b.t[i]; vt = b.vt.copy(); 
    from scipy.sparse import identity
    # refined as a whole, so that head and body stay joined, then cut
    lab = np.arange(len(q)); Sv, St = identity(b.n).tocsr(), identity(len(vt)).tocsr()
    for _ in range(level):
        M, q = refine(q, Sv.shape[0]); Sv = M @ Sv; M, t = refine_uv(t, St.shape[0]); St = M @ St; lab = np.repeat(lab, 4)
    isl = islands()[lab] if part in ('head', 'body') else np.full(len(q), part, object); keep = (isl != 'body') if part == 'head' else (isl == part)
    q, t, isl = q[keep], t[keep], isl[keep]; pair = q.astype(np.int64).ravel() * St.shape[0] + t.ravel(); u, inv = np.unique(pair, return_inverse=True); pos, ti = u // St.shape[0], u % St.shape[0]; qq = inv.reshape(-1, 4); uv = St[ti] @ vt
    if part == 'head':
        for k, (A0, A1) in {'head': HEADBOX, **SMALL}.items(): j = np.unique(qq[isl == k]); A0, A1 = np.array(A0), np.array(A1); uv[j] = A1[:2] + (uv[j] - A0[:2]) / (A0[2:] - A0[:2]) * (A1[2:] - A1[:2])
    class T: pass
    o = T(); o.island = isl; o.src = Sv[pos]; o.uv = uv; o.pos = pos; o.quads = qq; o.f = np.r_[qq[:, [0, 1, 2]], qq[:, [0, 2, 3]]]; ok = (o.f[:, 0] != o.f[:, 1]) & (o.f[:, 1] != o.f[:, 2]) & (o.f[:, 0] != o.f[:, 2]); o.f = o.f[ok]; o.whole = (Sv, q, level); return o

@functools.lru_cache(None)
def _whole(level):
    """The complete skin (head and body in one) for normals without a seam at the neck."""
    from scipy.sparse import identity
    b = base(); q = b.q[b.part('body')]; S = identity(b.n).tocsr()
    for _ in range(level): M, q = refine(q, S.shape[0]); S = M @ S
    return S, q
def vnormals(v, q):
    d = np.cross(v[q[:, 2]] - v[q[:, 0]], v[q[:, 3]] - v[q[:, 1]]); n = np.zeros_like(v)
    for i in range(4): np.add.at(n, q[:, i], d)
    return unit(n)

class Surface: pass
def surface(name, part, level=1, v=None):
    """One part of a person, ready to draw: v, n, uv, f, w (n,17), pos, src. v: other positions of the base mesh, to see an expression."""
    o = person(name); T = topology(part, level); bv = o.v if v is None else v; s = Surface(); s.part = part; s.src, s.uv, s.f, s.pos, s.quads = T.src, T.uv, T.f, T.pos, T.quads; s.v = T.src @ bv
    if part in ('head', 'body'): S, q = _whole(level); s.n = vnormals(S @ bv, q)[T.pos]
    else:
        u, inv = np.unique(T.pos, return_inverse=True); vv = np.zeros((len(u), 3)); vv[inv] = s.v; s.n = vnormals(vv, inv[T.quads])[inv]
    w = T.src @ o.w; i = np.argsort(-w, 1)[:, 4:]; np.put_along_axis(w, i, 0, 1); s.w = w / w.sum(1, keepdims=True); return s
def with_units(name, units):
    """Positions of the base mesh with face units on it: {unit: 0..1}."""
    o = person(name); v = o.v.copy()
    for k, x in units.items(): v += x * unitmorph(o, k)
    return v
def morph(name, part, unit_, level=1):
    """Offsets of one face unit for surface(name, part, level).v; and of its normals."""
    a, c = surface(name, part, level), surface(name, part, level, with_units(name, {unit_: 1.})); return c.v - a.v, c.n - a.n

# ---- the same people as distance fields, for making clothes that fit ----
@functools.lru_cache(None)
def field(name, what):
    """Signed distance to the skin on a grid (what = 'body': below the chin, with the neck; 'head': head and neck; 'all'), kept in cache/. Returns (lowest corner, step, values)."""
    import hashlib, people; H = .004; key = hashlib.md5((open(HERE + '/human.py').read().split('# ---- the same people')[0] + repr({**people.COMMON, **people.PEOPLE[name]})).encode()).hexdigest()[:10]; f = f'{HERE}/cache/{name}-{what}-{key}.npz'
    if os.path.exists(f): d = np.load(f); return d['lo'], H, d['a']
    from scipy.spatial import cKDTree
    S, q = _whole(2); v = S @ person(name).v; n = vnormals(v, q); c = v[q].mean(1); u = np.unique(q); cn = unit(n[q].mean(1)); v, n = np.r_[v[u], c], np.r_[n[u], cn]
    if what == 'head': i = v[:, 1] > 1.36; i &= abs(v[:, 0]) < .13
    elif what == 'body': i = v[:, 1] < 1.50
    else: i = np.ones(len(v), bool)
    v, n = v[i], n[i]; lo, hi = v.min(0) - .06, v.max(0) + .06; K = 4; T = cKDTree(v); m = np.ceil((hi - lo) / (K * H)).astype(int) + 1; W = int(os.environ.get('SCULPT_WORKERS', '4'))
    def signed(X, k):
        d, j = T.query(X, k=k, workers=W); d, j = d.reshape(len(X), k), j.reshape(len(X), k); side = np.einsum('nki,nki->nk', X[:, None] - v[j], n[j]); w = 1 / (d + 1e-4) ** 2; flat = (side * w).sum(1) / w.sum(1); return np.where(d[:, 0] < .006, flat, np.sign(flat) * d[:, 0])
    from scipy.ndimage import zoom  # everywhere on a coarse grid, then finer and finer only near the skin
    ax = [o + np.arange(k) * K * H for o, k in zip(lo, m)]; a = signed(np.stack(np.meshgrid(*ax, indexing='ij'), -1).reshape(-1, 3), 1).reshape(m)
    for h, near, k in ((2 * H, .045, 1), (H, .013, 3)):
        shape = tuple(2 * (t - 1) + 1 for t in a.shape); a = zoom(a, [s / t for s, t in zip(shape, a.shape)], order=1).astype(np.float32).ravel(); I = np.nonzero(np.abs(a) < near)[0]; X = np.stack(np.unravel_index(I, shape), 1) * h + lo; a[I] = signed(X, k); a = a.reshape(shape)
    a = a.reshape(shape); os.makedirs(HERE + '/cache', exist_ok=True); np.savez(f, lo=lo, a=a); return lo, H, a
def distance(name, what, x, y, z):
    """Signed distance in metres at points, negative inside; outside the grid a safe lower bound."""
    lo, h, a = field(name, what); q = [(c - o) / h for c, o in zip((x, y, z), lo)]; out = 0; idx = []
    for c, m in zip(q, a.shape): k = np.clip(c, 0, m - 1.001); out = out + (np.asarray(c) - k) ** 2; idx.append(k)
    i, j, k = (c.astype(np.int64) for c in idx); u, v, w = (c - c0 for c, c0 in zip(idx, (i, j, k))); g = lambda p, q, r: a[i + p, j + q, k + r]
    d = ((g(0, 0, 0) * (1 - u) + g(1, 0, 0) * u) * (1 - v) + (g(0, 1, 0) * (1 - u) + g(1, 1, 0) * u) * v) * (1 - w) + ((g(0, 0, 1) * (1 - u) + g(1, 0, 1) * u) * (1 - v) + (g(0, 1, 1) * (1 - u) + g(1, 1, 1) * u) * v) * w
    return (d + np.sqrt(out) * h * .8).astype(np.float32)
