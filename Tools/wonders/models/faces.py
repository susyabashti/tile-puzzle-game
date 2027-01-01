"""Skin and eyes of the five men.

  python faces.py paint NAME [head|body] [--size 2048]   tex/NAME-head-*.png and tex/NAME-body-*.png (see BRIEF.md)
  python faces.py eye NAME                               tex/eye-NAME.png: 512 px, the front of the eyeball seen from straight ahead (x = the man's left on the right), the picture is as wide as the ball (ball()); iris radius R_IRIS
  python faces.py show NAME out.npz [--units '{"eyeSquintLeft": .4}'] [--wrinkle]   the bare man with textures, eyes and teeth, for render.py
  eyes(name, v=None, look=(0, 0))                        per side (L, then R) five sdf.Mesh: iris, white, cornea, wet line, caruncle; v = other positions of the base mesh, look = degrees (left, up)

All patterns are written on the average head and body (hair.average(), the same map the hair uses) and carried over by the shared mesh, so they follow every face.
Everything is computed from places in 3D, never from uv, so there are no seams. Heights are in metres."""
import sys, os, functools, json, numpy as np, numba as nb
import human; from human import unit
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); F = np.float32
A = lambda *v: np.array(v, float)

# ---- who has what skin. tone: sRGB; blood, melanin: how strong the red and brown zones are; age: wrinkles; dust: limestone on legs, feet and hands ----
SKIN = dict(
    pharaoh=dict(tone=(.570, .428, .328), blood=.75, mel=.55, age=.20, spots=.12, pores=.65, vein=.45, dust=0., cut=.55, oil=.9, lip=(.500, .318, .262), palm=(.66, .512, .415), beard=.16),
    hauler=dict(tone=(.478, .354, .276), blood=1., mel=1., age=.46, spots=.55, pores=1.1, vein=.9, dust=1., cut=.55, oil=1., lip=(.455, .285, .245), palm=(.62, .475, .385), beard=.20),
    mason=dict(tone=(.500, .378, .300), blood=.95, mel=1.15, age=1., spots=1., pores=1.05, vein=1.2, dust=1., cut=1.0, oil=.55, lip=(.470, .315, .275), palm=(.62, .485, .395), beard=.20),
    joker=dict(tone=(.530, .394, .305), blood=.95, mel=.7, age=.06, spots=.35, pores=.75, vein=.6, dust=.7, cut=.7, oil=1.05, lip=(.515, .322, .272), palm=(.67, .515, .42), beard=.08),
    nubian=dict(tone=(.258, .187, .150), blood=.45, mel=.8, age=.14, spots=.15, pores=.8, vein=.9, dust=.7, cut=.95, oil=1.25, lip=(.272, .180, .158), palm=(.50, .375, .31), beard=.14))
SEED = dict(pharaoh=1, hauler=2, mason=3, joker=4, nubian=5)

# ---- noise, fast ----
@nb.njit(inline='always')
def _h(i, j, k, s):
    h = np.uint32((i * 374761393) & 0xffffffff) ^ np.uint32((j * 668265263) & 0xffffffff) ^ np.uint32((k * 2147483647) & 0xffffffff) ^ np.uint32((s * 1274126177) & 0xffffffff)
    h = np.uint32(h ^ (h >> np.uint32(15))); h = np.uint32((np.uint64(h) * np.uint64(2246822519)) & np.uint64(0xffffffff)); h = np.uint32(h ^ (h >> np.uint32(13))); h = np.uint32((np.uint64(h) * np.uint64(3266489917)) & np.uint64(0xffffffff)); return np.uint32(h ^ (h >> np.uint32(16)))
@nb.njit(parallel=True, fastmath=True, cache=True)
def _noise(q, s):
    n = len(q); o = np.empty(n, np.float32)
    for a in nb.prange(n):
        x, y, z = q[a, 0], q[a, 1], q[a, 2]; i, j, k = int(np.floor(x)), int(np.floor(y)), int(np.floor(z)); u, v, w = x - i, y - j, z - k; u, v, w = u * u * (3 - 2 * u), v * v * (3 - 2 * v), w * w * (3 - 2 * w); r = 0.
        for d in range(8):
            e, f, g = d & 1, (d >> 1) & 1, d >> 2; r += _h(i + e, j + f, k + g, s) / 4294967295. * (u if e else 1 - u) * (v if f else 1 - v) * (w if g else 1 - w)
        o[a] = r * 2 - 1
    return o
@nb.njit(parallel=True, fastmath=True, cache=True)
def _cells(q, s):
    n = len(q); o = np.empty((n, 3), np.float32)
    for a in nb.prange(n):
        x, y, z = q[a, 0], q[a, 1], q[a, 2]; i, j, k = int(np.floor(x)), int(np.floor(y)), int(np.floor(z)); d1 = d2 = 9.; who = 0.
        for e in range(-1, 2):
            for f in range(-1, 2):
                for g in range(-1, 2):
                    h = _h(i + e, j + f, k + g, s); c0 = i + e + (h & 1023) / 1023.; c1 = j + f + ((h >> 10) & 1023) / 1023.; c2 = k + g + ((h >> 20) & 1023) / 1023.; d = (x - c0) ** 2 + (y - c1) ** 2 + (z - c2) ** 2
                    if d < d1: d2 = d1; d1 = d; who = _h(i + e, j + f, k + g, s + 77) / 4294967295.
                    elif d < d2: d2 = d
        o[a, 0], o[a, 1], o[a, 2] = np.sqrt(d1), np.sqrt(d2), who
    return o
def noise(c, size, seed=0, stretch=None): q = np.asarray(c, np.float64) / size * (1 if stretch is None else np.asarray(stretch, float)) + 131.7; return _noise(q, seed)
def fbm(c, size, n=3, seed=0, stretch=None): return sum(noise(c, size / 2 ** i, seed + 13 * i, stretch) * .5 ** i for i in range(n)) / sum(.5 ** i for i in range(n))
def cells(c, size, seed=0, stretch=None): q = np.asarray(c, np.float64) / size * (1 if stretch is None else np.asarray(stretch, float)) + 131.7; o = _cells(q, seed); return o[:, 0], o[:, 1], o[:, 2]
def sst(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return (t * t * (3 - 2 * t)).astype(F)
def near(c, at, r): return np.exp(-((np.asarray(c) - A(*at)) ** 2).sum(-1) / r ** 2).astype(F)
def near2(c, at, r): m = np.asarray(c).copy(); m[:, 0] = np.abs(m[:, 0]); return near(m, at, r)

# ---- the sheet: which triangle and where in it, for every texel ----
@nb.njit(cache=True)
def _fill(uv, f, S):
    who = np.full((S, S), -1, np.int32); ba = np.zeros((S, S, 2), np.float32)
    for t in range(len(f)):
        a, b, c = f[t]; ax, ay, bx, by, cx, cy = uv[a, 0] * S - .5, (1 - uv[a, 1]) * S - .5, uv[b, 0] * S - .5, (1 - uv[b, 1]) * S - .5, uv[c, 0] * S - .5, (1 - uv[c, 1]) * S - .5; D = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
        if abs(D) < 1e-12: continue
        for y in range(max(int(np.floor(min(ay, by, cy))), 0), min(int(np.ceil(max(ay, by, cy))), S - 1) + 1):
            for x in range(max(int(np.floor(min(ax, bx, cx))), 0), min(int(np.ceil(max(ax, bx, cx))), S - 1) + 1):
                v = ((x - ax) * (cy - ay) - (cx - ax) * (y - ay)) / D; w = ((bx - ax) * (y - ay) - (x - ax) * (by - ay)) / D
                if v >= -1e-4 and w >= -1e-4 and v + w <= 1.0001: who[y, x] = t; ba[y, x, 0], ba[y, x, 1] = v, w
    return who, ba
@functools.lru_cache(None)
def sheet(part, S):
    T = human.topology(part, 2); who, ba = _fill(T.uv, T.f.astype(np.int64), S); i = np.nonzero(who.ravel() >= 0)[0]; t = T.f[who.ravel()[i]]; b = ba.reshape(-1, 2)[i]; return i, t, np.c_[1 - b.sum(1), b].astype(F)
def spread(part, S, x):
    """Values per level 2 vertex carried to the texels."""
    _, t, b = sheet(part, S); return np.einsum('nk,nk...->n...', b, np.asarray(x, F)[t])
def picture(part, S, x):
    """Texel values as a picture, with the islands grown outwards without end."""
    from scipy.ndimage import distance_transform_edt
    i = sheet(part, S)[0]; x = np.asarray(x, F); o = np.zeros((S * S, x.shape[1] if x.ndim > 1 else 1), F); o[i] = x.reshape(len(x), -1); m = np.ones(S * S, bool); m[i] = False; j = distance_transform_edt(m.reshape(S, S), return_distances=False, return_indices=True); return o.reshape(S, S, -1)[j[0], j[1]]
@functools.lru_cache(None)
def olduv(part, S):
    """Where each texel lies on the model's own uv sheet, for its masks."""
    T = human.topology(part, 2); uv = T.uv.copy()
    if part == 'head':
        for k, (A0, A1) in {'head': human.HEADBOX, **human.SMALL}.items(): j = np.unique(T.quads[T.island == k]); A0, A1 = np.array(A0), np.array(A1); uv[j] = A0[:2] + (uv[j] - A1[:2]) / (A1[2:] - A1[:2]) * (A0[2:] - A0[:2])
    return spread(part, S, uv)
def mask(name, part, S, soft=1.2):
    from PIL import Image; from scipy.ndimage import map_coordinates, gaussian_filter
    a = np.asarray(Image.open(f'{human.D}textures/mpfb_{name}.jpg').convert('L'), F) / 255; a = gaussian_filter(a, soft); u = olduv(part, S); return map_coordinates(a, [(1 - u[:, 1]) * 2048 - .5, u[:, 0] * 2048 - .5], order=1).astype(F)
def relief(part, S, p, n, h):
    """Normals of a surface p, n (per texel) raised by h."""
    i = sheet(part, S)[0]; ok = np.zeros(S * S, bool); ok[i] = True; P = np.zeros((S * S, 4), np.float64); P[i, :3] = p; P[i, 3] = h; ok = ok.reshape(S, S); P = P.reshape(S, S, 4)
    def diff(ax):
        f, b = np.roll(P, -1, ax), np.roll(P, 1, ax); of, ob = np.roll(ok, -1, ax) & ok, np.roll(ok, 1, ax) & ok; return (np.where(of[..., None], f - P, 0) + np.where(ob[..., None], P - b, 0)) / np.maximum(of.astype(int) + ob, 1)[..., None]
    U, V = diff(1).reshape(-1, 4)[i], diff(0).reshape(-1, 4)[i]; N = n.astype(np.float64); a, b = np.cross(V[:, :3], N), np.cross(N, U[:, :3]); D = (U[:, :3] * a).sum(1); D = np.where(np.abs(D) < 1e-14, 1e9, D); g = (U[:, 3:] * a + V[:, 3:] * b) / D[:, None]
    l = np.linalg.norm(g, axis=1, keepdims=True); g *= np.tanh(l / 1.2) * 1.2 / np.maximum(l, 1e-9); return unit(N - g)

# ---- what a man's shape gives: occlusion, thin places, muscles ----
def shape(name):
    """Per vertex of the whole level 2 skin: positions, normals, ao, thin, bulge (metres the surface stands out over its smoothed self); kept in cache/."""
    import hashlib, people; from scipy.sparse import csr_matrix, diags
    import muscle; key = hashlib.md5((repr({**people.COMMON, **people.PEOPLE[name], 'under': muscle.MEN.get(name)}) + '6').encode() + open(muscle.__file__, 'rb').read()).hexdigest()[:10]; fn = f'{HERE}/cache/shape-{name}-{key}.npz'; S, q = human._whole(2); v = S @ human.person(name).v; n = human.vnormals(v, q)
    if os.path.exists(fn): d = np.load(fn); return v, n, d['ao'], d['thin'], d['bulge']
    import trimesh; from trimesh.ray.ray_pyembree import RayMeshIntersector
    m = len(v); e = np.r_[q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 3]], q[:, [3, 0]]]; W = csr_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (m, m)); W.data[:] = 1; W = diags(1 / np.maximum(np.asarray(W.sum(1)).ravel(), 1)) @ W
    s = v.copy()
    for _ in range(60): s = W @ s
    u = np.unique(q); bulge = np.zeros(m, F); bulge[u] = ((v - s) * n).sum(1)[u]
    ey = [human.surface(name, k, 1) for k in ('eyeL', 'eyeR')]; V, Q = [v], [np.r_[q[:, :3], q[:, [0, 2, 3]]]]; o = m
    for k in ey: V.append(k.v); Q.append(k.f + o); o += len(k.v)
    R = RayMeshIntersector(trimesh.Trimesh(np.concatenate(V), np.concatenate(Q), process=False)); rng = np.random.default_rng(0); ao = np.zeros(m, F); K = 40; O = v[u] + n[u] * 4e-4
    for _ in range(K):
        d = unit(n[u] + unit(rng.normal(size=(len(u), 3))) * .98); loc, ri, _t = R.intersects_location(O, d, multiple_hits=False); D = np.full(len(u), 9.); D[ri] = np.linalg.norm(loc - O[ri], axis=1); ao[u] += np.clip(D / .10, 0, 1) ** .5 / K
    th = np.zeros(m, F)
    for _ in range(6):
        d = unit(-n[u] + unit(rng.normal(size=(len(u), 3))) * .5); O2 = v[u] - n[u] * 3e-4; loc, ri, _t = R.intersects_location(O2, d, multiple_hits=False); D = np.full(len(u), 9.); D[ri] = np.linalg.norm(loc - O2[ri], axis=1); th[u] += np.exp(-D / .011) / 6
    for _ in range(2): ao = (ao + W @ ao) / 2; th = (th + W @ th) / 2
    np.savez(fn, ao=ao.astype(F), thin=th.astype(F), bulge=bulge); return v, n, ao, th, bulge

class T: pass
def texels(name, part, S):
    """Everything the painters need, per texel."""
    import hair
    v, n, ao, th, bu = shape(name); pos = human.topology(part, 2).pos; g = lambda x: spread(part, S, x[pos]); t = T(); t.name, t.part, t.S, t.k = name, part, S, SKIN[name]; t.p, t.n, t.ao, t.thin, t.bulge = g(v), unit(g(n)).astype(F), g(ao), g(th), g(bu); t.c = g(human._whole(2)[0] @ hair.average()); t.w = g(human._whole(2)[0] @ human.gameweights()); t.seed = SEED[name] * 100; t.h = np.zeros(len(t.p), F)
    if part == 'body':  # muscles and bones: all of it, what the body's own points could not follow, and where it is hollow (1) or stands out (-1)
        import muscle; H = muscle.height(name); own = human._whole(2)[0] @ H[:human.base().n]; t.under, t.rest, t.hollow = g(H.astype(F)), g((H - own).astype(F)), g(np.clip((muscle.soften(H, 9.) - muscle.soften(H, 2.5)) / .0010, -1, 1).astype(F))
    return t

# ---- lines drawn on the average head, in a flat map: s = way round the face (m), y = height ----
ZC, RC = 0., .102
def chart(c): return np.stack([np.arctan2(c[..., 0], c[..., 2] - ZC) * RC, c[..., 1]], -1)
def curve(pts, step=.0003):
    import sdf
    q = np.asarray(pts, float); q = np.c_[q, np.ones(len(q))] if q.shape[1] == 2 else q; r = sdf.spline(q, 24 * len(q)); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(r[:, :2], axis=0), axis=1))]; k = np.linspace(0, l[-1], max(int(l[-1] / step), 4)); return np.stack([np.interp(k, l, r[:, i]) for i in range(3)], 1)
def creases(uv, lines, reach=.007):
    """Skin folded along lines [(points (s, y[, strength]), depth, half width)]: heights. A groove with softly raised banks."""
    h = np.zeros(len(uv), F); lines = [(curve(p), d, w) for p, d, w in lines]
    if not lines: return h
    lo, hi = np.min([l[0][:, :2].min(0) for l in lines], 0) - reach, np.max([l[0][:, :2].max(0) for l in lines], 0) + reach; i = np.nonzero(((uv > lo) & (uv < hi)).all(1))[0]
    for q, d, w in lines:
        a = i[((uv[i] > q[:, :2].min(0) - 4 * w) & (uv[i] < q[:, :2].max(0) + 4 * w)).all(1)]
        if not len(a): continue
        D, j = cKDTree(q[:, :2]).query(uv[a], distance_upper_bound=4 * w); ok = np.isfinite(D); a, D, j = a[ok], D[ok], j[ok]; t = j / len(q); x = D / w; h[a] += (-np.exp(-x * x) + .34 * np.exp(-((x - 1.9) / .9) ** 2)) * d * q[j, 2] * np.clip(np.minimum(t, 1 - t) * 5, 0, 1) ** .7
    return h

def mirrored(f, rng, wob=.0009):
    """The lines f() gives for the left, on both sides, each side a little different."""
    o = []
    for s in (1, -1):
        for p, d, w in f(): p = np.array(p, float); p[:, :2] += rng.normal(size=(len(p), 2)) * wob; p[:, 0] *= s; o.append((p, d * rng.uniform(.75, 1.2), w * rng.uniform(.85, 1.15)))
    return o
def wrinkles(name, uv):
    k = SKIN[name]; a = k['age']; rng = np.random.default_rng(SEED[name] + 40); o = []; mm = .001
    for i, y in enumerate((1.6545, 1.6645, 1.6745, 1.6835)):  # forehead
        if a > .1 + .1 * abs(i - 1.2):
            for s0 in (0,) if rng.random() < .6 else (-.004, .006):
                x = np.linspace(-.044, .044, 9) * rng.uniform(.8, 1.05) + s0; o.append((np.c_[x, y + .0022 * np.cos(x / .016) + rng.normal(size=9) * .0015 - .004 * (x / .044) ** 2, 1.35 * rng.random(9) ** 1.3], a * .30 * mm, 1.65 * mm))
    for s in (-1, 1): o.append(([(s * .0085, 1.624), (s * .0078, 1.632), (s * .0095, 1.642), (s * .0105, 1.648)], (.03 + .32 * a) * mm * rng.uniform(.7, 1.2), 1.6 * mm))  # frown
    def face():
        L = []
        for g, l in ((40, .013), (20, .017), (2, .019), (-16, .018), (-34, .014)):  # crow's feet
            r = np.radians(g + rng.normal() * 4); q = np.array([.0525, 1.6062 + g * 5e-5]); d = np.array([np.cos(r), np.sin(r)]); L.append(([q + d * l * t + [0, -.004 * t * t] for t in (0, .35, .7, 1)], (.05 + .36 * a) * mm, .8 * mm))
        L.append(([(.0235, 1.5985), (.030, 1.5945), (.039, 1.5930), (.048, 1.5960), (.054, 1.5990)], (.07 + .30 * a) * mm, 1.0 * mm)); L.append(([(.0225, 1.5945), (.028, 1.5885), (.036, 1.5845), (.044, 1.5845)], (.05 + .30 * a) * mm, 1.5 * mm))
        if a > .3: L.append(([(.027, 1.5975), (.035, 1.5965), (.046, 1.5990)], .22 * a * mm, .7 * mm)); L.append(([(.030, 1.5905), (.039, 1.5890), (.050, 1.5925), (.057, 1.5960)], .24 * a * mm, .8 * mm))
        L.append(([(.0170, 1.5720), (.0215, 1.5640), (.0275, 1.5530), (.0325, 1.5420), (.0345, 1.5330)], (.05 + .62 * a) * mm, 1.9 * mm))  # nose to mouth
        L.append(([(.0275, 1.5265), (.0305, 1.5190), (.0315, 1.5100), (.0305, 1.5030)], (.04 + .42 * a) * mm, 1.4 * mm))
        if a > .4:
            for s0, y0, s1, y1 in ((.041, 1.553, .047, 1.520), (.049, 1.560, .057, 1.522), (.056, 1.572, .066, 1.538), (.060, 1.597, .070, 1.580)): L.append(([(s0, y0), ((s0 + s1) / 2 + .001, (y0 + y1) / 2), (s1, y1)], .19 * a * mm, 1.4 * mm))
            for i in range(6): L.append(([(.003 + .0042 * i, 1.5385 - .0004 * i), (.0034 + .0045 * i, 1.5440 - .0004 * i)], .16 * a * mm, .55 * mm))  # over the lip
        L.append(([(.0225, 1.6120), (.029, 1.6165), (.038, 1.6172), (.047, 1.6135), (.0515, 1.6095)], .13 * mm, .55 * mm)); return L
    return o + mirrored(face, rng)

def grain(c, size, seed, stretch=None):
    """Fine criss-cross lines: the borders of small cells, 0..1."""
    a, b, _ = cells(c, size, seed, stretch); return np.exp(-((b - a) / .16) ** 2).astype(F)

def tinted(c, red=0., brown=0., pale=0.):
    """Skin colour with more blood, more melanin, or paler and yellower."""
    r, m, p = (np.asarray(x, F)[..., None] if np.ndim(x) else x for x in (red, brown, pale)); return c * (1 + r * A(.055, -.13, -.13)) * (1 - m * A(.20, .27, .32)) * (1 + p * A(.05, .055, .02))
def lay(c, over, a): return c + (np.asarray(over, F) - c) * np.asarray(a, F)[..., None]

def head(name, S=2048):
    t = texels(name, 'head', S); k, c, sd = t.k, t.c, t.seed; uv = chart(c); ax = np.abs(c[:, 0]); x, y, z = c.T; a = k['age']; lips, ears, lids, mouth = (mask(m, 'head', S) for m in ('lips', 'ears', 'eyelids', 'inside-mouth')); isl = human.topology('head', 2); who = np.zeros(len(isl.uv), F); who[np.unique(isl.quads[isl.island == 'mouth'])] = 1; who[np.unique(isl.quads[(isl.island == 'socketL') | (isl.island == 'socketR')])] = 2; who = spread('head', S, who); inmouth, sock = (who > .5) & (who < 1.5), who > 1.5
    nose = np.clip(near(c, (0, 1.563, .136), .017) * 1.3 + near2(c, (.014, 1.5655, .121), .011), 0, 1); bridge = near(c, (0, 1.585, .126), .016); cheek = near2(c, (.047, 1.572, .096), .023); chin = near(c, (0, 1.500, .118), .018); brow = sst(1.640, 1.665, y) * sst(.02, .07, z); under = near2(c, (.037, 1.5925, .103), .0105); eye = near2(c, (.037, 1.607, .10), .016)
    kb = sst(.026, .003, cKDTree(collar()).query(c)[0]); big, mid, fine = fbm(c, .045, 3, sd), fbm(c, .012, 3, sd + 1), fbm(c, .0032, 2, sd + 2); q = tuple(fbm(c, e, m_, sd + i) for i, (e, m_) in enumerate(((.085, 3), (.022, 3), (.0055, 2))))  # towards the neck everything becomes what body() paints there
    big, mid, fine = (g + (o - g) * kb for g, o in zip((big, mid, fine), q))
    # colour
    col = np.tile(np.array(k['tone'], F), (len(c), 1)); B, M = k['blood'], k['mel']
    red = B * (.26 * nose + .24 * cheek * (.7 + .5 * mid) + .40 * ears + .15 * chin + .26 * mid + .22 * big + .14 * fine); brown = M * (.30 * big + .20 * mid + .10 * fine) + .20 * brow * M * (.6 + .4 * noise(c, .02, sd + 5)) + .60 * under * (.6 + .4 * a) + .42 * eye * lids
    red = red + (B * (.22 * mid + .20 * big) - red) * kb; brown = brown + (M * (.24 * big + .16 * mid + .07 * fine) - brown) * kb
    pale = .55 * brow * (1 - .5 * M) + .55 * bridge - .25 * sst(1.545, 1.50, y) * (1 - kb); col = tinted(col, red - .30 * under, brown, pale)
    BE = near2(c, (.03, 1.505, .10), .034); beardzone = np.clip(BE * 1.3 + near(c, (0, 1.545, .125), .020) + near2(c, (.062, 1.525, .045), .030), 0, 1) * (1 - lips); col = lay(col, col.mean(-1, keepdims=True) * A(.80, .86, .88), beardzone * k['beard'] * (1 - kb))
    vess = np.exp(-(np.abs(fbm(c + .002 * np.stack([mid, big, fine], 1), .0042, 2, sd + 7)) / .035) ** 2) * (cheek * .6 + nose) * sst(-.1, .4, noise(c, .010, sd + 8)); col = tinted(col, vess * (.35 + .5 * a) * B)
    # spots: many small faint ones, a few darker, one or two moles
    f1, _, r1 = cells(c, .0062, sd + 11); fr = sst(.26, .10, f1 + .06 * fine) * (r1 > .52) * (cheek + .6 * nose + .7 * brow + .25) * (.35 + .65 * r1); col = tinted(col, 0, np.clip(fr, 0, 1) * k['spots'] * .75)
    f2, _, r2 = cells(c, .021, sd + 12); sun = sst(.34, .06, f2 + .22 * mid + .10 * fine) * (r2 > .60) * (.4 + r2 * .6); col = tinted(col, 0, sun * max(a - .25, 0) * .85)
    rng = np.random.default_rng(SEED[name] + 7); C = cKDTree(c)
    for _ in range(dict(pharaoh=1, hauler=3, mason=4, joker=3, nubian=2)[name]):
        s = rng.choice([-1, 1]); g = np.radians(rng.uniform(15, 75)); at = np.array([s * .1 * np.sin(g), rng.uniform(1.52, 1.67), .1 * np.cos(g)]); at = c[C.query(at)[1]]; d = np.linalg.norm(c - at, axis=1) / rng.uniform(.0008, .0015); m = sst(1.25, .75, d + .25 * fine) * (lips < .1); col = lay(col, col * A(.42, .36, .34), m * .85); t.h += m * .00025
    # lips
    line = noise(np.c_[uv[:, 0], y * .16, 0 * y], .00105, sd + 20) * .6 + noise(np.c_[uv[:, 0], y * .22, 0 * y], .0021, sd + 21) * .4; lp = np.clip(lips * (1 + .20 * fine) - .06, 0, 1) ** .85; low = sst(1.5315, 1.5265, y); L = np.array(k['lip'], F) * (1 + .12 * line[:, None] + .08 * mid[:, None]) * (1 + low * .10)[:, None]
    col = lay(col, L, lp * .88); edge = lips * (1 - lips) * 4; col = tinted(col, 0, 0, edge * .8 * (1 - lp)); t.h += lp * (.000085 * line + .00003 * fine)
    # lids: thin, darker, a rosy wet rim where they meet the eye
    col = tinted(col, .35 * lids * eye * B, .22 * lids * eye); rim = np.clip(1 - rimdist(name, c) / .0011, 0, 1); col = lay(col, np.array(k['tone'], F) * A(.98, .70, .64), rim * .36); ins = sock; col[ins] = np.array(k['tone'], F) * A(.92, .56, .50); col[inmouth] = (.42, .17, .15); col = lay(col, (.50, .22, .19), mouth * .6 * (1 - lp) * (lips < .5) * 0)
    # relief: folds, pores, fine lines, unevenness
    t.h += creases(uv, wrinkles(name, uv)); po = k['pores']; s0 = .00105; f, g, r = cells(c, s0, sd + 30); pit = sst(.46, .10, f) * (.4 + .6 * r); where = .35 + 1.0 * nose + .8 * cheek + .45 * chin + .35 * near(c, (0, 1.66, .11), .03); where = where * (1 - lp) * (1 - .8 * lids * eye) * (1 - .6 * ears); t.h -= pit * where * po * .000095
    f, g, r = cells(c, .0019, sd + 31); t.h -= sst(.33, .08, f) * (r > .4) * (nose + .8 * cheek) * po * .00012
    t.h -= grain(c, .0021, sd + 32, (1, .75, 1)) * (.000016 + .000030 * a) * (1 - lp) * (1 - nose); t.h += (.00011 * noise(c, .0052, sd + 33) + .00006 * noise(c, .0025, sd + 34)) * (.6 + 1.1 * a) * (1 - .6 * lids * eye); t.h += (.35 * a) * np.clip(t.bulge, -.0012, .0012) * .5 * (1 - ears) * (1 - lips)
    # hollows are darker and redder, ridges paler
    cav = np.clip(-t.h / .00028, 0, 1.4) * (1 - .6 * lp); col = tinted(col, .30 * cav * B, .45 * cav); t.ao = np.clip(t.ao, 0, 1); dk = 1 - t.ao; col = tinted(col, .5 * dk * B, .55 * dk ** 1.3); col = tinted(col, 0, 0, np.clip(t.h / .0003, 0, 1) * .5)
    if name == 'pharaoh': col, kr = kohl(t, col, uv, fine)
    hm = f'{HERE}/tex/{name}-hairmask.png'
    if os.path.exists(hm):  # stubble and the shadow under the hair, from the hair agent
        import hair; from PIL import Image; q = np.asarray(Image.open(hm).convert('L').resize((S, S)), F).ravel()[sheet('head', S)[0]] / 255; q = q * (1 - .5 * (name == 'joker') * near(c, (0, 1.545, .12), .035)); col = lay(col, hair.COLOUR[name], q * (1 - lp)); t.hm = q
    # gloss
    T_ = np.clip(near(c, (0, 1.665, .11), .035) + nose + .8 * bridge + .6 * near2(c, (.03, 1.665, .10), .03) + .45 * near2(c, (.052, 1.583, .082), .014) + .4 * chin, 0, 1); ro = .50 - .13 * k['oil'] * T_ + .05 * BE + .045 * mid + .03 * fine + .06 * cav - .02 * a; ro = ro + (.47 + .05 * mid + .03 * fine + .03 * cav - ro) * kb; ro = ro + (.40 - ro) * lp * .8; ro = ro + (.30 - ro) * rim * .9; ro[ins] = .25; ro[inmouth] = .28
    if name == 'pharaoh': ro = ro + (.42 - ro) * kr
    sweat = np.clip(.9 * sst(1.640, 1.655, y) * sst(.0, .06, z) + .75 * near2(c, (.066, 1.63, .06), .028) + .7 * near(c, (0, 1.545, .125), .013) + .6 * near2(c, (.018, 1.580, .115), .013) + .55 * near2(c, (.037, 1.587, .10), .012) + .4 * chin + .45 * sst(1.50, 1.48, y) + .15, 0, 1) * (1 - lp) * (.7 + .3 * mid) + .25 * np.clip(cav, 0, 1)
    save(name, 'head', S, t, col, ro, sweat, cav); return t, col, ro

@functools.lru_cache(None)
def collar():
    """Where the head's picture ends and the body's begins, on the average man."""
    import hair; b = human.base(); isl = human.islands(); q = b.q[b.part('body')]; e = hair.average()[np.intersect1d(q[isl == 'head'], q[isl == 'body'])]; d, i = cKDTree(e).query(e, k=3); return np.concatenate([e + (e[i[:, j]] - e) * t for j in (1, 2) for t in np.linspace(0, 1, 8)])
@functools.lru_cache(None)
def rims():
    """Vertices of the base mesh on the inner edge of the lids (left, right) and of the lips."""
    b = human.base(); isl = human.islands(); q = b.q[b.part('body')]; g = {k: np.unique(q[isl == k]) for k in ('head', 'mouth', 'socketL', 'socketR')}; return tuple(np.intersect1d(g['head'], g[k]) for k in ('socketL', 'socketR', 'mouth'))
@functools.lru_cache(None)
def loop(side):
    """The lid edge as closed ring of base vertices, starting at the inner corner, over the upper lid first."""
    import hair
    r = rims()[side]; p = hair.average()[r]; p = p * A(1 if side == 0 else -1, 1, 1); c = p.mean(0); a = np.arctan2((p[:, 1] - c[1]) * 2.6, -(p[:, 0] - c[0])); o = r[np.argsort(-a)]; s = np.argmin(np.where(np.isin(o, r), hair.average()[o][:, 0] * (1 if side == 0 else -1), 9)); return np.roll(o, -s)
def ring(v, side, n=200):
    """n points round the lid edge of a man with base positions v."""
    q = v[loop(side)]; q = np.r_[q, q[:1]]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; from scipy.interpolate import make_interp_spline
    f = make_interp_spline(l, q, k=3, bc_type='periodic'); return f(np.linspace(0, l[-1], n, endpoint=False))
def rimdist(name, c):
    import hair; o = np.full(len(c), 9., F)
    for s in (0, 1): d, _ = cKDTree(ring(hair.average(), s, 400)).query(c, distance_upper_bound=.004); o = np.minimum(o, d)
    return np.where(np.isfinite(o), o, 9).astype(F)

def kohl(t, col, uv, fine):
    """The Egyptian eye line: thin along the lids, a little fuller at the outer corner, drawn out towards the temple; the brow a touch darkened."""
    import hair; o = np.zeros(len(uv), F); rng = np.random.default_rng(3)
    for s in (0, 1):
        q = chart(ring(hair.average(), s, 400)); g = 1 if s == 0 else -1; q[:, 0] *= g; j = int(np.argmax(q[:, 0])); up, lo = q[:j + 1], q[j:]; k = lambda n, a, b, c: np.interp(np.linspace(0, 1, n), [0, .5, 1], [a, b, c])
        out = q[j]; tail = curve([out + [-.0035, .0010], out + [.003, .0004], out + [.011, .0008], out + [.020, .0020], out + [.0285, .0040]]); L = [(up, k(len(up), .0005, .0013, .0019)), (lo, k(len(lo), .0016, .0011, .0004)[::1]), (tail[:, :2], np.interp(np.linspace(0, 1, len(tail)), [0, .15, .6, 1], [.0012, .0018, .0014, .0002]))]
        P = np.concatenate([a for a, _ in L]) * [g, 1]; W = np.concatenate([b for _, b in L]); d, i = cKDTree(P).query(uv, distance_upper_bound=.004, workers=2); m = np.isfinite(d); e = np.zeros(len(uv), F); e[m] = sst(1.18, .72, d[m] / W[i[m]] + .22 * fine[m]); o = np.maximum(o, e)
    col = lay(col, (.050, .044, .043), np.clip(o, 0, 1) * .93); t.h += o * .00004; return col, o

# ---- the body ----
def limb(p, a, b):
    """Along a bone 0..1 and the distance from it."""
    a, b = np.asarray(a, float), np.asarray(b, float); u = b - a; l2 = u @ u; s = (p - a) @ u / l2; return s.astype(F), np.linalg.norm(p - a - np.clip(s, 0, 1)[:, None] * u, axis=1).astype(F)
def ribbon(p, n, a, b, w, face=None):
    """A cord under the skin from a to b, half width w, seen from the side its nearest skin faces: 0..1."""
    a, b = np.asarray(a, float), np.asarray(b, float); u = b - a; l = np.linalg.norm(u); u = u / l; q = p - a; s = q @ u; r = q - s[:, None] * u; m = n - (n @ u)[:, None] * u; m = m / np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-6); d = np.linalg.norm(r - (r * m).sum(1, keepdims=True) * m, axis=1); o = np.exp(-(d / w) ** 2) * sst(-.04, .22, s / l) * sst(1.04, .80, s / l) * sst(0, .006, (r * m).sum(1)) * sst(.045, .030, (r * m).sum(1))
    return (o * (sst(.0, .5, n @ unit(np.asarray(face, float))) if face is not None else 1)).astype(F)
def body(name, S=2048):
    import hair
    t = texels(name, 'body', S); k, c, sd = t.k, t.c, t.seed; n = t.n; p = t.p; x, y, z = c.T; ax = np.abs(x); a = k['age']; AV = hair.average(); av = human.base(); R = human.RIG; JN = lambda j: AV[av.joint[j]].mean(0)
    nails, toes, areola = (mask(m, 'body', S, .8) for m in ('fingernails', 'toenails', 'aureolae')); w = t.w; wb = lambda *b: sum(w[:, human.BONES.index(q)] for q in b); hand, fore, arm, foot, shin, thigh = (wb(b + 'L', b + 'R') for b in ('hand', 'fore', 'arm', 'foot', 'shin', 'thigh')); trunk = wb('hips', 'spine', 'chest'); neck = wb('neck', 'head')
    big, mid, fine = fbm(c, .085, 3, sd), fbm(c, .022, 3, sd + 1), fbm(c, .0055, 2, sd + 2); B, M = k['blood'], k['mel']; mm = .001
    # palms and soles, knuckles, elbows and knees
    palm = np.zeros(len(c), F); knuck = np.zeros(len(c), F); back = np.zeros(len(c), F); h = t.h; tend = np.zeros(len(c), F); rng = np.random.default_rng(SEED[name] + 90); lines = np.zeros(len(c), F)
    for s, sg in (('l', 1), ('r', -1)):
        me = (x * sg > 0) & (hand > .25); i = np.nonzero(me)[0]; q = c[i]; wr = JN(s + '-hand'); kn = [JN(f'{s}-finger-{f}-1') for f in (2, 3, 4, 5)]; fi = unit(kn[1] - wr); ac = unit(kn[0] - kn[3]); pn = unit(np.cross(fi, ac)); pn = pn * np.sign(pn @ A(-sg, 0, 0)); palm[i] = sst(-.15, .45, n[i] @ pn) * sst(.25, .8, hand[i]); back[i] = sst(.1, .5, -(n[i] @ pn))
        for f in range(1, 6):
            for g in (1, 2, 3):
                J0 = JN(f'{s}-finger-{f}-{g}'); J1 = JN(f'{s}-finger-{f}-{g + 1}'); d = np.linalg.norm(q - J0, axis=1); r = (.0125 if g == 1 else .0105); e = np.exp(-(d / r) ** 2) * (back[i] if f > 1 else 1); knuck[i] = np.maximum(knuck[i], e); u = unit(J1 - J0); s_ = (q - J0) @ u; lines[i] += e * (np.cos(s_ / .0011 + 1.6 * mid[i]) * .5 + .5) * (d < .02)
        for b in kn: tend[i] = np.maximum(tend[i], ribbon(q, n[i], wr + (b - wr) * .12 - pn * .004, b, .0030, -pn))
        fo = np.nonzero((x * sg > 0) & (foot > .3))[0]; an = JN(s + '-ankle')
        for f in range(1, 6): tend[fo] = np.maximum(tend[fo], .9 * ribbon(c[fo], n[fo], an + A(0, -.005, .035), JN(f'{s}-toe-{f}-1'), .0036, (0, 1, .15)))
        el = R['elbow'] * A(sg, 1, 1); kn_ = R['knee'] * A(sg, 1, 1); knuck = np.maximum(knuck, .85 * near(c, el + A(0, .002, -.045), .030)); knuck = np.maximum(knuck, .8 * near(c, kn_ + A(0, .005, .055), .038)); ta = np.nonzero((x * sg > 0) & (fore > .3))[0]; wri = R['wrist'] * A(sg, 1, 1)  # cords at the inner wrist
        for o_ in (-.0045, .0045): d = unit(wri - el); sid = unit(np.cross(d, pn)); tend[ta] = np.maximum(tend[ta], .8 * ribbon(c[ta], n[ta], wri - d * .075 + sid * o_ * .6 + pn * .008, wri - d * .004 + sid * o_ + pn * .008, .0022, pn))
        ach = np.nonzero((x * sg > 0) & (y < .25) & (y > .02))[0]; tend[ach] = np.maximum(tend[ach], .9 * ribbon(c[ach], n[ach], an + A(0, .13, -.02), an + A(0, .005, -.028), .0060, (0, 0, -1)))
    sole = sst(-.35, -.75, n[:, 1]) * sst(.06, .035, y) * foot; palm = np.maximum(palm, sole)
    t.ao = np.maximum(t.ao, .85 * sst(.52, .62, y) * sst(1.0, .97, y) * (1 - hand) * (1 - fore) * sst(.24, .22, ax))  # between the thighs it is the sun and the cloth that make the shade
    # muscles: the shape's own relief, made clearer, and the straps of the belly
    soft = np.clip(hand + foot, 0, 1); cut = k['cut']; bu = np.clip(t.bulge, -.006, .006); h += .10 * bu * (1 - soft) * (1 - .8 * neck) + .12 * bu * soft
    h += t.rest + .12 * t.under  # hardly more than there is: definition comes from round forms in the light, never from drawn lines
    nv = navel(); f_ = sst(.15, .55, n[:, 2]); dy = y - nv[1]; X = ax; half = .062 + .012 * sst(0, .15, dy)
    for s in (1, -1): h += .0008 * (cut + .25) * ribbon(c, n, (s * .012, 1.375, .06), (s * .058, 1.500, -.012), .0110, (s * .6, .1, .8))  # neck cords
    # veins: ridges of noise stretched along the limb
    vein = np.zeros(len(c), F); Vs = (('shoulder', 'elbow', arm, .15, .030), ('elbow', 'wrist', fore, .75, .026), ('knee', 'ankle', shin, .20, .034))
    for j0, j1, wt, amt, size in Vs:
        for sg in (1, -1):
            i = np.nonzero((x * sg > 0) & (wt > .15))[0]; a0, b0 = R[j0] * A(sg, 1, 1), R[j1] * A(sg, 1, 1); vein[i] = np.maximum(vein[i], veins(c[i], unit(b0 - a0), size, sd + 60 + (sg > 0)) * amt * wt[i])
    for sg, s in ((1, 'l'), (-1, 'r')):
        i = np.nonzero((x * sg > 0) & (hand > .2))[0]; u = unit(JN(s + '-finger-3-1') - JN(s + '-hand')); vein[i] = np.maximum(vein[i], veins(c[i], u, .0135, sd + 70 + sg) * back[i] * .85 * (1 - knuck[i]) * sst(.9, .3, limb(c[i], JN(s + '-finger-3-1'), JN(s + '-finger-3-4'))[0])); i = np.nonzero((x * sg > 0) & (foot > .2))[0]; vein[i] = np.maximum(vein[i], veins(c[i], unit(A(sg * .1, -.35, 1.)), .017, sd + 75 + sg) * sst(.2, .6, n[i, 1]) * .8 * sst(.13, .10, z[i]))
    vein *= (1 - palm) * (1 - np.clip(nails + toes, 0, 1)); V = k['vein']; h += vein * V * .00042 + tend * (.0004 + .0003 * a) * (.6 + .5 * cut) * (.75 + .5 * mid)
    # colour
    col = np.tile(np.array(k['tone'], F), (len(c), 1)); sun = sst(1.18, 1.36, y) * trunk * .5 + .35 * fore + .30 * hand * (1 - palm) + .25 * arm - .30 * sst(.80, .70, y) * 0 - .45 * thigh; brown = M * (.13 * big + .05 * mid + .04 * fine + .45 * sun * (name != 'pharaoh')) + .38 * knuck + .30 * np.clip(foot * (1 - sole), 0, 1); red = B * (.42 * sst(1.24, 1.42, y) * trunk * sst(-.35, .45, n[:, 1] + .35 * np.abs(n[:, 2])) + .24 * arm * sst(1.12, 1.34, y) + .16 * fore + .35 * knuck + .14 * (hand + foot) * (1 - palm) + .09 * mid + .14 * big + .15 * near(c, (0, 1.33, .07), .09))
    col = tinted(col, red, brown, .3 * sst(.2, .8, tend)); col = lay(col, np.array(k['palm'], F) * (1 + .06 * mid[:, None]) * (1 + np.clip(red, -1, 1)[:, None] * A(.03, -.07, -.07)), palm * .85); vc = np.array(k['tone'], F) * A(.80, .92, 1.0); col = lay(col, col * (vc / np.array(k['tone'])), np.clip(vein * V, 0, 1) * .16)
    f1, _, r1 = cells(c, .0085, sd + 11); shoulders = sst(1.22, 1.40, y) * .8 + .5 * (fore + arm) + .15; fr = sst(.24, .10, f1 + .06 * fine) * (r1 > .60) * shoulders * (.3 + .7 * r1); col = tinted(col, 0, np.clip(fr, 0, 1) * k['spots'] * .35 * (1 - palm)); f2, _, r2 = cells(c, .034, sd + 12); mole = sst(.055, .028, f2 + .012 * fine) * (r2 > .88) * (1 - soft); col = lay(col, col * A(.45, .38, .36), mole * .8); h += mole * .00025
    if a > .25: f3, _, r3 = cells(c, .017, sd + 13); col = tinted(col, 0, sst(.36, .06, f3 + .30 * mid + .12 * fine) * (r3 > .66) * (.3 + .7 * r3) * (hand * back + .6 * fore + .3 * shoulders) * a * 1.0)
    i = np.nonzero((areola > .5) & (trunk > .6) & (ax < .16) & (y > 1.15) & (y < 1.32) & (z > .05))[0]; mid_ = np.abs(c[i]).mean(0) * A(1, 1, 1)
    for sg in (1, -1):
        at = mid_ * A(sg, 1, 1); i = np.nonzero(((c - at) ** 2).sum(1) < .03 ** 2)[0]; d = np.linalg.norm((c[i] - at) * A(.92, 1.1, 1), axis=1) + .0011 * mid[i] + .0004 * fine[i]
        ar = sst(.0128, .0088, d); bud = sst(.0046, .0026, d); col[i] = lay(col[i], np.array(k['tone'], F) * A(.76, .53, .49), ar * .75); col[i] = lay(col[i], np.array(k['tone'], F) * A(.66, .43, .41), bud * .6); h[i] += ar * (.0003 + .00012 * (cells(c[i], .0022, sd + 14)[0] < .3)) + .0016 * bud - .0004 * ar * sst(.0060, .0046, d) * (1 - bud)
    for m_, tone in ((nails, A(1.10, 1.06, 1.05)), (toes, A(1.05, 1.02, .98))): e = np.clip(m_ * 1.4 - .15, 0, 1); nc = lay(np.tile(np.array(k['tone'], F) * tone, (len(c), 1)), (.80, .66, .56), np.full(len(c), .45, F)); col = lay(col, nc * (1 + .05 * mid[:, None]), e * .85); h += e * .00034; g_ = np.clip(m_ * (1 - m_) * 4, 0, 1); col = tinted(col, .3 * g_, 1.25 * g_)
    # fine relief of the skin; the big forms end before the head's picture begins
    h *= 1 - sst(.030, .004, cKDTree(collar()).query(c)[0])
    h -= grain(c, .0034, sd + 32, (1, 1, 1)) * (.000028 + .00004 * a + .00005 * knuck) * (1 - .7 * palm); h += .00004 * noise(c, .007, sd + 33) * (.7 + a) + .00002 * noise(c, .0030, sd + 34); h -= knuck * lines * soft * .00022; f, _, r = cells(c, .0030, sd + 35); h -= sst(.25, .08, f) * .000045 * (1 - palm)
    h -= palm * np.exp(-(np.abs(fbm(c, .020, 2, sd + 36)) / .035) ** 2) * .00035; h += creases(np.stack([np.arctan2(x, z + .02) * .062, y], 1) + (neck < .4)[:, None] * 9, [(np.c_[np.linspace(-.075, .075, 9), q + rng.normal(size=9) * .0016 + .010 * (np.linspace(-1, 1, 9) ** 2), .6 + .5 * rng.random(9)], (.10 + .50 * a) * mm, 1.7 * mm) for q in (1.425, 1.447, 1.462)]) * sst(.55, .85, neck) * sst(.090, .066, ax)
    if a > .3:  # looser, crossed skin with age: neck, elbows, belly
        h -= grain(c, .0085, sd + 40, (1, 1.6, 1)) * .00022 * a * (neck + .4 * knuck + .08 * trunk)
    cav = np.clip(-(h - .10 * bu * (1 - soft) - t.rest - .12 * t.under) / .0007, 0, 1.2); col = tinted(col, .12 * cav * B, .14 * cav); dk = 1 - np.clip(t.ao, 0, 1); col = tinted(col, .30 * dk * B, .30 * dk ** 1.2)
    fur = dict(hauler=.62, mason=.50, joker=.34, nubian=.26, pharaoh=0.)[name]
    if fur:  # hair on chest, belly, forearms and shins: fine streaks that lie the way it grows
        chest = near2(c, (.045, 1.285, .10), .062) + .75 * near(c, (0, 1.20, .11), .035) + .8 * np.exp(-(x / .013) ** 2) * sst(1.20, 1.12, y) * f_ + .5 * near2(c, (.05, 1.02, .11), .05); limbs = .62 * fore * sst(.1, .5, n @ A(0, .25, .2) + .5 * np.abs(n[:, 0])) + .70 * shin * sst(.16, .22, y) + .25 * thigh * sst(.70, .6, y); where = np.clip(chest * trunk * f_ + limbs, 0, 1) * (1 - palm) * sst(-.55, .35, fbm(c, .03, 2, sd + 80)) * (1 - .8 * sst(.1, .6, areola))
        lie = c + .010 * np.stack([noise(c, .035, sd + 81), noise(c, .035, sd + 82), 0 * x], 1); s1, s2 = noise(lie, .0013, sd + 83, (1, .16, 1)), noise(lie, .0016, sd + 84, (1, .20, 1)); hair_ = np.clip(sst(.50, .85, s1) + .8 * sst(.54, .88, s2) + .10, 0, 1) * where * fur; grey = .55 if name == 'mason' else 0.; col = lay(col, col * A(.34, .30, .28) * (1 - grey) + A(.42, .40, .37) * grey, np.clip(hair_ * .70, 0, 1)); h += hair_ * .00016
    hm = f'{HERE}/tex/{name}-hairmask-body.png'
    if os.path.exists(hm):  # where a beard runs down the neck
        from PIL import Image; col = lay(col, hair.COLOUR[name], np.asarray(Image.open(hm).convert('L').resize((S, S)), F).ravel()[sheet('body', S)[0]] / 255)
    ro = .47 - .05 * k['oil'] * (sst(1.1, 1.35, y) * trunk + .5 * arm) + .05 * mid + .03 * fine + .10 * palm + .08 * knuck + .03 * cav; e = np.clip(nails + toes, 0, 1); ro = ro + (.30 - ro) * e
    if k['dust']:
        d = np.clip(1.10 * sst(.36, .02, y) + .55 * hand + .22 * fore + .30 * near2(c, (.116, .48, .06), .07), 0, 1); g = .5 + .5 * fbm(c, .035, 4, sd + 50); dust = d * d * (.62 + .30 * g); dust = np.clip(dust * (.80 + .22 * np.clip(-h / .0006, 0, 1) + .10 * fbm(c, .05, 2, sd + 51) + .05 * fine - .15 * np.clip(vein + tend + knuck * .5, 0, 1)) * (1 - .5 * e), 0, 1) * k['dust']; col = lay(col, np.array((.77, .715, .625)) * (1 + .05 * mid[:, None]), dust * (.52 if name != 'nubian' else .34)); ro = ro + (.82 - ro) * dust * .8
    sweat = np.clip(.75 * sst(1.13, 1.34, y) * trunk + .5 * near(c, (0, 1.36, .06), .05) + .6 * neck + .30 * arm + .15 + .3 * np.exp(-(x / .02) ** 2) * trunk, 0, 1) * (.75 + .25 * mid) * (1 - palm)
    # a loincloth of old linen, which shows between the knees of a man who sits
    loin = sst(-.004, .004, y - .770 - .20 * np.clip(ax - .03, 0, .07) + .9 * np.clip(ax - .10, 0, .08)) * sst(.24, .22, ax) * sst(.936, .930, y); fold = noise(c, .016, sd + 91, (1, .35, 1)) * .5 + noise(c, .034, sd + 92, (1, .5, 1)); col = lay(col, A(.90, .80, .715) * np.clip(1 + .34 * fold[:, None] + .03 * mid[:, None], .74, 1.08), loin); ro = ro + (.86 - ro) * loin; sweat = sweat * (1 - loin); cav = cav * (1 - loin); t.h = t.h * (1 - loin) + loin * fold * .0030
    from PIL import Image; Image.fromarray((picture('body', S, loin[:, None])[..., 0] * 255).astype(np.uint8)).save(f'{HERE}/tex/{name}-loin-body.png')
    save(name, 'body', S, t, col, ro, sweat, cav); return t, col, ro
def veins(p, along, size, seed):
    """Branching ridges that run along a direction: 0..1."""
    u = unit(np.asarray(along, float)); s = p @ u; q = p + .5 * size * .5 * np.stack([noise(p, size * .8, seed + i) for i in range(3)], 1); q = q - (q @ u)[:, None] * u * .72; r = np.abs(noise(q, size, seed + 5)); r2 = np.abs(noise(q * 1.0 + 3.1, size * .62, seed + 6)); a = np.exp(-(r / .115) ** 2) * sst(-.25, .35, noise(p, size * 2.6, seed + 7)); b = .45 * np.exp(-(r2 / .11) ** 2) * sst(.1, .5, noise(p, size * 2., seed + 8)); return np.maximum(a, b).astype(F)
@functools.lru_cache(None)
def navel():
    """The navel on the average body: the deepest point of the front near the middle."""
    import hair; S, q = human._whole(2); v = S @ hair.average(); u = np.unique(q); m = u[(np.abs(v[u, 0]) < .004) & (v[u, 1] > .93) & (v[u, 1] < 1.10) & (v[u, 2] > .03)]; o = np.argsort(v[m, 1]); y, z = v[m, 1][o], v[m, 2][o]; fit = np.polyval(np.polyfit(y, z, 3), y); return v[m][o][np.argmin(z - fit)]

def save(name, part, S, t, col, ro, sweat, cav):
    from PIL import Image
    os.makedirs(HERE + '/tex', exist_ok=True); eight = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8); nn = relief(part, S, t.p, t.n, t.h); base = f'{HERE}/tex/{name}-{part}'; put = lambda k, a: (Image.fromarray(a).save(f'{base}-{k}.tmp.png', compress_level=3), os.replace(f'{base}-{k}.tmp.png', f'{base}-{k}.png'))
    put('colour', eight(picture(part, S, np.clip(col, .015, .98)))); put('normal', eight(picture(part, S, nn * .5 + .5))); put('surface', eight(picture(part, S, np.stack([np.clip(t.ao, 0, 1) * (1 - .45 * np.clip(cav, 0, 1)), np.clip(ro, .15, .95), sweat, np.clip(t.thin, 0, 1)], 1))))

# ---- eyes ----
IRIS = dict(pharaoh=((.205, .105, .050), (.46, .27, .12)), hauler=((.150, .078, .040), (.34, .19, .085)), mason=((.190, .115, .065), (.44, .30, .17)), joker=((.180, .092, .040), (.43, .24, .10)), nubian=((.095, .050, .030), (.24, .13, .065)))
R_IRIS, R_CORNEA, EYE_SPAN = .0061, .0069, 1.0
def eyepaint(name, x, y, front=True):
    """Colour of the eyeball at places (x, y) in metres from its axis, looking straight ahead."""
    r = np.hypot(x, y); g = np.arctan2(y, x); sd = SEED[name] * 100; rng = np.random.default_rng(sd); P3 = np.stack([x, y, 0 * x], 1); dark, light = map(np.array, IRIS[name])
    sc = dict(pharaoh=(.81, .78, .74), hauler=(.74, .685, .63), mason=(.73, .68, .61), joker=(.82, .795, .76), nubian=(.74, .685, .62))[name]; redness = dict(pharaoh=.35, hauler=.9, mason=.9, joker=.35, nubian=.6)[name]; c = np.tile(np.array(sc, F), (len(x), 1)); far = sst(.0075, .0150, r); c = lay(c, np.array(sc) * A(.93, .74, .68), far * (.35 + .3 * redness)); c = c * (1 + .03 * fbm(P3, .004, 3, sd)[:, None])
    q = np.stack([np.cos(g) * 3, np.sin(g) * 3, r * 0], 1) + .35 * np.stack([noise(P3, .0022, sd + i) for i in range(3)], 1) + np.stack([0 * r, 0 * r, r / .009], 1); ve = np.exp(-(np.abs(noise(q, .42, sd + 5)) / .045) ** 2) * sst(.0080, .0125, r) * sst(-.2, .4, noise(P3, .005, sd + 9)); c = lay(c, (.66, .30, .25), ve * redness * .55)
    k = r / R_IRIS; fib = noise(np.stack([np.cos(g) * 11, np.sin(g) * 11, k * 1.1], 1), 1., sd + 11) * .6 + noise(np.stack([np.cos(g) * 24, np.sin(g) * 24, k * 1.6], 1), 1., sd + 12) * .4; colr = sst(.38, .52, k + .08 * fib) * sst(.95, .62, k); ic = dark * (1 - .15 * k)[:, None] + (light - dark) * (np.clip(.40 * colr + .55 * colr * np.clip(fib * 1.4, -.4, 1), 0, 1))[:, None]; ic = ic * (1 - .78 * sst(.80, 1.0, k + .03 * fib))[:, None]; ic = lay(ic, light * 1.05, sst(.44, .40, k) * sst(.33, .37, k) * .35)
    c = lay(c, ic, sst(1.05, .955, k + .015 * fib)); c = lay(c, (.012, .010, .010), sst(.375, .335, k + .02 * fib)); return np.clip(c, 0, 1)
def eyetex(name, S=512):
    from PIL import Image
    y, x = np.mgrid[0:S, 0:S]; R = ball(name, 'L')[1][:2].mean() * EYE_SPAN; x = ((x + .5) / S * 2 - 1) * R; y = (1 - (y + .5) / S * 2) * R; Image.fromarray((eyepaint(name, x.ravel(), y.ravel()).reshape(S, S, 3) * 255).astype(np.uint8)).save(f'{HERE}/tex/eye-{name}.png')
def ball(name, side, v=None):
    """(centre, half sizes) of the model's own eyeball, whose front the lids lie on."""
    e = human.surface(name, 'eye' + side, 1, v).v; lo, hi = e.min(0), e.max(0); return (lo + hi) / 2, (hi - lo) / 2
def eyes(name, v=None, look=(0., 0.)):
    """Per side five meshes: the sunken painted iris (mat 'iris'), the white ('eye'), the clear cornea ('cornea'), the wet line along the lower lid ('cornea') and the pink inner corner ('skin').
    The first three turn with the gaze about ball(name, side)[0]; the last two go with the lids (v)."""
    from sdf import Mesh
    from sdf import lock
    o = []; base_v = human.person(name).v if v is None else v
    for side in 'LR':
        c, h = ball(name, side); a, b, d = h[0] * .985, h[1], h[2] * .935; rs = np.r_[0, np.linspace(.0008, .0022, 6), np.linspace(.0024, R_IRIS, 22), R_IRIS * 1.03, R_IRIS * 1.07, R_CORNEA, np.linspace(.0076, .0150, 22), .0157, .0162]; K = 112; g = np.arange(K) * 2 * np.pi / K; zz = lambda r: d * np.sqrt(np.maximum(1 - (r / ((a + b) / 2)) ** 2, .0)); limb_ = zz(R_CORNEA)
        zi = np.where(rs < R_IRIS * 1.0, limb_ - .0010 + .0004 * np.clip(1 - rs / R_IRIS, 0, 1), np.where(rs < R_CORNEA, limb_ - .0010 + .0010 * (rs - R_IRIS) / (R_CORNEA - R_IRIS) + 0 * rs, zz(rs)))
        def disc(rs, z): rr, gg = np.meshgrid(rs, g, indexing='ij'); q = np.stack([rr * np.cos(gg), rr * np.sin(gg), np.repeat(z[:, None], K, 1)], -1).reshape(-1, 3); q[:, 0] *= np.where(np.hypot(q[:, 0], q[:, 1]) > R_CORNEA, a / ((a + b) / 2), 1); i, j = np.meshgrid(np.arange(len(rs) - 1), np.arange(K), indexing='ij'); p0 = (i * K + j).ravel(); p1 = (i * K + (j + 1) % K).ravel(); f = np.r_[np.c_[p0, p0 + K, p1 + K], np.c_[p0, p1 + K, p1]]; return q, f
        yaw, pit = np.radians(look[0]), np.radians(look[1]); Ry = np.array([[np.cos(yaw), 0, np.sin(yaw)], [0, 1, 0], [-np.sin(yaw), 0, np.cos(yaw)]]); Rx = np.array([[1, 0, 0], [0, np.cos(pit), np.sin(pit)], [0, -np.sin(pit), np.cos(pit)]]); R = Ry @ Rx
        q, f = disc(rs, zi); m = Mesh(q @ R.T + c, f, col=eyepaint(name, q[:, 0] * (1 if side == 'L' else -1), q[:, 1]), mat='eye', bone='head'); mid = f.max(1) < K * 31  # the iris apart: it is dry, the wet layer is the cornea
        o.append(Mesh(m.v[:K * 31], f[mid], m.n[:K * 31], m.col[:K * 31], 'iris', bone='head')); o.append(Mesh(m.v[K * 28:], f[f.min(1) >= K * 28] - K * 28, m.n[K * 28:], m.col[K * 28:], 'eye', bone='head')); t = np.r_[0, np.linspace(.0006, R_CORNEA * 1.02, 26)]; top = h[2] * 1.0 - limb_; Rc = (R_CORNEA ** 2 + top ** 2) / 2 / top; q, f = disc(t, limb_ + top - Rc + np.sqrt(np.maximum(Rc ** 2 - t ** 2, 0)) - .00004); o.append(Mesh(q @ R.T + c, f, col=(1, 1, 1), mat='cornea', bone='head'))
        r = ring(base_v, 'LR'.index(side), 160); low = r[int(np.argmax(np.abs(r[:, 0]))):]  # the tear line lies where the lower lid meets the ball
        l = low[::4] + A(0, .00012, .0001); m = lock(l, .00034, .00030, (0, .3, 1), sides=8, n=60, ridges=0, depth=0, col=(1, 1, 1), mat='cornea', bone='head'); o.append(m)
        sg = 1 if side == 'L' else -1; ci = r[0] + A(sg * .0011, -.0001, -.0010); u = np.linspace(0, np.pi, 14); w = np.linspace(0, 2 * np.pi, 18, endpoint=False); U, W = np.meshgrid(u, w, indexing='ij'); s = np.stack([np.sin(U) * np.cos(W) * .0019, np.cos(U) * .0014, np.sin(U) * np.sin(W) * .0011], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(13), np.arange(18), indexing='ij'); p0 = (i * 18 + j).ravel(); p1 = (i * 18 + (j + 1) % 18).ravel(); m = Mesh(s + ci, np.r_[np.c_[p0, p1, p1 + 18], np.c_[p0, p1 + 18, p0 + 18]], col=np.array(SKIN[name]['tone']) * A(1.05, .66, .60), mat='skin', bone='head'); m.rough = np.full(len(m.v), .18, F); o.append(m)
    return o
def mouthparts(name, v=None):
    from sdf import Mesh
    o = []
    for part, col, ro in (('teeth', dict(pharaoh=(.80, .755, .67), hauler=(.74, .67, .55), mason=(.70, .61, .47), joker=(.82, .78, .70), nubian=(.83, .79, .70))[name], .22), ('tongue', (.56, .27, .25), .35)):
        s = human.surface(name, part, 1, v); c = np.tile(np.array(col, F), (len(s.v), 1)); c = c * (1 + .06 * fbm(s.v, .004, 2, 5)[:, None]); m = Mesh(s.v, s.f, s.n, c, 'teeth', bone='head'); m.rough = np.full(len(s.v), ro, F); o.append(m)
    return o
def bare(name, units=None, level=2, look=(0, 0)):
    """The complete bare man with textures, as sdf.Mesh parts."""
    from sdf import Mesh
    v = None if not units else human.with_units(name, units); o = []
    for part in ('head', 'body'): s = human.surface(name, part, level, v); r = human.surface(name, part, level) if units else s; m = Mesh(s.v, s.f, s.n, SKIN[name]['tone'], 'skin'); m.uv, m.tex = s.uv, f'tex/{name}-{part}'; m.rest, m.restn = (r.v.astype(F), r.n.astype(F)) if units else (None, None); o.append(m)
    return o + eyes(name, v, look) + mouthparts(name, v)
if __name__ == '__main__':
    a = sys.argv[1:]; size = int(a[a.index('--size') + 1]) if '--size' in a else 2048
    if a[0] == 'paint':
        import time
        for f in ([head, body] if not {'head', 'body'} & set(a) else [f for f in (head, body) if f.__name__ in a]): t0 = time.time(); f(a[1], size); print(a[1], f.__name__, round(time.time() - t0, 1), 's', flush=True)
    elif a[0] == 'eye': eyetex(a[1])
    elif a[0] == 'show':
        import sdf; sdf.save(a[2], bare(a[1], json.loads(a[a.index('--units') + 1]) if '--units' in a else None))
