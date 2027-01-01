"""The seated king (colossus) and the sphinx for giza.py: body from the free human model, head cloth, kilt, collar and lion's body as sculpted fields. Writes out/giza-king.npz and out/giza-sphinx.npz."""
import sys, time, numpy as np, human, pose, muscle
from pose import rx, ry, rz, A; from human import unit
FLAT = {1: (4, 6, 6), 2: (4, 6, 4), 3: (4, 6, 4), 4: (4, 6, 4), 5: (5, 7, 5)}
SIT = dict(hips=rx(0), spine=rx(0), chest=rx(-1), neck=rx(0), head=rx(2),
  armL=((.27, -1., .10), 0), foreL=((-.42, -.36, 1.), 0), gripL=(-1, 0, -.25), armR=((-.27, -1., .10), 0), foreR=((.42, -.36, 1.), 0), gripR=(1, 0, -.25),
  thighL=((.07, .0, 1.), 0), shinL=((.0, -1., .0), 0), thighR=((-.07, .0, 1.), 0), shinR=((.0, -1., .0), 0), footL=rx(0), footR=rx(0), size=dict(head=1.12), wide=dict(arm=1.12, fore=1.08))
class King(pose.Body):
    def hold(o, s):
        b = human.base(); J = lambda k: o.v0[b.joint[f'{s.lower()}-finger-{k}']].mean(0); w = o.v0[b.joint[f'{s.lower()}-hand']].mean(0); f = unit(J('3-3') - w); a = unit(J('2-1') - J('5-1')); return w, unit(a - f * (a @ f)), f
def body(): b = King('pharaoh', dict(l=FLAT, r=FLAT)); return b, b.pose(SIT)

# ---- fields: every function takes P (..., 3) and gives distances
def su(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25
def cap(P, a, b, r0, r1=None): a, b = A(*a), A(*b); d = b - a; t = np.clip((P - a) @ d / (d @ d), 0, 1); return np.linalg.norm(P - a - t[..., None] * d, axis=-1) - (r0 + ((r0 if r1 is None else r1) - r0) * t)
def ell(P, c, r): q = (P - A(*c)) / A(*r); k = np.linalg.norm(q, axis=-1); return (k - 1) * k / np.maximum(np.linalg.norm(q / A(*r), axis=-1), 1e-6)
def box(P, c, h, r=0.): q = np.abs(P - A(*c)) - (A(*h) - r); return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r
def march(f, lo, hi, h):
    from skimage.measure import marching_cubes
    ax = [np.arange(l, u + h, h) for l, u in zip(lo, hi)]; G = np.stack(np.meshgrid(*ax, indexing='ij'), -1); D = np.stack([f(g) for g in G]); v, t, _, _ = marching_cubes(D, 0., spacing=(h,) * 3); return v + A(*lo), t
def thin(v, f, n):
    """Fewer triangles."""
    import bpy; m = bpy.data.meshes.new('t'); m.from_pydata(v.tolist(), [], f.tolist()); o = bpy.data.objects.new('t', m); bpy.context.scene.collection.objects.link(o); tri = sum(len(x) - 2 for x in f) if not isinstance(f, np.ndarray) else len(f) * (f.shape[1] - 2)
    if tri > n: d = o.modifiers.new('d', 'DECIMATE'); d.ratio = n / tri
    t = o.modifiers.new('t', 'TRIANGULATE'); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); V = np.empty(len(e.vertices) * 3); e.vertices.foreach_get('co', V); F = np.empty(len(e.polygons) * 3, int); e.polygons.foreach_get('vertices', F); bpy.data.objects.remove(o); return V.reshape(-1, 3), F.reshape(-1, 3)
def part(v, f, keep): f = f[keep]; u, i = np.unique(f, return_inverse=True); return v[u], i.reshape(f.shape)
def tube(pts, r, n=12, flat=1., side=(1, 0, 0)):
    from kit import Pile; p = Pile().tube(pts, r, n, flat, side); return np.concatenate(p.v), np.array([t for q in p.f for t in ([q[0], q[i], q[i + 1]] for i in range(1, len(q) - 1))])
def ball(c, r, n=18):
    from kit import Pile; p = Pile().ball(c, r, n); return np.concatenate(p.v), np.array([t for q in p.f for t in ([q[0], q[i], q[i + 1]] for i in range(1, len(q) - 1))])
def join(L): o = 0; V, F = [], []; [(V.append(v), F.append(np.asarray(f) + (sum(map(len, V[:-1])))) ) for v, f in L]; return np.concatenate(V), np.concatenate(F)
def nemes(chest, drop=.20, h=.0042):
    """The striped head cloth; chest(x, y) = how far forward the breast lies. Returns gold and blue parts."""
    Y = np.linspace(.40, .74, 60); ZS = {s: np.array([chest(s * .098, y) for y in Y]) for s in (1,)}; lowest = .69 - drop
    def f(P):
        x, y, z = np.abs(P[..., 0]), P[..., 1], P[..., 2]; skull = ell(P, (0, .858, .046), (.108, .112, .124)); front = np.maximum(.880 - y, 0) ; cut = np.minimum(.8785 - y, z - .050 - .02 * np.clip((.84 - y) / .1, 0, 1)); skull = np.maximum(skull, cut)
        t = np.clip((.935 - y) / .27, 0, 1); w = .088 + .112 * np.sin(t * np.pi / 2) ** .9 - .020 * np.clip((t - .80) / .2, 0, 1) ** 2; zc = .012 + .045 * t - .30 * x * (1 - t) * .6 + .05 * t * (x / .15) ** 2 * 0; q = np.stack([x - w + .012, np.abs(z - zc) - (.026 - .010 * t) + .008, np.maximum(y - .925, .660 - y) + .008], -1); wing = np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - .010
        zs = np.interp(y, Y, ZS[1]); tl = np.clip((.70 - y) / (.70 - lowest), 0, 1); cx = .112 - .018 * tl; hw = .042 - .010 * tl; q = np.stack([np.abs(x - cx) - hw + .005, np.abs(z - zs - .005) - .006, np.maximum(y - .705, lowest - y) + .005], -1); lap = np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - .006
        d = su(su(skull, wing, .03), lap, .022); s, _ = stripes(P); return d - .0014 * np.clip(np.sin(s * 2 * np.pi) * 3, -1, 1)
    def stripes(P):
        x, y, z = np.abs(P[..., 0]), P[..., 1], P[..., 2]; s = (y + .30 * x + .28 * (z - .05) * np.clip((y - .86) / .05, 0, 1)) / .0235; l = y / .0125; lap = (y < .668) & (z > .05); return np.where(lap, l, s), lap
    v, t = march(f, (-.225, lowest - .03, -.10), (.225, .99, .30), h); c = v[t].mean(1); s, lap = stripes(c); brow = (c[:, 1] < .8985) & (c[:, 1] > .874) & (c[:, 2] > .04) & (np.abs(c[:, 0]) < .108); rim = (c[:, 1] < lowest + .012); g = (np.sin(s * 2 * np.pi) > 0) | brow | rim; return v, t, g
def face(skin, V, ray):
    """Eyes, kohl, brows, beard and the cobra on the brow."""
    def on(x, y, off=.002): loc, _, _ = ray.intersects_location([[x, y, .6]], [[0, 0, -1.]], multiple_hits=False); return A(x, y, (loc[0][2] if len(loc) else .13) + off)
    W, K, G, B = [], [], [], []
    for s in (-1, 1):
        e = A(s * .032, .830, .131); W.append(ball(e, .0176, 20)); K.append(ball(e + A(s * -.0005, .0005, .0125), (.0072, .0072, .0058), 14)); u = np.linspace(0, 1, 12)
        K.append(tube([on(s * (.013 + .062 * k), .8405 - .004 * (2 * min(k / .6, 1) - 1) ** 2 - .010 * max(k - .6, 0), .0018) for k in u], np.interp(u, [0, .3, .8, 1], [.0012, .0026, .0026, .0014]), 8)); K.append(tube([on(s * (.018 + .030 * k), .8195 + .003 * (2 * k - 1) ** 2, .0008) for k in u], .0011, 6)); K.append(tube([on(s * (.010 + .066 * k), .8530 + .0125 * np.sin(np.pi * min(k * .9 + .08, 1)), .0015) for k in u], np.interp(u, [0, .2, .7, 1], [.0020, .0034, .0032, .0014]), 8))
    c = on(0, .722, -.006); u = np.linspace(0, 1, 40); B.append(tube(np.stack([0 * u, c[1] - .125 * u, c[2] + .020 * u + .030 * np.clip(u - .7, 0, 1)], -1), (.0125 + .010 * u) * (1 + .07 * np.sin(u * 60)) * np.where(u > .97, .7, 1), 14))
    b = on(0, .889, .004); b[2] = max(b[2], .166); u = np.linspace(0, 1, 24); G.append(tube(np.stack([0 * u, b[1] + .078 * u, b[2] + .014 * np.sin(u * 4.4) + .008 * u], -1), np.interp(u, [0, .2, .45, .75, .88, 1], [.008, .012, .021, .012, .0095, .005]), 12, flat=.45, side=(0, 0, 1))); G.append(ball(b + A(0, .080, .020), (.0095, .008, .017), 12)); B.append(ball(b + A(0, .034, .0195), (.0085, .014, .004), 10))
    return dict(white=join(W), kohl=join(K), gold=join(G), blue=join(B))
def king():
    import trimesh; from trimesh.ray.ray_pyembree import RayMeshIntersector
    b, v = body(); q = b.q2; n = human.vnormals(v, q); T = np.r_[q[:, :3], q[:, [0, 2, 3]]]; ray = RayMeshIntersector(trimesh.Trimesh(v, T, process=False)); out = {}; ix = human.BONES.index; W = b.S2 @ b.W0; arms = W[:, [ix(x + s) for x in ('arm', 'fore', 'hand') for s in 'LR']].sum(1)
    def chest(x, y): loc, _, _ = ray.intersects_location([[x, y, .6]], [[0, 0, -1.]], multiple_hits=False); return loc[0][2] if len(loc) else .05
    nv, nt, g = nemes(chest); out['gold nemes'] = thin(*part(nv, nt, g), 15000); out['blue nemes'] = thin(*part(nv, nt, ~g), 13000)
    for k, x in face(b, v, ray).items(): out[k + ' face'] = x
    def kilt(P, belt=True):
        x, y, z = P[..., 0], P[..., 1], P[..., 2]; ax = np.abs(x); M = np.stack([ax, y, z], -1); d = cap(M, (.112, .128, .0), (.141, .122, .42), .108, .092); d = su(d, ell(P, (0, .165, .0), (.180, .15, .128)), .05); d = su(d, box(P, (0, .135, .18), (.10, .065, .19), .03), .06); u = (z + .75 * ax + .5 * np.abs(y - .13)) / .0155; d = d - .0017 * np.abs(np.sin(u * np.pi)) ; d = np.maximum(d, z - .378 - .00 * ax); w = ell(P, (0, .20, .002), (.166, .30, .116)) ; bel = np.maximum(w - .002, np.abs(y - .262) - .016); d = np.maximum(d, y - .262); return np.minimum(d, bel)
    kv, kt = march(kilt, (-.27, -.02, -.16), (.27, .30, .40), .0045); c = kv[kt].mean(1); belt = c[:, 1] > .2465; hem = c[:, 2] > .362; out['cloth kilt'] = thin(*part(kv, kt, ~(belt | hem)), 16000); out['gold belt'] = thin(*part(kv, kt, belt | hem), 5000)
    # the stiff striped apron that falls between his knees
    from kit import Pile
    for col, k0 in (('gold apron', 0), ('blue apron', 1), ('red apron', 2)):
        p = Pile(); path = [(.258, .118), (.232, .17), (.226, .30), (.224, .405), (.19, .432), (.10, .440), (-.02, .442), (-.12, .442)]; L = np.r_[0, np.cumsum(np.hypot(*np.diff(np.array(path), axis=0).T))]; N = 23
        for i in range(N):
            kind = 0 if i % 2 == 0 else 1 + (i // 2) % 2
            if kind != k0: continue
            a, e = (i + .04) / N * L[-1], (i + .96) / N * L[-1]; w = .040 + .022 * (i / N); pa, pe = (A(0, np.interp(s, L, [y for y, z in path]), np.interp(s, L, [z for y, z in path])) for s in (a, e)); t = unit(pe - pa); nn = A(0, t[2], -t[1]); nn = -nn if nn[1] + nn[2] < 0 else nn; h = .008 if kind == 0 else .005; X = A(1, 0, 0); P = [pa + X * sx * w + nn * o for o in (-.01, h) for sx in (-1, 1)] + [pe + X * sx * (w + .001) + nn * o for o in (-.01, h) for sx in (-1, 1)]; p.add(P, [[2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3], [0, 1, 3, 2], [4, 6, 7, 5], [6, 7, 3, 2]])
        out[col] = np.concatenate(p.v), np.array([t for q_ in p.f for t in ([q_[0], q_[1], q_[2]], [q_[0], q_[2], q_[3]])])
    # the broad collar, armlets and bracelets lie on his skin
    cq = v[q].mean(1); d = np.sqrt(cq[:, 0] ** 2 * .92 + (cq[:, 1] - .745) ** 2 * 1.15 + (cq[:, 2] - .03) ** 2 * .6); a = arms[q].mean(1); rows = [(.085, .099, 'gold'), (.099, .114, 'blue'), (.114, .119, 'gold'), (.119, .134, 'red'), (.134, .139, 'gold'), (.139, .154, 'green'), (.154, .159, 'gold'), (.159, .176, 'blue'), (.176, .184, 'gold')]
    def lift(sel, off): u = np.unique(q[sel]); i = np.full(len(v), -1); i[u] = np.arange(len(u)); F = i[q[sel]]; return v[u] + n[u] * off, np.r_[F[:, :3], F[:, [0, 2, 3]]]
    for r0, r1, col in rows:
        s = (d > r0 - .0015) & (d < r1 + .0015) & (cq[:, 1] < .715) & (a < .9); off = .0085 if col == 'gold' else .0068; x = out.setdefault(col + ' collar', []); x.append(thin(*lift(s, off), 2600))
    for s in 'LR':
        for p0, p1, rs in (('fore', 'hand', ((.62, .67, 'gold'), (.67, .76, 'blue'), (.76, .79, 'gold'), (.79, .88, 'red'), (.88, .94, 'gold'))), ('arm', 'fore', ((.38, .43, 'gold'), (.43, .50, 'blue'), (.50, .55, 'gold')))):
            a0, a1 = b.P[p0 + s], b.P[p1 + s]; L = np.linalg.norm(a1 - a0); u = (a1 - a0) / L; t = (cq - a0) @ u / L; near = np.linalg.norm(cq - a0 - np.outer(t * L, u), axis=1) < .085
            near &= W[:, [ix(x + s) for x in ('arm', 'fore', 'hand')]].sum(1)[q].mean(1) > .55
            for t0, t1, col in rs: out.setdefault(col + ' collar', []).append(thin(*lift(near & (t > t0 - .01) & (t < t1 + .01), .0078 if col == 'gold' else .006), 700))
    for k in list(out):
        if isinstance(out[k], list): out[k] = join(out[k])
    hide = (kilt(v) < -.006) | ((nv is not None) & (v[:, 1] > .915)); keep = ~hide[T].all(1); out['skin'] = thin(*part(v, T, keep), 37000); print({k: len(x[1]) for k, x in out.items()}, sum(len(x[1]) for x in out.values())); return out
def sphinx():
    """A lion at rest with the king's head, looking towards the viewer; stands on y = 0."""
    import trimesh; from trimesh.ray.ray_pyembree import RayMeshIntersector
    b, v = body(); q = b.q2; T = np.r_[q[:, :3], q[:, [0, 2, 3]]]; ray = RayMeshIntersector(trimesh.Trimesh(v, T, process=False)); D = A(0, -.145, .135); out = {}
    def lion(P):
        x, y, z = P[..., 0], P[..., 1], P[..., 2]; M = np.stack([np.abs(x), y, z], -1)
        d = cap(P, (0, .275, .14), (0, .245, -.22), .150, .118); d = su(d, cap(P, (0, .245, -.22), (0, .235, -.50), .118, .145), .06); d = su(d, cap(P, (0, .34, .17), (0, .56, .155), .135, .082), .10)
        d = su(d, ell(M, (.118, .215, .13), (.062, .165, .115)), .035); d = su(d, ell(M, (.138, .165, -.44), (.070, .160, .185)), .030); d = su(d, ell(M, (.155, .10, -.30), (.052, .085, .12)), .03)
        d = su(d, cap(M, (.112, .075, .10), (.112, .052, .56), .060, .045), .035); paw = ell(M, (.112, .045, .625), (.058, .047, .085)); [paw := su(paw, ell(M, (.112 + k * .024, .034, .692 - abs(k) * .006), (.0145, .030, .030)), .010) for k in (-1.5, -.5, .5, 1.5)]; d = su(d, paw, .025)
        d = su(d, cap(M, (.190, .040, -.50), (.196, .034, -.20), .038, .032), .025); paw = ell(M, (.198, .036, -.165), (.042, .038, .062)); [paw := su(paw, ell(M, (.198 + k * .020, .028, -.118), (.012, .024, .022)), .008) for k in (-1, 0, 1)]; d = su(d, paw, .02)
        d += .0022 * np.sin(z * 2 * np.pi / .042 + y * 9) * np.exp(-((z + .10) / .12) ** 2) * np.clip((np.abs(x) - .05) / .05, 0, 1) * np.exp(-((y - .25) / .07) ** 2); return np.maximum(d, -y)
    v1, t1 = march(lion, (-.26, -.006, -.68), (.26, .62, .75), .0065); c = v1[t1].mean(1); toes = (c[:, 2] > .655) | (c[:, 2] > -.135) & (c[:, 2] < -.02) & (np.abs(c[:, 0]) > .165) & (c[:, 1] < .07); out['stone lion'] = thin(*part(v1, t1, ~toes & ~((c[:, 1] > .575))), 24000); out['gold claws'] = thin(*part(v1, t1, toes), 3000)
    u = np.linspace(0, 1, 40); P = np.stack([.02 + .20 * np.sin(np.clip(u * 1.5, 0, 1) * np.pi / 2), .22 - .16 * np.clip(u * 1.6, 0, 1) ** 1.3 + .16 * np.clip((u - .68) / .32, 0, 1) ** .8, -.63 + .05 * np.sin(u * 3) + .34 * np.clip((u - .35) / .5, 0, 1)], -1); out['stone tail'] = tube(P, .020 + .010 * np.clip((u - .88) / .08, 0, 1), 10)
    R1 = RayMeshIntersector(trimesh.Trimesh(v1, t1, process=False))
    def chest(x, y): loc, _, _ = R1.intersects_location([[x, y + D[1], .5]], [[0, 0, -1.]], multiple_hits=False); return max(loc[0][2] - D[2], .03) if len(loc) and loc[0][2] < .45 else .09
    nv, nt, g = nemes(chest, .19); up_ = lambda o: (o[0] + D, o[1]); out['gold nemes'] = up_(thin(*part(nv, nt, g), 9000)); out['blue nemes'] = up_(thin(*part(nv, nt, ~g), 8000))
    for k, x in face(b, v, ray).items(): out[k + ' face'] = up_(x)
    keep = ((v[:, 1] > .655) & (np.abs(v[:, 0]) < .12) & (v[:, 1] < .93))[T].all(1); out['gold skin'] = up_(thin(*part(v, T, keep), 12000))
    d = np.sqrt(c[:, 0] ** 2 * .8 + (c[:, 1] - .60) ** 2 * 1.1 + (c[:, 2] - .15) ** 2 * .7); n = np.cross(v1[t1[:, 1]] - v1[t1[:, 0]], v1[t1[:, 2]] - v1[t1[:, 0]]); N = np.zeros_like(v1); [np.add.at(N, t1[:, i], n) for i in range(3)]; N = unit(N)
    for r0, r1, col in ((.12, .150, 'blue'), (.150, .158, 'gold'), (.158, .182, 'red'), (.182, .190, 'gold'), (.190, .216, 'green'), (.216, .224, 'gold'), (.224, .250, 'blue'), (.250, .262, 'gold')):
        s = (d > r0 - .004) & (d < r1 + .004) & (c[:, 2] > -.02) & (c[:, 1] > .2); F = t1[s]; k = np.unique(F); i = np.full(len(v1), -1); i[k] = np.arange(len(k)); out.setdefault(col + ' collar', []).append(thin(v1[k] + N[k] * (.010 if col == 'gold' else .0075), i[F], 1500))
    for k in list(out):
        if isinstance(out[k], list): out[k] = join(out[k])
    print({k: len(x[1]) for k, x in out.items()}, sum(len(x[1]) for x in out.values())); return out
if __name__ == '__main__':
    import bpy; bpy.ops.wm.read_factory_settings(use_empty=True)
    for name, fn, box_ in (('king', king, (1.05, .25)), ('sphinx', sphinx, (1.5, .42))):
        if len(sys.argv) > 1 and name not in sys.argv: continue
        t = time.time(); o = fn(); np.savez(f'out/giza-{name}.npz', **{f'{k}|{n}': x for k, p in o.items() for n, x in zip('vf', p)}); print(round(time.time() - t, 1), 's'); V, F = join(list(o.values())); Q = np.c_[F, F[:, 2]]; muscle.clay(V, human.vnormals(V, Q), Q, f'out/giza-clay-{name}.png', views=(0, -40, -90), size=(560, 760 if name == 'king' else 420), box=box_)
