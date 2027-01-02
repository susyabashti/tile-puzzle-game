"""Sculpting with distance fields, in numpy. Space: metres, x = the figure's left, y up, z = front. Rest pose.

A shape is a function of P (a batch of nearby points) that returns signed distances. Primitives return a plain number when
the batch is far away from them, which makes big sculpts cheap. Combine with su / ss / si (smooth union, cut, intersection).
"""
import numpy as np, os
from multiprocessing import get_context

F = np.float32
WORKERS = int(os.environ.get('SCULPT_WORKERS', '2'))


class P:
    """A batch of points, close together."""
    def __init__(s, x, y, z, unit=1.0):
        s.x, s.y, s.z, s.unit = x, y, z, unit  # unit: metres per local unit
        lo = np.array([x.min(), y.min(), z.min()]); hi = np.array([x.max(), y.max(), z.max()])
        s.c = (lo + hi) / 2; s.r = float(np.linalg.norm(hi - lo)) / 2

    def mir(s):
        """The same points folded onto the +x side: build the left side, get both."""
        return P(np.abs(s.x), s.y, s.z, s.unit)

    def side(s, sign):
        """The points seen from one side: side(-1) flips x, so that a shape modelled at +x lands at -x."""
        return s if sign > 0 else P(-s.x, s.y, s.z, s.unit)

    def local(s, o, R=None, scale=1.0):
        """Coordinates in a frame with origin o, axes = the columns of R, `scale` metres per local unit.
        Distances made in the frame must be multiplied by `scale`."""
        x, y, z = s.x - F(o[0]), s.y - F(o[1]), s.z - F(o[2])
        if R is not None:
            R = np.asarray(R, F)
            x, y, z = (x * R[0, i] + y * R[1, i] + z * R[2, i] for i in range(3))
        k = F(1 / scale)
        return P(x * k, y * k, z * k, s.unit * scale)

    def bent(s, x=None, y=None, z=None):
        return P(s.x if x is None else x, s.y if y is None else y, s.z if z is None else z, s.unit)

    def far(s, c, r):
        """A lower bound when the batch is clearly outside the ball (c, r), else None."""
        d = float(np.linalg.norm(s.c - np.asarray(c, float))) - s.r - r
        return d if d > .12 / s.unit else None  # so blends wider than 12 cm would show a seam


# ---- numbers ----
def clamp(x, a=0., b=1.): return np.clip(x, a, b)
def mix(a, b, t): return a + (b - a) * t
def sst(a, b, x):
    """Smoothstep; also works with a > b."""
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)
def bump(x, c, w):
    """A soft hill of height 1 at c, w wide."""
    return np.exp(-((x - c) / w) ** 2)
def unit(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
def frame(along, facing):
    """Axes as columns: first `along`, second as close to `facing` as it can be, third square to both."""
    x = unit(along); f = np.asarray(facing, float); y = unit(f - x * f.dot(x))
    return np.stack([x, y, np.cross(x, y)], 1)
def rot(rx=0, ry=0, rz=0):
    """Rotation in degrees: about z first, then x, then y."""
    a, b, c = np.radians([rx, ry, rz]); ca, sa, cb, sb, cc, sc = np.cos(a), np.sin(a), np.cos(b), np.sin(b), np.cos(c), np.sin(c)
    return np.array([[cb, 0, sb], [0, 1, 0], [-sb, 0, cb]]) @ np.array([[1, 0, 0], [0, ca, -sa], [0, sa, ca]]) @ np.array([[cc, -sc, 0], [sc, cc, 0], [0, 0, 1]])


# ---- combining ----
def su(a, b, k=0.):
    """Union, blended over k."""
    if k <= 0: return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * .25
def si(a, b, k=0.): return -su(-a, -b, k)
def ss(a, b, k=0.):
    """Cut b out of a, with an edge rounded over k."""
    return si(a, -b, k)


# ---- primitives ----
def ball(p, c, r):
    f = p.far(c, r)
    if f is not None: return f
    return np.sqrt((p.x - c[0]) ** 2 + (p.y - c[1]) ** 2 + (p.z - c[2]) ** 2) - r

def ell(p, c, r, R=None):
    """Ellipsoid with radii r along its axes (columns of R)."""
    f = p.far(c, max(r))
    if f is not None: return f
    x, y, z = p.x - c[0], p.y - c[1], p.z - c[2]
    if R is not None: x, y, z = (x * R[0, i] + y * R[1, i] + z * R[2, i] for i in range(3))
    x, y, z = x / r[0], y / r[1], z / r[2]
    k0 = np.sqrt(x * x + y * y + z * z); k1 = np.sqrt((x / r[0]) ** 2 + (y / r[1]) ** 2 + (z / r[2]) ** 2)
    return np.where(k1 < 1e-9, -min(r), k0 * (k0 - 1) / np.maximum(k1, 1e-9))

def cone(p, a, b, ra, rb):
    """Capsule from a to b with a radius at each end."""
    a, b = np.asarray(a, float), np.asarray(b, float); u = b - a; l = u.dot(u)
    f = p.far((a + b) / 2, np.sqrt(l) / 2 + max(ra, rb))
    if f is not None: return f
    x, y, z = p.x - a[0], p.y - a[1], p.z - a[2]
    t = np.clip((x * u[0] + y * u[1] + z * u[2]) / l, 0, 1)
    return np.sqrt((x - u[0] * t) ** 2 + (y - u[1] * t) ** 2 + (z - u[2] * t) ** 2) - (ra + (rb - ra) * t)

def box(p, c, half, r=0., R=None):
    """Box with half sizes `half` (rounding r included)."""
    f = p.far(c, float(np.linalg.norm(half)))
    if f is not None: return f
    x, y, z = p.x - c[0], p.y - c[1], p.z - c[2]
    if R is not None: x, y, z = (x * R[0, i] + y * R[1, i] + z * R[2, i] for i in range(3))
    x, y, z = abs(x) - half[0] + r, abs(y) - half[1] + r, abs(z) - half[2] + r
    return np.sqrt(np.maximum(x, 0) ** 2 + np.maximum(y, 0) ** 2 + np.maximum(z, 0) ** 2) + np.minimum(np.maximum(np.maximum(x, y), z), 0) - r

def torus(p, c, R0, r, R=None):
    """Ring in the plane of the first and third axes."""
    f = p.far(c, R0 + r)
    if f is not None: return f
    x, y, z = p.x - c[0], p.y - c[1], p.z - c[2]
    if R is not None: x, y, z = (x * R[0, i] + y * R[1, i] + z * R[2, i] for i in range(3))
    return np.sqrt((np.sqrt(x * x + z * z) - R0) ** 2 + y * y) - r

def spline(pts, n):
    """n+1 points on a smooth curve through pts (any number of columns)."""
    q = np.asarray(pts, float); m = len(q)
    if m == 2: return q[0] + (q[1] - q[0]) * np.linspace(0, 1, n + 1)[:, None]
    e = np.vstack([2 * q[0] - q[1], q, 2 * q[-1] - q[-2]]); t = np.linspace(0, m - 1, n + 1); i = np.minimum(t.astype(int), m - 2); u = (t - i)[:, None]
    a, b, c, d = e[i], e[i + 1], e[i + 2], e[i + 3]
    return .5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - a - 3 * c + d) * u ** 3)

def tube(p, pts, radii, n=16, info=False):
    """A rope along a smooth curve through pts, with a radius at every point. info: also returns 0..1 along the curve."""
    pts = np.asarray(pts, float); rr = np.broadcast_to(np.asarray(radii, float), (len(pts),))
    c = pts.mean(0); f = p.far(c, np.linalg.norm(pts - c, axis=1).max() * 1.1 + rr.max())
    if f is not None: return (f, 0.) if info else f
    q = spline(np.c_[pts, rr], n); best = None
    for i in range(n):
        a, b = q[i, :3], q[i + 1, :3]; u = b - a; l = max(u.dot(u), 1e-12)
        x, y, z = p.x - a[0], p.y - a[1], p.z - a[2]
        t = np.clip((x * u[0] + y * u[1] + z * u[2]) / l, 0, 1)
        d = np.sqrt((x - u[0] * t) ** 2 + (y - u[1] * t) ** 2 + (z - u[2] * t) ** 2) - (q[i, 3] + (q[i + 1, 3] - q[i, 3]) * t)
        if best is None: best, at = d, (i + t) / n
        else:
            m = d < best; best = np.where(m, d, best)
            if info: at = np.where(m, (i + t) / n, at)
    return (best, at) if info else best

def _hash(i, j, k):
    h = (i * 374761393 + j * 668265263 + k * 2147483647 ^ 0x5bd1e995).astype(np.uint32); h = (h ^ (h >> 13)) * np.uint32(1274126177)
    return ((h ^ (h >> 16)) & 0xffff).astype(F) / 65535
def noise(x, y, z):
    """Smooth value noise, 0..1, one lump per unit."""
    i, j, k = (np.floor(v).astype(np.int64) for v in (x, y, z)); u, v, w = (a - b for a, b in ((x, i), (y, j), (z, k)))
    u, v, w = (t * t * (3 - 2 * t) for t in (u, v, w)); o = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): o = o + _hash(i + a, j + b, k + c) * (u if a else 1 - u) * (v if b else 1 - v) * (w if c else 1 - w)
    return o.astype(F)
def fbm(x, y, z, octaves=3):
    o, a, s = 0, .5, 0
    for i in range(octaves): o = o + a * noise(x * 2 ** i + 7.3 * i, y * 2 ** i, z * 2 ** i + 3.1 * i); s += a; a /= 2
    return o / s


# ---- meshes ----
class Mesh:
    """v (n,3) metres, f (m,3), n (n,3) normals, col (n,3) sRGB 0..1, rough / metal (n,) or None = the material's own value.
    mat: skin eye teeth hair linen cloth leather gold bronze gem stone wood rope clay. bone: see skin.py."""
    def __init__(s, v, f, n=None, col=(1, 1, 1), mat='skin', rough=None, metal=None, bone='auto'):
        s.v, s.f = np.asarray(v, F), np.asarray(f, np.int32); s.mat, s.bone = mat, bone
        s.n = normals(s.v, s.f) if n is None else np.asarray(n, F)
        s.col = np.broadcast_to(np.asarray(col, F), s.v.shape).copy(); s.rough, s.metal = rough, metal
        s.uv = s.tex = s.rest = s.restn = None  # painted skin: uv (n,2), v up, and tex 'tex/NAME-head' (its -colour, -normal and -surface.png); rest, restn: v and n before the mesh was posed, if it is
    def like(s, o, posed=True):
        """Takes over the textures of o, the same mesh in another pose; posed: o was at rest."""
        s.uv, s.tex, s.rest, s.restn = o.uv, o.tex, o.rest, o.restn
        if posed and o.tex and o.rest is None: s.rest, s.restn = o.v, o.n
        return s
    def moved(s, R=np.eye(3), t=(0, 0, 0), k=1.):
        return Mesh(s.v @ np.asarray(R).T * k + np.asarray(t), s.f, s.n @ np.asarray(R).T, s.col, s.mat, s.rough, s.metal, s.bone)
    def mirrored(s):
        m = Mesh(s.v * [-1, 1, 1], s.f[:, ::-1], s.n * [-1, 1, 1], s.col, s.mat, s.rough, s.metal, s.bone); return m

def normals(v, f):
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]; fn = np.cross(b - a, c - a); n = np.zeros_like(v)
    for i in range(3): np.add.at(n, f[:, i], fn)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)

def join(ms):
    """Several meshes of one material as one."""
    o, vs, fs = 0, [], []
    for m in ms: vs.append(m.v); fs.append(m.f + o); o += len(m.v)
    def cat(k): return None if getattr(ms[0], k) is None else np.concatenate([getattr(m, k) for m in ms])
    return Mesh(np.concatenate(vs), np.concatenate(fs), cat('n'), cat('col'), ms[0].mat, cat('rough'), cat('metal'), ms[0].bone)

_fn = None
def _tile(a):
    from skimage.measure import marching_cubes
    lo, vox, T = a; B = 8; n = T // B
    # which 8-blocks are near the surface
    c = (np.arange(n) * B + B / 2) * vox; g = np.stack(np.meshgrid(c, c, c, indexing='ij'), -1).reshape(-1, 3) + lo
    q = P(*(g[:, i].astype(F) for i in range(3))); d = np.broadcast_to(_fn(q), (len(g),)).reshape(n, n, n)
    reach = B * vox * .866 * 1.9
    if d.min() > reach or d.max() < -reach: return None
    vol = np.repeat(np.repeat(np.repeat(d, B, 0), B, 1), B, 2).astype(F); vol = np.pad(vol, ((0, 1),) * 3, mode='edge')
    H = 4  # evaluate in clusters of 4x4x4 blocks
    for i in range(0, n, H):
        for j in range(0, n, H):
            for k in range(0, n, H):
                if np.abs(d[i:i + H, j:j + H, k:k + H]).min() > reach: continue
                s = tuple(slice(t * B, min((t + H) * B, T) + 1) for t in (i, j, k))
                ax = [(np.arange(u.start, u.stop) * vox + lo[e]).astype(F) for e, u in enumerate(s)]
                X, Y, Z = np.meshgrid(*ax, indexing='ij'); vol[s] = np.broadcast_to(_fn(P(X.ravel(), Y.ravel(), Z.ravel())), (X.size,)).reshape(X.shape)
    vol = np.where(np.abs(vol) < vox * 1e-3, vox * 1e-3, vol)
    if vol.min() > 0 or vol.max() < 0: return None
    v, f, _, _ = marching_cubes(vol, 0., allow_degenerate=False)
    return v * vox + lo, f[:, ::-1]  # outward

def sculpt(fn, lo, hi, vox=.002, paint=None, mat='skin', bone='auto', smooth=0):
    """Turns a distance function into a mesh within the box lo..hi. paint(p, n) -> col or dict(col=, rough=, metal=),
    where p is a P holding the vertices and n their normals (n,3). Must not import bpy before this (it forks)."""
    global _fn
    _fn = fn; T = 64; lo, hi = np.asarray(lo, float), np.asarray(hi, float); m = np.ceil((hi - lo) / (vox * T)).astype(int)
    jobs = [(lo + np.array([i, j, k]) * vox * T, vox, T) for i in range(m[0]) for j in range(m[1]) for k in range(m[2])]
    if WORKERS > 1 and len(jobs) > 1:
        with get_context('fork').Pool(WORKERS) as pool: r = pool.map(_tile, jobs, 1)
    else: r = [_tile(j) for j in jobs]
    r = [x for x in r if x]; o, vs, fs = 0, [], []
    for v, f in r: vs.append(v); fs.append(f + o); o += len(v)
    v, f = np.concatenate(vs), np.concatenate(fs)
    key = np.round((v - lo) / (vox * 2e-3)).astype(np.int64); key = (key[:, 0] << 42) ^ (key[:, 1] << 21) ^ key[:, 2]
    _, first, inv = np.unique(key, return_index=True, return_inverse=True); v, f = v[first], inv.reshape(-1)[f]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    me = Mesh(v, f, mat=mat, bone=bone)
    if paint: me = painted(me, paint)
    return me

def painted(me, paint):
    """Runs paint over the vertices in spatial batches."""
    out = {}; order = np.arange(len(me.v)); N = 200000
    for s in range(0, len(order), N):
        i = order[s:s + N]; q = P(*(me.v[i, e] for e in range(3))); r = paint(q, me.n[i]); r = r if isinstance(r, dict) else dict(col=r)
        for k, x in r.items():
            w = 3 if k == 'col' else 1
            if k not in out: out[k] = np.zeros((len(me.v), 3) if w == 3 else len(me.v), F)
            out[k][i] = np.broadcast_to(x, (len(i), 3) if w == 3 else (len(i),))
    for k, x in out.items(): setattr(me, k, x)
    return me

def layer(c, over, a):
    """Paint `over` on colour c with strength a (n,)."""
    c = np.asarray(c, F); over = np.asarray(over, F); return c + (over - c) * np.asarray(a)[..., None]

def lock(pts, w, t, facing, sides=14, n=24, ridges=3, depth=.12, col=(.05, .04, .04), mat='hair', bone='auto', phase=0.):
    """A sculpted lock of hair, a ribbon or a fold as a direct sweep: through pts, half widths w and half thicknesses t at
    every point, flat side towards `facing` (one vector or one per point), with long ridges on it."""
    pts = np.asarray(pts, float); m = len(pts); w = np.broadcast_to(np.asarray(w, float), (m,)); t = np.broadcast_to(np.asarray(t, float), (m,))
    fc = np.broadcast_to(np.asarray(facing, float), (m, 3)); q = spline(np.c_[pts, w, t, fc], n); c = q[:, :3]; d = np.gradient(c, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-12
    u = q[:, 5:8]; u = u - d * (u * d).sum(1, keepdims=True); u /= np.linalg.norm(u, axis=1, keepdims=True) + 1e-12; s = np.cross(d, u)
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False); ca, sa = np.cos(a), np.sin(a); rg = 1 + depth * np.cos(ca * np.pi * ridges + phase) * (np.abs(sa) ** .5)
    v = c[:, None] + s[:, None] * (np.maximum(q[:, 3:4], 1e-5) * ca)[..., None] + u[:, None] * (np.maximum(q[:, 4:5], 1e-5) * sa * rg)[..., None]
    v = v.reshape(-1, 3); f = []
    for i in range(n):
        for j in range(sides):
            a0, b0 = i * sides + j, i * sides + (j + 1) % sides; f += [(a0, b0, b0 + sides), (a0, b0 + sides, a0 + sides)]
    v = np.vstack([v, c[0], c[-1]]); e = len(v) - 2; L = n * sides
    f += [(e, (j + 1) % sides, j) for j in range(sides)] + [(e + 1, L + j, L + (j + 1) % sides) for j in range(sides)]
    me = Mesh(v, f, col=col, mat=mat, bone=bone)
    vol = np.einsum('ij,ij->i', me.v[me.f[:, 0]], np.cross(me.v[me.f[:, 1]], me.v[me.f[:, 2]])).sum()
    if vol < 0: me.f = me.f[:, ::-1]; me.n = -me.n
    return me

def save(path, meshes):
    """All parts of something in one file."""
    d = dict(count=len(meshes))
    for i, m in enumerate(meshes):
        d.update({f'v{i}': m.v, f'f{i}': m.f, f'n{i}': m.n, f'col{i}': m.col, f'mat{i}': m.mat, f'bone{i}': str(m.bone)})
        if m.rough is not None: d[f'rough{i}'] = m.rough
        if m.metal is not None: d[f'metal{i}'] = m.metal
        for k in ('uv', 'tex', 'rest', 'restn'):
            if getattr(m, k, None) is not None: d[f'{k}{i}'] = getattr(m, k)
        for k in ('kind', 'tan'):  # hair: which hair it is, and which way its strands run
            if getattr(m, k, None) is not None: d[f'{k}{i}'] = getattr(m, k)
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True); np.savez(path, **d)
def outward(m):
    """Turns a mesh the right way round if its faces point inwards (sculpt() makes them so)."""
    a, b, c = (m.v[m.f[:, i]].astype(float) for i in range(3))
    if np.einsum('ij,ij->i', a, np.cross(b, c)).sum() < 0: m.f = m.f[:, ::-1]
    if (m.n * normals(m.v, m.f)).sum() < 0: m.n = -m.n
    return m
def load(path):
    d = np.load(path); g = lambda k: d[k] if k in d else None; o = []
    for i in range(int(d['count'])):
        m = Mesh(d[f'v{i}'], d[f'f{i}'], d[f'n{i}'], d[f'col{i}'], str(d[f'mat{i}']), g(f'rough{i}'), g(f'metal{i}'), str(d[f'bone{i}']))
        if f'kind{i}' in d: m.kind, m.tan = str(d[f'kind{i}']), g(f'tan{i}')  # ribbons of hair have no inside: leave them as they are
        else: m = outward(m)
        if f'tex{i}' in d: m.tex, m.uv, m.rest, m.restn = str(d[f'tex{i}']), d[f'uv{i}'], g(f'rest{i}'), g(f'restn{i}')
        o.append(m)
    return o
