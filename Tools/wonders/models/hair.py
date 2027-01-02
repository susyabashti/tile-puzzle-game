"""Hair of the five men, grown strand by strand from the skin. python hair.py [--light] [--fine] [--mask] NAME...

  out/hair-NAME.npz       light version for the game: one sdf.Mesh of flat tapered ribbons per kind (Mesh.kind: brows, lashes, scalp, beard, moustache), with
                          vertex colours (shaded towards the roots), normals bent to the skin's, and `tan`, the direction of the strand
  out/hairroots-NAME.npz  for every vertex of those meshes, in the same order: tri{i} (row of human.surface(name,'head',1).f) and bary{i} (its three weights): where
                          its strand grows. follow() moves a mesh along with the skin.
  out/hairfine-NAME.npz   fine version for Cycles: all strands, see fine() ; hairlook.strands() makes Blender curves of them
  tex/NAME-hairmask.png   2048, L, the head's uv: how much of COLOUR[name] lies on the skin (stubble, shadow under hair); tex/NAME-hairmask-body.png the same for the body

Where hair grows is written in degrees round the middle of a head (azimuth 0 = front, 90 = ear, 180 = back; elevation 0 = just below the eyes) on an average man, and carried
over to each face by the mesh they share, so it follows any change of the faces."""
import sys, os, functools, numpy as np
import human; from human import unit
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); F = np.float32
WORK = int(os.environ.get('SCULPT_WORKERS', '2'))
# the hair's own colour, sRGB 0..1; on the skin it is mixed in with the mask: skin + (COLOUR - skin) * mask
COLOUR = dict(pharaoh=(.105, .078, .062), hauler=(.095, .076, .066), mason=(.47, .445, .42), joker=(.085, .064, .053), nubian=(.060, .049, .044))

# ---- the average head, and places on it ----
CEN = np.array([0, 1.60, 0.])
@functools.lru_cache(None)
def average():
    """Base positions of an average man: the map on which all regions are drawn."""
    v = human.base().v + human.macro(30, .75, .5, dict(african=.38, caucasian=.52, asian=.10), .5, .4)
    for s in 'lr': v = human.curl(v, human.CURL, s)
    return human.fit(v)[0]
@functools.lru_cache(None)
def canon(part='head', level=1): return human.topology(part, level).src @ average()
def angles(c):
    d = np.asarray(c) - CEN; return np.degrees(np.arctan2(np.abs(d[..., 0]), d[..., 2])), np.degrees(np.arctan2(d[..., 1], np.hypot(d[..., 0], d[..., 2])))
def sst(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def noise3(c, size, seed=0):
    import sdf
    q = np.asarray(c, np.float64) / size + 57.3 + seed * 17.17; return sdf.noise(q[..., 0], q[..., 1], q[..., 2]) * 2 - 1
EAR = .97
@functools.lru_cache(None)
def _ear():
    e = np.max([np.linalg.norm(human.target(f'ears/{s}-ear-trans-up'), axis=1) for s in 'lr'], 0); T = human.topology('head', 2); return cKDTree(canon('head', 2)), (T.src @ e) > EAR * e.max()
def onear(c, az):
    """Which points lie on an ear."""
    c = np.asarray(c); o = np.zeros(c.shape[:-1], bool); i = (az > 82) & (az < 125) & (c[..., 1] > 1.53) & (c[..., 1] < 1.66); T, e = _ear()
    if i.any(): o[i] = e[T.query(c[i], workers=WORK)[1]]
    return o
class Region:
    """A closed outline in (azimuth, elevation); r(az, el) = degrees inside (positive) or outside it."""
    Q = 4
    def __init__(s, pts, smooth=1.):
        from PIL import Image, ImageDraw; from scipy.ndimage import distance_transform_edt as edt, gaussian_filter
        Q = s.Q; im = Image.new('L', (200 * Q, 190 * Q)); ImageDraw.Draw(im).polygon([((a + 10) * Q, (e + 95) * Q) for a, e in pts], fill=1); m = np.asarray(im) > 0
        m[:, :10 * Q] = m[:, 20 * Q - 1:10 * Q - 1:-1]; m[:, 190 * Q:] = m[:, 190 * Q - 1:180 * Q - 1:-1]; s.d = gaussian_filter((edt(m) - edt(~m)).astype(F) / Q, smooth * Q * .7)
    def __call__(s, az, el):
        from scipy.ndimage import map_coordinates
        return map_coordinates(s.d, [(np.asarray(el) + 95) * s.Q - .5, (np.asarray(az) + 10) * s.Q - .5], order=1, mode='nearest')
# hairline: forehead, temple corner, sideburn, over the ear, nape
SCALP = Region([(0, 45), (9, 45.5), (18, 46.5), (27, 48), (33, 46), (39, 40), (45, 33), (50, 28), (55, 22), (59, 13), (62, 2), (64.5, -14), (88, -14), (92, 6), (97, 6), (104, 4), (108, -6), (112, -16), (120, -24), (129, -31), (145, -37), (163, -41), (180, -41), (180, 95), (0, 95)])
# (mouth line: elevation -30, corners at azimuth 17; nose base -21; lower lip down to -35; chin -50; ear lobe -30)
BEARD = Region([(65, 5), (88, 5), (88, -26), (86, -34), (85, -42), (85, -52), (84, -95), (0, -95), (0, -36.5), (3, -35.8), (7, -36.4), (12, -37.2), (16.5, -36), (18.5, -33.5), (19, -30.5), (18.5, -27), (21.5, -24.5), (27, -23.5), (36, -21), (45, -17), (54, -10), (60, -4), (63.5, 2)])
TACHE = Region([(0, -21.5), (5, -21), (10, -19.6), (13, -20), (17, -22.5), (21, -27), (23.5, -32), (23, -36), (19.5, -35), (18.2, -30.8), (14, -28.4), (7, -27.0), (3, -26.4), (0, -26.8)], .5)
CHIN = Region([(0, -36), (3, -36), (6, -38.5), (11, -40), (18, -41.5), (26, -45), (33, -52), (37, -62), (38, -95), (0, -95)])
def brow(c):
    """(how far along a brow 0..1 from the nose outwards, distance from its middle line in units of its half width) on the average head."""
    x = np.abs(c[..., 0]); y = c[..., 1]; X = np.array([.0115, .018, .026, .035, .044, .052, .060]); Y = np.array([1.6272, 1.6284, 1.6302, 1.6320, 1.6328, 1.6316, 1.6284]); H = np.array([.0048, .0054, .0053, .0049, .0042, .0031, .0017])
    k = (x - X[0]) / (X[-1] - X[0]); return k, (y - np.interp(x, X, Y)) / np.interp(x, X, H) + 99 * (c[..., 2] < .06)

# ---- who wears what. Lengths and widths in metres. n: strands (fine, light) ----
def J(**k): return k
MEN = dict(
    pharaoh=J(brows=J(n=(820, 500), thick=1.0, len=.0088, full=1.), scalp=None, stubble=.34, beard=None, tache=None, shade=.05),
    hauler=J(brows=J(n=(1000, 500), thick=1.25, len=.0098, full=1.1), scalp=None, stubble=.46, beard=J(n=(42000, 3850), len=.025, cap=.13, curl=.0016, pitch=.012, clump=.55), tache=J(n=(4200, 700), len=.0165, curl=.0009, pitch=.012, clump=.45), shade=0),
    mason=J(brows=J(n=(760, 480), thick=1.25, len=.0125, full=.85, wild=1.8), scalp=J(style='short', n=(16000, 2600), len=.017, only='rim'), stubble=.0, beard=J(n=(30000, 3500), len=.0165, cap=.10, curl=.0011, pitch=.017, clump=.6), tache=J(n=(4600, 720), len=.0185, curl=.0006, pitch=.02, clump=.5), shade=0),
    joker=J(brows=J(n=(800, 480), thick=1.05, len=.0088, full=.95), scalp=J(style='curls', n=(80000, 1520), len=.032, cap=.0042), stubble=0, beard=None, tache=J(n=(560, 170), len=.0040, faint=1, curl=0, pitch=.02, clump=.1), shade=.05),
    nubian=J(brows=J(n=(760, 460), thick=.95, len=.0078, full=.9), scalp=J(style='crop', n=(90000, 6400), len=.0056, cap=.0007), stubble=0, beard=J(n=(9000, 2600), len=.0095, cap=.08, curl=.0009, pitch=.0045, clump=.5, chin=1), tache=J(n=(1500, 520), len=.0045, curl=.0005, pitch=.005, clump=.3, faint=.6), shade=.12))
ORDER = ('brows', 'lashes', 'scalp', 'beard', 'moustache')

def density(name, kind, c, warp=True):
    """0..1: how thickly hair of a kind grows at points c of the average head."""
    m = MEN[name]; az, el = angles(c); x, y, z = c[..., 0], c[..., 1], c[..., 2]; w = 0.
    if warp: w = 1.5 * noise3(c, .009, 1) + .9 * noise3(c, .0035, 2) + .5 * noise3(c, .0012, 3)
    if kind == 'brows':
        b = m['brows']; k, d = brow(c); d = d / b['thick'] ** .5; d = d + (.12 * w if warp else 0); return sst(1.25, .35, np.abs(d)) * sst(-.07, .16, k) * sst(1.06, .86, k) * (.55 + .45 * sst(0, .25, k))
    if kind == 'scalp':
        s = m['scalp']
        if not s: return 0 * x
        r = SCALP(az, el) + w; f = sst(-1.2, 4.5, r) * ~onear(c, az)
        if name == 'joker': f = f * (1 - .55 * sst(-3, -11, el) * (az < 100))  # sideburns thin out
        if name == 'nubian': f = f * (1 - .8 * sst(-3, -12, el + .5 * w) * (az < 90))
        if s.get('only') == 'rim': f = f * sst(13, 6, el - 4 * (az > 100)) # the rest is under the kerchief
        return f
    if kind == 'beard':
        b = m['beard']
        if not b: return 0 * x
        if b.get('chin'): return sst(-1.5, 5, CHIN(az, el) + w) * (1 - .5 * sst(4, 8, az) * sst(-43, -39, el))
        r = BEARD(az, el) + w * 1.1; soul = 1 - (.45 if name == 'hauler' else .6) * sst(3.5, 7, az) * sst(17, 12, az) * sst(-43, -38, el); return sst(-1.5, 6.5 if name == 'mason' else 5., r) * soul * ~onear(c, az)
    if kind == 'moustache':
        t = m['tache']
        if not t: return 0 * x
        r = TACHE(az, el) + .45 * w; f = sst(-.4, 2.2, r) * (1 - .15 * sst(3., 0, az)); return f * ((.35 + .65 * sst(1, 10, az)) * sst(-32, -27, el) * sst(22, 17, az) if t.get('faint') else 1)

def comb(name, kind, c):
    """Which way hair lies at points c of the average head (3D, not yet along the skin)."""
    az, el = angles(c); x, y, z = c[:, 0], c[:, 1], c[:, 2]; s = np.sign(x); o = np.zeros_like(c)
    if kind == 'brows':
        k, d = brow(c); a = np.radians(np.interp(k, [0, .12, .3, .6, 1], [72, 48, 24, 6, -24]) - np.clip(d, -1, 1) * np.interp(k, [0, .3, 1], [6, 24, 10])); o[:, 0], o[:, 1] = s * np.cos(a), np.sin(a); return o
    if kind == 'scalp':
        wh = np.array([.012, 1.728, -.052]); o = unit(c - wh); o = o + np.array([0, -.25, 0]) + np.array([0, -.8, 0]) * sst(-5, -25, el)[:, None]; r = np.linalg.norm(c - wh, axis=1); t = np.cross(np.array([0, 1., -.4]), o); return o + .5 * t * np.exp(-(r / .03) ** 2)[:, None]
    if kind == 'beard':
        f = sst(40, 10, az); o[:, 1] = -1; o[:, 2] = .10 + .35 * f; o[:, 0] = -.05 * s; u = sst(-50, -66, el); o[:, 2] += .55 * u; o[:, 1] += .3 * u; back = sst(55, 75, az) * sst(-22, -38, el); o[:, 2] -= .25 * back; return o
    if kind == 'moustache': k = sst(0, 9, az); o[:, 0] = s * (.25 + .85 * k); o[:, 1] = -1 + .25 * k; o[:, 2] = .1; return o

# ---- growing ----
class Head:
    def __init__(s, name, v=None):
        s.name = name; a = human.surface(name, 'head', 1, v); s.v, s.n, s.f, s.uv = a.v, a.n, a.f, a.uv; s.c = canon('head', 1); s.fine = human.surface(name, 'head', 2, v); isl = human.topology('head', 1).island; q = np.repeat(isl == 'head', 1); ok = np.zeros(len(s.v), bool); ok[human.topology('head', 1).quads[q]] = True; s.skin = ok[s.f].all(1)
        ok = np.zeros(len(s.fine.v), bool); T2 = human.topology('head', 2); ok[T2.quads[T2.island == 'head']] = True; s.kv, s.kn = s.fine.v[ok], s.fine.n[ok]; s.tree = cKDTree(s.kv)
        e = lambda p: np.stack([p[s.f[:, 1]] - p[s.f[:, 0]], p[s.f[:, 2]] - p[s.f[:, 0]]], 2); E, C = e(s.v), e(s.c); s.map = np.einsum('nij,njk->nik', E, np.linalg.pinv(C))  # directions from the average head to this one
        s.area = np.linalg.norm(np.cross(E[..., 0], E[..., 1]), axis=1) / 2 * s.skin; s.fuv = s.uv[s.f].mean(1); g = (s.fuv * 1023).astype(np.int64); z = np.zeros(len(g), np.int64)
        for b in range(10): z |= ((g[:, 0] >> b) & 1) << (2 * b) | ((g[:, 1] >> b) & 1) << (2 * b + 1)
        s.order = np.argsort(z)
    def at(s, x, tri, ba): return np.einsum('nk,nkj->nj', ba, x[s.f[tri]])
    def height(s, p):
        d, i = s.tree.query(p.reshape(-1, 3), workers=WORK); n = s.kn[i]; return ((p.reshape(-1, 3) - s.kv[i]) * n).sum(1).reshape(p.shape[:-1]), n.reshape(p.shape)
def roots(H, kind, n, rng, over=8):
    """n root points spread evenly after the density: triangles and weights."""
    d = density(H.name, kind, H.c, False); near = np.maximum.reduce([d[H.f[:, i]] for i in range(3)]) > 0; a = H.area * (near | (np.max([density(H.name, kind, H.c + e, False)[H.f[:, 0]] for e in ((.004, 0, 0), (-.004, 0, 0), (0, .004, 0), (0, -.004, 0))], 0) > 0)); a = a[H.order]; m = n * over
    u = (np.arange(m) + rng.random(m)) / m * a.sum(); tri = H.order[np.minimum(np.searchsorted(np.cumsum(a), u), len(a) - 1)]; r1, r2 = np.sqrt(rng.random(m)), rng.random(m); ba = np.c_[1 - r1, r1 * (1 - r2), r1 * r2]
    d = density(H.name, kind, H.at(H.c, tri, ba)); cs = np.cumsum(d); k = np.unique(np.searchsorted(cs, (np.arange(n) + rng.random(n)) / n * cs[-1])); k = k[k < m]; return tri[k], ba[k], d[k]

def grow(H, kind, n, K, rng, light):
    """Strands: P (n,K,3), N (n,K,3) normal of the skin below, tri, ba, L (n,), edge (n,) 0 at the border of the region .. 1, col (n,3), wid (n,) relative width."""
    m = MEN[H.name]; q = m['tache' if kind == 'moustache' else kind]; tri, ba, dn = roots(H, kind, n, rng); n = len(tri); p = H.at(H.v, tri, ba); nn = unit(H.at(H.n, tri, ba)); c = H.at(H.c, tri, ba); az, el = angles(c); R = lambda *s: rng.random(s or n); G = lambda *s: rng.standard_normal(s or n)
    t = unit(np.einsum('nij,nj->ni', H.map[tri], comb(H.name, kind, c))); t = unit(t - nn * (t * nn).sum(1, keepdims=True)); b = np.cross(nn, t)
    turn, lift, L, curl, pitch, clump, size, frizz, sag = 12., 20., np.full(n, q['len']), 0., .01, 0., .0025, .0002, .25
    if kind == 'brows':
        k, d = brow(c); turn = 9 * q.get('wild', 1); lift = 14 + 14 * R(); L = L * (.62 + .5 * R()) * np.interp(k, [0, .15, .5, 1], [.78, 1, 1, .72]); clump, size, frizz, sag = .25, .0022, .00012, .12
        if q.get('wild'): a = R() < .12; L[a] *= 1.5; lift = lift + 25 * a
    elif kind == 'scalp':
        st = q['style']; e = sst(0, .9, dn)
        if st == 'curls': turn, lift, clump, size, frizz, sag = 45., 60 + 9 * G(), .82, .0080 if light else .0070, .0004, .40; L = L * (.62 + .5 * R()) * (.45 + .55 * e) * (1 - .62 * sst(6, -8, el)) ; curl, pitch = (.0046, .0185) if light else (.0040, .0125)
        elif st == 'crop': turn, lift, clump, size, frizz, sag = 50., (38 if light else 50) + 15 * G(), .45, .0018, .00025, .1; L = L * (.7 + .5 * R()) * (.5 + .5 * e); curl, pitch = .0007, .0030
        else: turn, lift, clump, size, frizz, sag = 10., 18 + 8 * G(), .55, .004, .0002, .35; L = L * (.6 + .5 * R()) * (.4 + .6 * e); curl, pitch = .0008, .02
    elif kind == 'beard':
        chin = sst(45, 12, az); side = sst(-14, -38, el); e = sst(0, .95, dn); turn, lift, sag = 15., 40 + 12 * G() - 14 * sst(-14, 5, el) + 10 * sst(-44, -37, el) * sst(24, 14, az), .42; clump, size, curl, pitch, frizz = q['clump'], .0042, q['curl'], q['pitch'], .00035
        if q.get('chin'): L = L * (.55 + .45 * chin) * (.62 + .45 * R()) * (.4 + .6 * e); lift = lift + 8
        else: L = L * (.34 + .44 * side + .27 * chin) * (.66 + .42 * R()) * (.35 + .65 * e)
        a = R() < .03; L[a] *= 1.25
    else:
        k = sst(1, 11, az); turn, lift, sag = 13., 26 + 8 * G(), .35; L = L * (.55 + .5 * k) * (.65 + .45 * R()) * (.45 + .55 * sst(0, .8, dn)); clump, size, curl, pitch, frizz = q['clump'], .0032, q['curl'], q['pitch'], .00025
    if np.any(np.asarray(clump) > 0):  # tufts: hairs that share a middle hair bend to it, and curl together
        nc = max(int(H.area[np.unique(tri)].sum() / size ** 2), 8); ci = rng.choice(n, min(nc, n), replace=False); _, j = cKDTree(p[ci]).query(p); own = ci[j]
    else: own = np.arange(n)
    a = np.radians(turn * (.45 * G() + .9 * G()[own])); d0 = t * np.cos(a)[:, None] + b * np.sin(a)[:, None]; lf = np.radians(np.clip(np.broadcast_to(lift, n) * .5 + np.broadcast_to(lift, n)[own] * .5, 3, 88))[:, None]; d = d0 * np.cos(lf) + nn * np.sin(lf)
    ds = (L / (K - 1))[:, None]; P = [p]; N = [nn]; low = L * .06 * R() + .0002; rad = None; down = np.array([0, -1., 0])
    for k in range(1, K):
        s = k / (K - 1); x = P[-1] + d * ds; h, g = H.height(x); g = unit(g + N[-1] * .5); need = np.minimum(low * k ** .5, L * .5 * s); push = np.maximum(need - h, 0); x = x + g * push[:, None]; P.append(x); N.append(g)
        d = unit(d + ((d0 - d) * .10 + down * .22 * (kind != 'brows')) * sag * 6 / K * 1.2 + g * (push / np.maximum(L / (K - 1), 1e-6) * .35)[:, None])
    P, N = np.stack(P, 1), np.stack(N, 1); s = np.linspace(0, 1, K)[None, :, None]
    if np.any(np.asarray(clump) > 0): o = p - p[own]; w = clump * s ** .8 * (.6 + .4 * R()[:, None, None] * 1.0); P = P * (1 - w) + (P[own] + o[:, None] * .45 + G(n, 1, 3) * size * .05) * w
    tg = np.gradient(P, axis=1); tg = unit(tg)
    if np.any(np.asarray(curl) > 0):
        u = np.cross(tg[own], N[own] + .15 * G(n, 3)[own][:, None]); u = unit(u); v = np.cross(tg[own], u); own2 = own; r = curl * (.70 + .6 * R()[own2]) * (.9 + .2 * R()); pit = pitch * (.75 + .5 * R()[own2]); hand = np.where(R()[own2] < .5, -1, 1); ph = 2 * np.pi * (R()[own2] + .10 * G()); l = s[..., 0] * L[:, None]; f = ph[:, None] + hand[:, None] * 2 * np.pi * l / pit[:, None]; r = r[:, None] * sst(0, .35, s[..., 0]) * np.minimum(1, L[:, None] / np.maximum(pit[:, None] * .8, 1e-6))
        rad = unit(u * np.cos(f)[..., None] + v * np.sin(f)[..., None]); off = u * (np.cos(f) * r)[..., None] + v * (np.sin(f) * r)[..., None]; P = P + off
    if frizz: P = P + G(n, 1, 3) * s * frizz * 1.2 + np.cumsum(G(n, K, 3), 1) * frizz * (5. / K) ** .5 * .5 * s ** .5
    P[:, 0] = p - nn * .0004; h, g = H.height(P[:, 1:]); P[:, 1:] += g * np.maximum(np.minimum(low[:, None], L[:, None] * .4) - h, 0)[..., None]
    # colour: every hair its own shade
    base = np.array(COLOUR[H.name]); tone = np.exp(.22 * G() + .16 * G()[own])
    if H.name == 'mason':
        x = R(); dark = {'brows': .34, 'scalp': .24, 'beard': .24, 'moustache': .14}[kind]; white = {'brows': .28, 'scalp': .34, 'beard': .34, 'moustache': .50}[kind] + (.22 * sst(30, 8, az) if kind == 'beard' else 0); col = np.where((x < dark)[:, None], (.24, .215, .195), np.where((x > 1 - white)[:, None], (.76, .745, .71), (.53, .505, .475))) * np.exp(.08 * G())[:, None]
    else: col = base * tone[:, None]; w = R() < .10; col[w] = col[w] * 1.25 + np.array([.05, .026, .012])  # some hairs sun-bleached brown
    if H.name == 'nubian' and kind in ('beard', 'moustache'): col = col * .8
    return dict(P=P.astype(F), N=N.astype(F), tri=tri, ba=ba, L=L, edge=dn, col=np.clip(col, 0, 1).astype(F), kind=kind, rad=rad)

def lids(H, side):
    """The edge of the eye opening, side = 1 left, -1 right: seen from the middle of the eyeball, the innermost skin all the way round. Returns the ball's middle,
    axes (across towards the ear, up, out) and points: angle round the opening (sorted), position."""
    from scipy.ndimage import gaussian_filter1d
    s = human.surface(H.name, 'lashes', 1); e = human.surface(H.name, 'eyeL' if side > 0 else 'eyeR', 1).v; mid = (e.max(0) + e.min(0)) / 2; R = np.ptp(e[:, 0]) / 2; l = s.v[s.v[:, 0] * side > 0]; lo, hi = l.min(0), l.max(0); w = l[np.linalg.norm(l - mid, axis=1) < np.percentile(np.linalg.norm(l - mid, axis=1), 40)].mean(0)
    out = unit(w - mid); ac = unit(np.array([side, 0, 0]) - out * side * out[0]); up = np.cross(out, ac) * side; v = H.fine.v; r = v - mid; ok = (np.linalg.norm(r, axis=1) < R * 1.45) & (r @ out > R * .25); v, r = v[ok], r[ok]
    d = r / np.linalg.norm(r, axis=1, keepdims=True); x, y = np.arctan2(d @ ac, d @ out), np.arctan2(d @ up, d @ out); th, rad = np.arctan2(y, x), np.hypot(x, y); B = 40; T = (np.arange(B) + .5) / B * 2 * np.pi - np.pi; pts = np.full((B, 3), np.nan)
    for k in range(B):
        j = np.nonzero(np.abs((th - T[k] + np.pi) % (2 * np.pi) - np.pi) < np.pi / B * 1.6)[0]
        if len(j): pts[k] = v[j[np.argsort(rad[j])[:3]]].mean(0)
    g = np.isfinite(pts[:, 0]); pts = np.stack([np.interp(T, T[g], pts[g, i], period=2 * np.pi) for i in range(3)], 1); return mid, (ac, up, out), T, gaussian_filter1d(pts, 1., axis=0, mode='wrap')
def lashes(H, K, rng, light):
    """Along the edges of the lids, root just outside the edge."""
    out = []; sk = np.nonzero(H.skin)[0]; tc = H.v[H.f[sk]]; tree = cKDTree(tc.mean(1))
    for side in (1, -1):
        mid, (ac, upw, fr), T, ring = lids(H, side); X = (ring - mid) @ ac; i0, i1 = np.argmin(X), np.argmax(X)
        for up in (True, False):
            Y = (ring - mid) @ upw; line = np.interp(X, [X[i0], X[i1]], [Y[i0], Y[i1]]); j = np.nonzero((Y > line - 1e-6) if up else (Y < line + 1e-6))[0]; j = j[np.argsort(X[j])]; xs = (X[j] - X[j[0]]) / (X[j[-1]] - X[j[0]])
            n = (44 if up else 18) if light else (150 if up else 75); x = np.sort((np.arange(n) + rng.random(n)) / n); k = x * (.86 if up else .80) + (.12 if up else .16); p = np.stack([np.interp(k, xs, ring[j, e]) for e in range(3)], 1); rd = unit(p - mid); vert = 1. if up else -1.
            p = p + upw * vert * (.0003 + .0004 * rng.random((n, 1))) + rd * .0002; L = (.0076 if up else .0040) * (.60 + .40 * np.sin(np.pi * np.clip(k * .75 + .12, 0, 1))) * (.72 + .4 * rng.random(n))
            d = unit(rd * 1. + upw * vert * (.30 if up else .55) + ac * ((k - .42) * .95)[:, None] + rng.standard_normal((n, 3)) * .09); P = [p]; ds = (L / (K - 1))[:, None]
            for _ in range(1, K): P.append(P[-1] + d * ds); d = unit(d + upw * vert * (1.7 if up else .9) / K)
            P = np.stack(P, 1); near = tree.query(p, k=12)[1]; best = np.full(n, 9.); tri = np.zeros(n, int); ba = np.zeros((n, 3))
            for m in range(12):
                a, b, c_ = (tc[near[:, m]][:, z] for z in range(3)); E = np.stack([b - a, c_ - a], 2); y = np.einsum('nij,nj->ni', np.linalg.pinv(E), p - a); w3 = np.clip(np.c_[1 - y.sum(1), y], 0, 1); w3 /= w3.sum(1, keepdims=True); d_ = np.linalg.norm(np.einsum('nk,nkj->nj', w3, tc[near[:, m]]) - p, axis=1); z = d_ < best; best[z] = d_[z]; tri[z] = sk[near[z, m]]; ba[z] = w3[z]
            N = np.repeat(unit(rd + [0, .5 * vert, 0])[:, None], K, 1); out.append(dict(P=P.astype(F), N=N.astype(F), tri=tri, ba=ba, L=L, edge=np.ones(n), col=np.tile(np.array([.045, .034, .03]) if H.name != 'mason' else np.array([.20, .18, .165]), (n, 1)).astype(F)))
    return {**{k: np.concatenate([o[k] for o in out]) for k in out[0]}, 'kind': 'lashes'}

# ---- light version ----
WIDTH = dict(brows=.00060, lashes=.00042, scalp=.0016, beard=.0013, moustache=.0011)
STEPS = dict(brows=3, lashes=4, scalp=5, beard=4, moustache=4)
def ribbons(g, width, rng, roll=.5, bend=.70, dark=.5, curly=False):
    """Flat tapered strips along the strands, ending in a point; faces and normals look away from the skin."""
    P, N = g['P'], g['N']; n, K = P.shape[:2]; T = unit(np.gradient(P, axis=1)); out = unit(N * .5 + g['rad'] * np.linspace(.2, 1, K)[None, :, None] if curly else N + rng.standard_normal((n, 1, 3)) * roll); S = np.cross(T, out); S = unit(S); Z = np.cross(S, T); w = np.broadcast_to(width, n)[:, None] * (.75 + .5 * rng.random((n, 1))); s = np.linspace(0, 1, K); w = w * np.interp(s, [0, .3, .7, 1], [.8, 1, .66, 0]) / 2
    A, B = P + S * w[..., None], P - S * w[..., None]; v = np.concatenate([np.stack([A[:, :-1], B[:, :-1]], 2).reshape(n, -1, 3), P[:, -1:]], 1); m = v.shape[1]; k = np.arange(K - 2) * 2; f = np.r_[np.c_[k, k + 1, k + 3], np.c_[k, k + 3, k + 2], [[2 * K - 4, 2 * K - 3, 2 * K - 2]]]; f = (f[None] + np.arange(n)[:, None, None] * m).reshape(-1, 3)
    side = np.stack([S, -S], 2)[:, :-1] * .35; nr = unit(Z * (1 - bend) + N * bend); nv = np.concatenate([(nr[:, :-1, None] + side).reshape(n, -1, 3), nr[:, -1:]], 1); tv = np.concatenate([np.repeat(T[:, :-1], 2, 1), T[:, -1:]], 1)
    a, b, c = (v.reshape(-1, 3)[f[:, i]] for i in range(3)); flip = (np.cross(b - a, c - a) * nv.reshape(-1, 3)[f[:, 0]]).sum(1) < 0; f[flip] = f[flip][:, ::-1]
    sh = np.r_[np.repeat(s[:-1], 2), 1][None, :, None]; col = g['col'][:, None] * (dark + (1 - dark) * sh ** .7 * 1.15); idx = np.repeat(np.arange(n), m); return v.reshape(-1, 3), f, unit(nv.reshape(-1, 3)), np.clip(col, 0, 1).reshape(-1, 3), tv.reshape(-1, 3), g['tri'][idx], g['ba'][idx]
def cap(H, kind, high, rng):
    """A dark layer inside the hair: closes gaps and gives it body. It dives under the skin at the hairline."""
    d = density(H.name, kind, H.c, False); az, el = angles(H.c); keep = (d[H.f] > .22).all(1) & H.skin; f = H.f[keep]; u, inv = np.unique(f, return_inverse=True); f = inv.reshape(-1, 3); R = SCALP if kind == 'scalp' else CHIN if MEN[H.name]['beard'].get('chin') else BEARD; e = sst(1.5, 8. if kind == 'scalp' else 6.5, R(az[u], el[u])) * sst(.3, .8, d[u])
    if kind == 'beard':
        q = MEN[H.name]['beard']; chin, side = sst(45, 12, az[u]), sst(-14, -38, el[u]); hh = high * q['len'] * (.55 + .45 * chin if q.get('chin') else .34 + .44 * side + .27 * chin)
    elif H.name == 'joker': hh = high * (1 - .75 * sst(8, -8, el[u]))
    else: hh = high
    lump = 1 + .30 * noise3(H.c[u], .006, 5); v = H.v[u] + H.n[u] * (hh * e * lump - .0012 * (1 - e))[:, None]; col = np.array(COLOUR[H.name]) * (.50 + .25 * noise3(H.c[u], .003, 6))[:, None]
    if H.name in ('mason', 'nubian'): col = col * 1.5
    n = unit(H.n[u] + .35 * np.stack([noise3(H.c[u], .004, k) for k in (7, 8, 9)], 1)); w = np.argmax(H.f[:, :, None] == -1, 1); first = np.zeros(len(H.v), int); which = np.zeros(len(H.v), int)
    for k in range(3): first[H.f[:, k]] = np.arange(len(H.f)); which[H.f[:, k]] = k
    ba = np.eye(3)[which[u]]; t = H.n[u].copy(); return v, f, n, np.clip(col, 0, 1), t, first[u], ba
def light(name):
    """Writes out/hair-NAME.npz and out/hairroots-NAME.npz."""
    H = Head(name); m = MEN[name]; rng = np.random.default_rng(sum(map(ord, name))); ms, rt = [], {}
    for kind in ORDER:
        q = m.get('tache' if kind == 'moustache' else kind)
        if kind != 'lashes' and not q: continue
        if kind == 'lashes': g = lashes(H, STEPS[kind], rng, True)
        else: K = STEPS[kind]; K = dict(curls=8, crop=3, short=4)[q['style']] if kind == 'scalp' else K; g = grow(H, kind, q['n'][1], K, rng, True)
        wd = WIDTH[kind]
        if kind == 'scalp': wd = dict(curls=.0036, crop=.0016, short=.0013)[q['style']]
        if q and q.get('faint') and kind == 'moustache': wd = .00035
        if q and q.get('chin'): wd = .00105
        fade = .55 + .45 * sst(0, .8, g['edge']); parts = [ribbons(g, wd * fade, rng, roll=dict(brows=.3, lashes=.1).get(kind, .55), dark=dict(brows=.8, lashes=.9).get(kind, .5), curly=kind == 'scalp' and q['style'] == 'curls')]
        if kind in ('scalp', 'beard') and q.get('cap'): parts.insert(0, cap(H, kind, q['cap'], rng))
        o = np.cumsum([0] + [len(p[0]) for p in parts]); v, n, col, tan, tri, ba = (np.concatenate([p[k] for p in parts]) for k in (0, 2, 3, 4, 5, 6)); f = np.concatenate([p[1] + o[i] for i, p in enumerate(parts)])
        import sdf
        me = sdf.Mesh(v, f, n, col, 'hair', bone='head'); me.kind = kind; me.tan = tan.astype(F); me.rough = np.full(len(v), .60, F); me.rough[:len(parts[0][0]) if len(parts) > 1 else 0] = .95  # the layer inside is dull
        ms.append(me); i = len(ms) - 1; rt[f'tri{i}'] = tri.astype(np.int32); rt[f'bary{i}'] = ba.astype(F); print(name, kind, len(f), 'triangles', len(v), 'vertices', flush=True)
    sdf.save(f'{HERE}/out/hair-{name}.npz', ms); np.savez(f'{HERE}/out/hairroots-{name}.npz', count=len(ms), kinds=[m.kind for m in ms], **rt); return ms

def follow(name, me, tri, bary, v):
    """A light mesh moved along with the skin: v = the new positions of human.surface(name,'head',1).v. Every strand goes with its root and turns with the skin there (a lash turns with its lid)."""
    a = human.surface(name, 'head', 1); f = a.f[tri]
    def fr(x): p = np.einsum('nk,nkj->nj', bary, x[f]); e = unit(x[f[:, 1]] - x[f[:, 0]]); n = unit(np.cross(e, x[f[:, 2]] - x[f[:, 0]])); return p, np.stack([e, np.cross(n, e), n], 2)
    (p, A), (q, B) = fr(a.v), fr(v); R = np.einsum('nij,nkj->nik', B, A); return q + np.einsum('nij,nj->ni', R, me.v - p), np.einsum('nij,nj->ni', R, me.n)

# ---- fine version ----
def fine(name, save=True):
    """All strands for Cycles: list of dicts P (n,K,3), N, tri, ba, L, col (sRGB), kind, rad (radius at the root, metres)."""
    H = Head(name); m = MEN[name]; rng = np.random.default_rng(7 + sum(map(ord, name))); o = []
    for kind in ORDER:
        q = m.get('tache' if kind == 'moustache' else kind)
        if kind != 'lashes' and not q: continue
        if kind == 'lashes': g = lashes(H, 7, rng, False)
        else: K = dict(curls=20, crop=9, short=9)[q['style']] if kind == 'scalp' else dict(brows=6, beard=11, moustache=9)[kind]; g = grow(H, kind, q['n'][0], K, rng, False)
        g['rad'] = dict(brows=.000050, lashes=.000055, scalp=.000042, beard=.000058, moustache=.000050)[kind] * (.75 + .5 * rng.random(len(g['L']))) * (.6 + .4 * sst(0, .8, g['edge'])); o.append(g); print(name, 'fine', kind, len(g['L']), flush=True)
    if save:
        d = dict(count=len(o))
        for i, g in enumerate(o): d.update({f'P{i}': g['P'].astype(F), f'col{i}': (g['col'] * 255 + .5).astype(np.uint8), f'rad{i}': g['rad'].astype(F), f'tri{i}': g['tri'].astype(np.int32), f'bary{i}': g['ba'].astype(F), f'kind{i}': g['kind']})
        np.savez(f'{HERE}/out/hairfine-{name}.npz', **d)
    return o

# ---- the shadow of hair on the skin ----
def onto(part, size, c):
    """Map of a part's texture: for every pixel the point of the average head or body it shows (nan outside)."""
    import numba as nb
    T = human.topology(part, 1); uv = np.c_[T.uv[:, 0] * size, (1 - T.uv[:, 1]) * size]; f = T.f; out = np.full((size, size, 3), np.nan, F)
    @nb.njit
    def go(f, p, c, out):
        S = out.shape[0]
        for t in range(len(f)):
            i, j, k = f[t]; x0, y0 = p[i]; x1, y1 = p[j]; x2, y2 = p[k]; d = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
            if abs(d) < 1e-9: continue
            for y in range(max(0, int(min(y0, y1, y2)) - 1), min(S - 1, int(max(y0, y1, y2)) + 1) + 1):
                for x in range(max(0, int(min(x0, x1, x2)) - 1), min(S - 1, int(max(x0, x1, x2)) + 1) + 1):
                    b = ((x + .5 - x0) * (y2 - y0) - (x2 - x0) * (y + .5 - y0)) / d; g = ((x1 - x0) * (y + .5 - y0) - (x + .5 - x0) * (y1 - y0)) / d; a = 1 - b - g
                    if a > -.02 and b > -.02 and g > -.02:
                        for e in range(3): out[y, x, e] = a * c[i, e] + b * c[j, e] + g * c[k, e]
    go(f.astype(np.int64), uv, np.asarray(c, float), out); return out
@functools.lru_cache(None)
def _maps(part): return onto(part, 2048, canon(part, 1))
def mask(name):
    from PIL import Image; from scipy.ndimage import gaussian_filter, distance_transform_edt as edt
    m = MEN[name]; H = Head(name); rng = np.random.default_rng(3); M = _maps('head'); ok = np.isfinite(M[..., 0]); isl = ok.copy(); isl[int(2048 * .899):] = False; c = M[isl].astype(float); a = np.zeros(len(c)); az, el = angles(c)
    def lay(x): nonlocal a; a = 1 - (1 - a) * (1 - x)
    lay(density(name, 'brows', c) * (.74 if name != 'mason' else .45))
    if m['scalp']: lay(sst(0, .55, density(name, 'scalp', c)) * dict(curls=.86, crop=.93, short=.45)[m['scalp']['style']])
    if m['beard']: lay(sst(0, .8, density(name, 'beard', c)) * dict(hauler=.80, mason=.46, nubian=.62)[name])
    if m['tache']: lay(density(name, 'moustache', c) * dict(hauler=.62, mason=.36, joker=.24, nubian=.36)[name])
    w = 1.5 * noise3(c, .009, 1) + .9 * noise3(c, .0035, 2); dots = []
    if m['stubble']:
        ear = onear(c, az); lay(sst(-2, 6, SCALP(az, el) + w) * ~ear * m['stubble'] * (.62 + .16 * noise3(c, .012, 4)))
    if m['shade'] and not m['beard'] or name == 'nubian': lay(sst(-1, 9, BEARD(az, el) + w) * m['shade'] + sst(-.5, 3, TACHE(az, el) + .4 * w) * m['shade'] * .8)
    o = np.zeros((2048, 2048), F); o[isl] = a; dot = np.zeros((2048, 2048), F)
    def splat(kind, n, much, dens):  # every hair leaves a dark point where it comes out of the skin
        e = H.area[H.order]; k = n * 4; u = (np.arange(k) + rng.random(k)) / k * e.sum(); tri = H.order[np.minimum(np.searchsorted(np.cumsum(e), u), len(e) - 1)]; r1, r2 = np.sqrt(rng.random(k)), rng.random(k); ba = np.c_[1 - r1, r1 * (1 - r2), r1 * r2]; j = rng.random(k) < dens(H.at(H.c, tri, ba)); uv = H.at(H.uv, tri[j], ba[j]); x, y = uv[:, 0] * 2048 - .5, (1 - uv[:, 1]) * 2048 - .5; x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int); u, v = x - x0, y - y0; q = much * (.5 + .7 * rng.random(len(x)))
        for dx in (0, 1):
            for dy in (0, 1): np.add.at(dot, (np.clip(y0 + dy, 0, 2047), np.clip(x0 + dx, 0, 2047)), q * (u if dx else 1 - u) * (v if dy else 1 - v))
    if m['stubble']: splat('scalp', 60000, .55, lambda c: sst(-2, 4, SCALP(*angles(c)) + 1.5 * noise3(c, .009, 1)) * ~onear(c, angles(c)[0]))
    if name != 'joker': k = dict(pharaoh=.16, hauler=.6, mason=.4, nubian=.3)[name]; splat('beard', 50000, k, lambda c: np.maximum(sst(-3, 6, BEARD(*angles(c)) + 1.5 * noise3(c, .009, 1)), sst(-.5, 2, TACHE(*angles(c)))))
    g = lashes(H, 3, rng, False); uv = H.at(H.uv, g['tri'], g['ba']); line = np.zeros((2048, 2048), F); np.add.at(line, (np.clip(((1 - uv[:, 1]) * 2048).astype(int), 0, 2047), np.clip((uv[:, 0] * 2048).astype(int), 0, 2047)), 1.); line = gaussian_filter(line, 2.4); line = np.clip(line / (np.percentile(line[line > line.max() * .1], 60) + 1e-9), 0, 1) * (.50 if name != 'mason' else .30)  # the dark line along the lashes
    o = 1 - (1 - o) * (1 - np.clip(dot, 0, .8)) * (1 - line); o[~isl] = 0
    i = edt(~isl, return_distances=False, return_indices=True); g = o[i[0], i[1]]; d = edt(~isl); o = np.where(d < 10, g, 0); o[int(2048 * .899):] = 0; Image.fromarray((np.clip(o, 0, 1) * 255 + .5).astype(np.uint8)).save(f'{HERE}/tex/{name}-hairmask.png')
    B = _maps('body'); ok = np.isfinite(B[..., 0]); c = B[ok].astype(float); y = c[:, 1]; n = c[:, 1] > 1.40; q = np.zeros(len(c)); az, el = angles(c[n]); w = 1.5 * noise3(c[n], .009, 1) + .9 * noise3(c[n], .0035, 2); neck = sst(1.440, 1.466, y[n] + .003 * w)
    k = dict(hauler=.80, mason=.46).get(name, 0) ; k2 = dict(nubian=m['shade'] * .8, pharaoh=m['shade'], joker=m['shade']).get(name, 0); q[n] = sst(-1, 5, BEARD(az, el) + w) * neck * (k + k2)
    if m['stubble'] or (m['scalp'] and 1): q[n] = np.maximum(q[n], sst(-1.2, 5, SCALP(az, el) + w) * (m['stubble'] or .5))
    o = np.zeros((2048, 2048), F); o[ok] = q; i = edt(~ok, return_distances=False, return_indices=True); d = edt(~ok); o = np.where(d < 8, o[i[0], i[1]], 0); Image.fromarray((np.clip(o, 0, 1) * 255 + .5).astype(np.uint8)).save(f'{HERE}/tex/{name}-hairmask-body.png'); print(name, 'masks', flush=True)

if __name__ == '__main__':
    A = [a for a in sys.argv[1:] if a[0] != '-'] or list(MEN); O = [a for a in sys.argv[1:] if a[0] == '-'] or ['--light', '--mask', '--fine']
    for n in A:
        if '--light' in O: light(n)
        if '--fine' in O: fine(n)
        if '--mask' in O: mask(n)
