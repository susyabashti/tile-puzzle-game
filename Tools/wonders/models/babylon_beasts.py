"""The beasts of Babylon, sculpted with distance fields: striding lion and bull in relief (gold body, white mane), and the winged bull with a crowned man's head that guards the stair."""
from orn import *
import hashlib, inspect
TMP = '/tmp/babylon/'
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)
def smax(a, b, k): return -smin(-a, -b, k)
class Clay:
    def __init__(o, lo, hi, step, flat=1.):
        o.ax = [np.arange(l, h + step, step, dtype=np.float32) for l, h in zip(lo, hi)]; o.x, o.y, o.z = np.meshgrid(*o.ax, indexing='ij'); o.z = o.z * flat; o.lo, o.step = np.array(lo), step; o.d = np.full(o.x.shape, 9., np.float32)
    def cap(o, a, b, ra, rb=None):
        rb = ra if rb is None else rb; a, b = np.array(a, np.float32), np.array(b, np.float32); d = b - a; L = max(float(d @ d), 1e-9); t = np.clip(((o.x - a[0]) * d[0] + (o.y - a[1]) * d[1] + (o.z - a[2]) * d[2]) / L, 0, 1); return np.sqrt((o.x - a[0] - t * d[0]) ** 2 + (o.y - a[1] - t * d[1]) ** 2 + (o.z - a[2] - t * d[2]) ** 2) - (ra + (rb - ra) * t)
    def ell(o, c, r, tilt=0.):
        x, y, z = o.x - c[0], o.y - c[1], o.z - c[2]
        if tilt: k, s = math.cos(tilt), math.sin(tilt); x, y = x * k + y * s, -x * s + y * k
        q = np.sqrt((x / r[0]) ** 2 + (y / r[1]) ** 2 + (z / r[2]) ** 2); return (q - 1) * min(r)
    def box(o, c, h, r): q = [np.abs(p - a) - (b - r) for p, a, b in zip((o.x, o.y, o.z), c, h)]; return np.sqrt(sum(np.maximum(k, 0) ** 2 for k in q)) + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - r
    def add(o, d, k=.03): o.d = smin(o.d, d, k); return o
    def cut(o, d, k=.01): o.d = smax(o.d, -d, k); return o
    def way(o, pts, r, k=.02, sub=6):
        """A soft tube through points."""
        from scipy.interpolate import CubicSpline
        p = np.array(pts, float); t = np.arange(len(p)); u = np.linspace(0, len(p) - 1, (len(p) - 1) * sub + 1); q = CubicSpline(t, p)(u) if len(p) > 2 else np.array([p[0] + (p[1] - p[0]) * x for x in u]); r = np.interp(u, t, np.broadcast_to(r, len(p))); d = np.full(o.x.shape, 9., np.float32)
        for i in range(len(q) - 1): d = np.minimum(d, o.cap(q[i], q[i + 1], r[i], r[i + 1]))
        return d
    def skin(o, tris):
        from skimage.measure import marching_cubes
        v, f, _, _ = marching_cubes(np.pad(o.d, 1, constant_values=1.), 0.); v = (v - 1) * o.step + o.lo; return thin(v, f[:, ::-1], tris)
def thin(v, f, tris):
    m = bpy.data.meshes.new('x'); m.vertices.add(len(v)); m.vertices.foreach_set('co', v.astype(np.float32).ravel()); m.loops.add(f.size); m.loops.foreach_set('vertex_index', f.ravel().astype(np.int32)); m.polygons.add(len(f)); m.polygons.foreach_set('loop_start', np.arange(0, f.size, 3, dtype=np.int32)); m.update(calc_edges=True); o = bpy.data.objects.new('x', m); bpy.context.scene.collection.objects.link(o)
    d = o.modifiers.new('d', 'DECIMATE'); d.ratio = min(1, tris / len(f)); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); V = np.empty(len(e.vertices) * 3, np.float32); e.vertices.foreach_get('co', V); e.calc_loop_triangles(); F = np.empty(len(e.loop_triangles) * 3, np.int32); e.loop_triangles.foreach_get('vertices', F); bpy.data.objects.remove(o); return V.reshape(-1, 3), F.reshape(-1, 3)
def kept(make):
    """Sculpt once, keep in a scratch folder."""
    def f(*a):
        k = TMP + make.__name__ + '-' + hashlib.md5((inspect.getsource(make) + inspect.getsource(Clay) + str(a)).encode()).hexdigest()[:8] + '.npz'
        if os.path.exists(k): z = np.load(k); return {n: (z[n + '_v'], z[n + '_f']) for n in {q[:-2] for q in z.files}}
        r = make(*a); np.savez(k, **{n + e: x for n, p in r.items() for e, x in zip(('_v', '_f'), p)}); return r
    return f
# A relief lies in the wall's plane (z = 0), walks to the right (+x), is 1 high from paw to mane, and stands out about .1.
def legs(C, hip, knee, hock, paw, r, far, k=.04, hoof=False):
    z = .005 if far else .07; r = [q * (.86 if far else 1) for q in r]; p = [(*q, z) for q in (hip, knee, hock, paw)]; C.add(C.cap(p[0], p[1], r[0], r[1]), k); C.add(C.cap(p[1], p[2], r[1], r[2]), k); C.add(C.cap(p[2], p[3], r[2], r[3]), .03)
    if hoof: C.add(C.cap(p[3], (paw[0] + .05, paw[1] - .035, z), .045, .050), .015)
    else:
        C.add(C.ell((paw[0] + .055, paw[1] - .005, z), (.095, .048, .10)), .02)
        for i in range(3): C.add(C.ell((paw[0] + .115 + .008 * i, paw[1] - .010, z + .05 - .05 * i), (.030, .034, .034)), .006)
def groove(C, pts, r): C.cut(C.way(pts, r), .03)
@kept
def lion_relief(tris=5200, hair=3000):
    B = Clay((-.86, -.02, 0), (.86, 1.08, .20), .0085, 2.1); C = B
    C.add(C.ell((-.38, .62, .02), (.27, .215, .24))); C.add(C.ell((-.02, .60, .03), (.36, .185, .22), .03), .08); C.add(C.ell((.28, .62, .04), (.24, .25, .27)), .08)  # haunch, belly, chest
    groove(C, [(.08, .78, .24), (.03, .62, .26), (.10, .44, .24)], .020); groove(C, [(-.20, .80, .22), (-.15, .62, .25), (-.22, .46, .24)], .018); groove(C, [(.02, .50, .24), (-.06, .47, .24), (-.14, .49, .24)], .010)
    legs(C, (.34, .55), (.40, .34), (.44, .19), (.50, .055), (.125, .085, .062, .060), True); legs(C, (-.40, .56), (-.30, .36), (-.36, .20), (-.26, .055), (.15, .095, .060, .058), True)
    legs(C, (.22, .55), (.16, .33), (.09, .19), (.10, .055), (.14, .090, .064, .062), False); legs(C, (-.42, .58), (-.46, .36), (-.62, .22), (-.62, .055), (.185, .105, .062, .060), False)
    C.add(C.way([(-.60, .72, .02), (-.72, .66, .03), (-.77, .50, .03), (-.74, .36, .03), (-.80, .28, .03)], .034), .03)
    # head: open jaws
    C.add(C.ell((.58, .80, .05), (.145, .135, .20)), .05); C.add(C.cap((.62, .80, .06), (.745, .775, .06), .088, .062), .04); C.add(C.cap((.60, .70, .05), (.715, .655, .05), .058, .036), .03); C.cut(C.way([(.80, .700, .12), (.72, .722, .12), (.655, .728, .12)], [.032, .024, .012]), .008)
    C.add(C.ell((.800, .812, .07), (.028, .026, .07)), .012); C.add(C.cap((.575, .875, .16), (.655, .860, .17), .024, .018), .012); C.cut(C.ell((.628, .828, .21), (.030, .018, .04)), .006); C.add(C.ell((.628, .826, .185), (.017, .014, .028)), .003)
    for i in range(3): C.cut(C.cap((.69 - .012 * i, .775 - .018 * i, .135), (.745 - .012 * i, .788 - .018 * i, .125), .006), .008)
    for x, y, h in ((.765, .735, -.035), (.700, .742, -.022), (.715, .682, .026)): C.add(C.cap((x, y, .09), (x - .004, y + h, .09), .013, .004), .003)
    C.add(C.ell((.46, .90, .12), (.045, .052, .08)), .01); C.cut(C.ell((.475, .90, .19), (.022, .028, .05)), .008); C.cut(C.z * -1 - .0 + 0 * C.z, .001) if 0 else None
    body = C.skin(tris)
    # mane: rows of curling locks, and the tail's tuft
    M = Clay((-.90, .05, 0), (.80, 1.16, .26), .0080, 2.0); rows = [(.165, 13, .060), (.235, 15, .068), (.31, 16, .074), (.385, 15, .078)]; hc = np.array([.55, .78])
    for j, (r, n, s) in enumerate(rows):
        for i in range(n):
            a = 1.15 + (i + .5 * (j % 2)) / n * (3.75 - .22 * j); u = np.array([math.cos(a), math.sin(a)]); e = 1 - .30 * max(u[1], 0) * (j / 3); c = hc + r * e * u + np.array([-.02, -.02]) * j; t = a + 2.2; d = np.array([math.cos(t), math.sin(t)]) * .5 + u * .75; d /= np.linalg.norm(d); v = np.array([-d[1], d[0]]); z = .40 - .035 * j; p = c - d * s * .8; w = c + d * s * .9; M.d = np.minimum(M.d, M.way([(*p, z - .03), (*(c + v * s * .30), z + .035), (*w, z), (*(w + v * s * .42 - d * s * .25), z - .01)], [s * .30, s * .50, s * .30, s * .08], sub=3))
    M.add(M.ell((.36, .70, .04), (.28, .31, .30), .5), .02); M.cut(M.ell((.655, .765, .1), (.165, .135, .9)), .01)
    for k in (-1, 0, 1): M.add(M.way([(-.79, .30, .05), (-.82 + k * .035, .22, .08), (-.80 + k * .05, .12, .05)], [.030, .038, .010]), .006)
    return dict(body=body, mane=M.skin(hair))
@kept
def bull_relief(tris=4800, hair=1800):
    C = Clay((-.90, -.02, 0), (.92, 1.20, .20), .0085, 2.1)
    C.add(C.ell((-.40, .68, .02), (.27, .215, .24))); C.add(C.ell((-.02, .66, .03), (.38, .20, .24)), .08); C.add(C.ell((.30, .70, .04), (.25, .26, .28)), .08); C.add(C.ell((.20, .90, .0), (.20, .10, .16)), .08)
    legs(C, (.36, .58), (.44, .36), (.43, .20), (.47, .085), (.12, .070, .050, .050), True, hoof=True); legs(C, (-.40, .58), (-.30, .38), (-.38, .24), (-.30, .085), (.14, .080, .048, .048), True, hoof=True)
    legs(C, (.24, .58), (.20, .36), (.11, .22), (.11, .085), (.14, .078, .052, .050), False, hoof=True); legs(C, (-.44, .62), (-.47, .40), (-.60, .26), (-.60, .085), (.18, .090, .052, .050), False, hoof=True)
    C.add(C.way([(-.62, .80, .02), (-.73, .74, .03), (-.76, .55, .03), (-.74, .38, .03)], .024), .03)
    C.add(C.cap((.42, .82, .05), (.58, .90, .06), .17, .12), .07); C.add(C.cap((.60, .90, .06), (.735, .735, .06), .105, .062), .04); C.add(C.ell((.745, .715, .06), (.062, .055, .10)), .02); C.cut(C.ell((.775, .722, .14), (.016, .012, .04)), .006); C.cut(C.cap((.70, .682, .13), (.765, .680, .13), .006), .006)
    C.add(C.cap((.60, .935, .15), (.66, .895, .16), .020), .012); C.add(C.ell((.645, .870, .165), (.022, .016, .03)), .004); C.add(C.cap((.53, .93, .10), (.43, .955, .13), .035, .012), .015)
    groove(C, [(.10, .86, .24), (.04, .70, .27), (.11, .50, .24)], .020); groove(C, [(-.21, .86, .22), (-.16, .68, .25), (-.23, .50, .24)], .018)
    body = C.skin(tris); M = Clay((-.90, .10, 0), (.92, 1.20, .24), .0080, 2.0); M.d = M.way([(.625, .985, .05), (.71, 1.03, .07), (.79, 1.07, .07), (.80, 1.15, .06)], [.040, .036, .024, .008])
    for i in range(7): t = i / 6; c = (.52 - .46 * t, 1.005 - .065 * abs(t - .15) * 2, .12); M.add(M.ell(c, (.045, .040, .10)), .004)
    for j in range(3):
        for i in range(5 - j): M.add(M.ell((.36 + .05 * j + .035 * i - .03, .74 - .075 * i - .01 * j, .245 + .01 * j), (.030, .034, .05)), .004)
    for i in range(6): t = i / 5; M.add(M.ell((-.60 + .30 * t, .87 + .02 * math.sin(t * 3), .11), (.032, .026, .06)), .004)
    for k in (-1, 0, 1): M.add(M.way([(-.74, .40, .05), (-.745 + k * .03, .31, .08), (-.74 + k * .04, .20, .05)], [.022, .034, .008]), .006)
    return dict(body=body, mane=M.skin(hair))
@kept
def guardian(tris=26000, hair=15000):
    """Winged bull with a king's head, 2.5 high to the crown, looking along +z; body along -z; feet at y = 0."""
    C = Clay((-.62, -.02, -1.72), (.62, 2.02, .62), .020); S = lambda s, p: (s * p[0], p[1], p[2])
    C.add(C.ell((0, 1.10, -.10), (.39, .47, .42))); C.add(C.ell((0, 1.06, -.66), (.37, .36, .62)), .12); C.add(C.ell((0, 1.10, -1.22), (.36, .40, .38)), .12); C.add(C.cap((0, 1.25, .02), (0, 1.60, .12), .30, .20), .10)
    for s in (-1, 1):
        for hip, knee, hock, hoof, r, z in (((.20, .95, .02), (.21, .52, .14), (.21, .28, .12), (.21, .10, .16), (.20, .115, .085, .085), 0), ((.21, 1.0, -1.18), (.22, .60, -1.12), (.22, .36, -1.34), (.22, .10, -1.26), (.25, .135, .085, .085), 1)):
            C.add(C.cap(S(s, hip), S(s, knee), r[0], r[1]), .07); C.add(C.cap(S(s, knee), S(s, hock), r[1], r[2]), .05); C.add(C.cap(S(s, hock), S(s, hoof), r[2], r[3]), .03); C.add(C.ell(S(s, knee), (.125, .13, .125)), .03); C.add(C.cap(S(s, (hoof[0], .075, hoof[2] + .03)), S(s, (hoof[0], .04, hoof[2] + .05)), .098, .115), .015); C.cut(C.box(S(s, (hoof[0], .04, hoof[2] + .17)), (.008, .09, .06), .004), .01); C.add(C.ell(S(s, (hoof[0], .17, hoof[2])), (.115, .035, .115)), .02)
        C.add(C.cap(S(s, (.15, 1.30, .18)), S(s, (.20, .98, .22)), .15, .12), .06)
    C.cut(C.box((0, -.3, 0), (2, .3, 3), .0), .001)
    C.add(C.way([(0, 1.35, -1.55), (0, 1.22, -1.68), (.03, .8, -1.66), (.03, .42, -1.56)], [.06, .05, .045, .05]), .04)
    for i in range(4): C.cut(C.cap((-.5, 1.06 - .03 * i, -.42 - .14 * i), (.5, 1.06 - .03 * i, -.42 - .14 * i), .0), .0) if 0 else None
    body = C.skin(tris)
    F = Clay((-.34, 1.42, -.22), (.34, 2.16, .56), .0095); y = 1.80; z = .20  # the face
    F.add(F.ell((0, y, z - .02), (.190, .235, .205))); F.add(F.ell((0, y - .10, z + .06), (.145, .13, .15)), .05)
    F.add(F.cap((0, y + .065, z + .185), (0, y - .035, z + .245), .024, .038), .022); [F.add(F.ell((s * .033, y - .045, z + .218), (.024, .020, .026)), .010) for s in (-1, 1)]
    for s in (-1, 1):
        F.cut(F.ell((s * .078, y + .045, z + .205), (.050, .030, .040)), .02); F.add(F.ell((s * .078, y + .040, z + .158), (.041, .025, .032)), .004); F.add(F.way([(s * .018, y + .088, z + .195), (s * .075, y + .108, z + .186), (s * .140, y + .078, z + .140)], [.018, .019, .010]), .010)
        F.add(F.way([(s * .035, y + .038, z + .180), (s * .078, y + .066, z + .188), (s * .125, y + .038, z + .158)], .008), .004); F.add(F.way([(s * .035, y + .036, z + .180), (s * .078, y + .016, z + .184), (s * .125, y + .036, z + .158)], .007), .004); F.add(F.ell((s * .105, y - .035, z + .135), (.050, .045, .05)), .03); F.add(F.ell((s * .205, y + .01, z - .02), (.030, .060, .045)), .01)
    F.add(F.ell((0, y - .098, z + .208), (.058, .017, .026)), .010); F.add(F.ell((0, y - .125, z + .204), (.045, .018, .026)), .008)
    face = F.skin(9000)
    H = Clay((-.50, 1.06, -.36), (.50, 2.08, .62), .0125); rng = np.random.default_rng(3)  # beard in rows of curls, moustache, hair on the shoulders
    def curl(c, r): H.d = np.minimum(H.d, H.ell(c, (r, r * .92, r)))
    for j in range(9):
        t = j / 8; yy = y - .165 - .47 * t; w = .165 - .045 * t; zz = z + .175 - .03 * t; n = 7 if j % 2 else 6
        for i in range(n): u = (i - (n - 1) / 2) / ((n - 1) / 2); curl((u * w, yy + .02 * u * u, zz - .10 * u * u), .034)
    H.add(H.box((0, y - .40, z + .06), (.155, .26, .10), .05), .02)
    for s in (-1, 1):
        H.add(H.way([(s * .008, y - .078, z + .232), (s * .055, y - .088, z + .218), (s * .100, y - .125, z + .175)], [.018, .022, .010]), .004)
        for j in range(4): curl((s * (.172 + .004 * j), y - .01 - .052 * j, z + .070 + .012 * j), .034)
        for j in range(8):
            for i in range(5): b = -.9 + .62 * i + .3 * (j % 2); w = .6 + .5 * math.sin(PI * (j + .8) / 8.5); curl((s * (.255 + .100 * w * math.cos(b)), y + .06 - .066 * j, z - .10 + .105 * w * math.sin(b + .5)), .040)
        H.add(H.ell((s * .27, y - .17, z - .10), (.085, .25, .09)), .02)
    for i in range(11): a = (i - 5) / 5 * 1.45; curl((.196 * math.sin(a), y + .150, z - .02 + .200 * math.cos(a)), .032)
    for i in range(4): 
        for s in (-1, 1): curl((s * (.06 + .0 * i), 1.02 + .07 * i - .0, .36 + .0 * i), .045) if 0 else None
    return dict(body=body, face=face, hair=H.skin(hair))
def guard_gold():
    """Crown with horns, belt of rosettes and two great lifted wings. Returns gold and lapis piles."""
    G, L = Pile(), Pile(); y, z = 1.96, .18
    L.lathe([(.205, y - .02), (.215, y + .06), (.225, y + .30), (.235, y + .40)], (0, 0, z), 32); G.lathe([(.212, y - .03), (.232, y - .01), (.232, y + .035), (.214, y + .05)], (0, 0, z), 36, cap=False); G.lathe([(.235, y + .36), (.262, y + .38), (.262, y + .42), (.10, y + .46), (.02, y + .47)], (0, 0, z), 36)
    for i in range(18): a = i * 2 * PI / 18; G.tube([(.245 * math.sin(a), y + .40, z + .245 * math.cos(a)), (.262 * math.sin(a), y + .47, z + .262 * math.cos(a)), (.272 * math.sin(a), y + .55, z + .272 * math.cos(a))], [.030, .038, .006], 6)
    for j in range(3):
        for s in (-1, 1): a = np.linspace(1.9, .16, 12); r = .232 + .016 + .004 * j; G.tube(np.stack([s * r * np.sin(a), y + .075 + .075 * j + .05 * np.linspace(0, 1, 12) ** 3, z + r * np.cos(a)], -1), np.linspace(.030, .006, 12), 7)
    for i in range(9): a = (i - 4) * .5; rosette(G, (.24 * math.sin(a), y + .325, z + .24 * math.cos(a)), .045, a, 6)
    for s in (-1, 1): G.ball((s * .225, 1.735, z), (.022, .05, .022), 8)
    for s in (-1, 1): L.ball((s * .078, 1.842, .2 + .176), (.019, .019, .017), 10); [G.lathe([(.100, yy - .03), (.118, yy), (.100, yy + .03)], (s * x, 0, zz), 24, cap=False) for x, yy, zz in ((.21, .26, .12), (.22, .30, -1.33))]
    # collar
    a = np.linspace(-2.3, 2.3, 26); G.tube(np.stack([.36 * np.sin(a), 1.20 - .10 * np.cos(a), -.02 + .43 * np.cos(a)], -1), .035, 8); [rosette(G, (.375 * math.sin(b), 1.20 - .10 * math.cos(b) - .07, -.02 + .45 * math.cos(b)), .075, b, 8) for b in np.linspace(-1.2, 1.2, 7)]
    for s in (-1, 1):  # wings: long feathers that sweep back and up, three rows, a scaled shoulder
        side = np.array([s, 0, 0.]); W = Pile()
        for row, (n, L0, L1, w, off) in enumerate(((13, 1.30, 1.75, .085, .0), (12, .80, 1.10, .075, .035), (11, .45, .62, .065, .07))):
            for i in range(n):
                t = i / (n - 1); root = np.array([s * (.40 + off), 1.12 + .30 * t, -.16 - .22 * (1 - t) + .10 * t]); g = -.10 + 1.25 * t; l = L0 + (L1 - L0) * math.sin(PI * (t * .7 + .15)); d = np.array([s * (.10 + .34 * t), math.sin(g), -math.cos(g)]); d /= np.linalg.norm(d); feather(W, root, root + d * l, w, 8, (s * .95, .15, .28))
        for j in range(5):
            for i in range(6): t = i / 5; W.ball((s * (.455 + .01 * j), 1.02 + .46 * t - .0 * j, -.02 - .07 * j + .05 * t), (.030, .05, .055), 6)
        b = np.linspace(0, 1, 12); W.tube(np.stack([s * (.43 + .10 * b), .98 + .62 * b, .02 - .18 * b ** 2 + .10 * np.sin(PI * b)], -1), .055 * (1 - .4 * b), 8); G.moved(W)
    G.box((0, .0, 0), (.001, .001, .001)); return G, L
