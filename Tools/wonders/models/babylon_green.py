"""Everything that grows at Babylon, made of few triangles: each leaf is a folded kite (2 triangles), each flower a star of 10. Normals follow the large shape, so that a bush is lit like a bush and not like confetti."""
from orn import *
def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def leafstuff(name='leaf', shine=.42, through=.35):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; n = N(m); b = n.n['Principled BSDF']; c = n('VertexColor', layer_name='c').outputs[0]; a = n.hollow(.22, 4); c = n.mix(n.ramp(a, (.25, .62), (.85, 0.)), c, n.mix(1., c, (.20, .26, .22, 1.), 'MULTIPLY')); n.to(b.inputs['Base Color'], c); b.inputs['Roughness'].default_value = shine; b.inputs['Specular IOR Level'].default_value = .35
    t = n('BsdfTranslucent', {'Color': n.mix(1., c, (1.25, 1.2, .7, 1.), 'MULTIPLY')}); x = n('MixShader', {0: through}); n.to(x.inputs[1], b.outputs[0]); n.to(x.inputs[2], t.outputs[0]); n.to(n.n['Material Output'].inputs[0], x.outputs[0]); MATS[name] = m; return m
GREENS = dict(vine=((.045, .20, .012), (.24, .52, .030)), dark=((.032, .155, .018), (.17, .42, .035)), lime=((.12, .29, .015), (.36, .56, .05)), olive=((.09, .15, .05), (.24, .30, .11)), palm=((.10, .30, .018), (.46, .70, .060)))
FLOWERS = dict(magenta=((.50, .000, .13), (.86, .002, .33)), white=((.88, .84, .74), (.98, .96, .90)), orange=((.95, .15, .004), (1., .36, .012)), pink=((.90, .20, .36), (.98, .48, .56)), violet=((.22, .05, .55), (.42, .18, .80)), red=((.62, .012, .012), (.85, .05, .02)))
class Green:
    def __init__(o, seed=0): o.r = np.random.default_rng(seed); o.V, o.F, o.M, o.C, o.n = [], [], [], [], 0
    def _add(o, v, f, nn, c): o.V.append(v); o.F.append(f + o.n); o.M.append(nn); o.C.append(c); o.n += len(v)
    def leaves(o, at, out, way, size, kind='vine', wide=.42, soft=.75, fold=.16, light=None):
        """at: feet; out: the way the bush faces there; way: where the tips point."""
        r = o.r; n = len(at); at, out, way = np.asarray(at, float), unit(np.asarray(out, float)), unit(np.asarray(way, float)); s = np.broadcast_to(size, n)[:, None]; side = unit(np.cross(way, out + r.normal(0, .28, (n, 3)))); geo = np.cross(side, way); flip = np.sign((geo * out).sum(1, keepdims=True)); flip[flip == 0] = 1; side = side * flip; geo = geo * flip; mid = at + way * s * .42
        v = np.stack([at, mid + side * s * wide + geo * s * fold, at + way * s - geo * s * .10, mid - side * s * wide + geo * s * fold], 1).reshape(-1, 3); i = np.arange(n)[:, None] * 4; f = np.concatenate([i + [0, 1, 2], i + [0, 2, 3]]); nn = np.repeat(unit(out * soft + geo * (1 - soft)), 4, 0); a, b = (np.array(x) for x in GREENS[kind]); t = r.random(n) ** 1.3 if light is None else np.clip(light + r.normal(0, .16, n), 0, 1); c = a + (b - a) * t[:, None]; c = np.repeat(c, 4, 0) * np.tile([.72, 1., 1.12, 1.], n)[:, None]; o._add(v, f, nn, c)
    def flowers(o, at, out, size, kind='magenta', petals=5, cup=.35):
        r = o.r; n = len(at); at, out = np.asarray(at, float), unit(np.asarray(out, float)); z = unit(out + r.normal(0, .35, (n, 3))); x = unit(np.cross(z, r.normal(0, 1, (n, 3)))); y = np.cross(z, x); s = np.broadcast_to(size, n)[:, None] * r.uniform(.8, 1.2, (n, 1)); m = petals * 3; P = [at]
        for k in range(m): a = k * 2 * PI / m; q = (.50, 1., 1.)[k % 3]; a += (0., -.10, .10)[k % 3] * 6 / petals; P.append(at + s * q * (math.cos(a) * x + math.sin(a) * y) + z * s * cup * q)
        v = np.stack(P, 1).reshape(-1, 3); i = np.arange(n)[:, None] * (m + 1); f = np.concatenate([i + [0, 1 + k, 1 + (k + 1) % m] for k in range(m)]); nn = np.repeat(unit(out * .6 + z * .4), m + 1, 0); a, b = (np.array(q) for q in FLOWERS[kind]); c = a + (b - a) * r.random((n, 1)); heart = np.array([1., .80, .25]) if kind in ('white', 'magenta', 'pink', 'violet') else np.array([.5, .1, .01]); c = np.repeat(c[:, None], m + 1, 1); c[:, 0] = c[:, 0] * .35 + heart * .65; c[:, 1::3] *= .62; o._add(v, f, nn, c.reshape(-1, 3))
    def body(o, v, f, out, col): v = np.asarray(v, float); o._add(v, np.asarray(f), unit(np.asarray(out, float)), np.broadcast_to(np.array(col, float), (len(v), 3)).copy())
    def stem(o, pts, r, col, n=5):
        q = Pile().tube(pts, r, n); v = np.concatenate(q.v); c = np.repeat(np.array(pts, float), n, 0); f = [[a, b, c_] for x in q.f for a, b, c_ in zip([x[0]] * (len(x) - 2), x[1:-1], x[2:])]; o.body(v, f, v - c + 1e-6, col)
    def make(o, name, mat=None):
        v, f, nn, c = (np.concatenate(x) for x in (o.V, o.F, o.M, o.C)); x = mesh(name, v, f, mat or leafstuff(), True, None, None, dict(c=c)); x.data.normals_split_custom_set_from_vertices(up(nn).tolist()); return x
def curtain(name, w, L, seed, flower='magenta', rich=.5, kind='vine', strands=None, leaf=.080):
    """Vines that spill over an edge at the origin and hang down in front of the wall (towards +z): longest in the middle, flowers in drifts."""
    g = Green(seed); r = g.r; n = strands or int(w / .034); A, O, W, S, K = [], [], [], [], []; FA, FO = [], []
    for i in range(n):
        u = (i + r.random()) / n * 2 - 1; x0 = u * w / 2; l = L * (1 - .55 * abs(u) ** 1.7) * r.uniform(.50, 1.02); z = r.uniform(.05, .17); m = max(4, int(l / .040)); t = np.linspace(0, 1, m); d = t * (l + .22) - .22; y = np.where(d < 0, .05 - 3.0 * (d + .06) ** 2, .05 - d); zz = np.where(d < 0, d * .9 + z * .6, z * .6 + z * .5 * np.sin(np.clip(d * 3, 0, 1.6))) + .012 * np.sin(d * 9 + i); x = x0 * (1 + .12 * t) + .035 * np.sin(d * 5 + i * 1.7) * t; p = np.stack([x, y, zz], -1)
        if i % 3 == 0: g.stem(p[::3] - [0, 0, .01], .007, (.07, .06, .02), 3)
        s = np.where(np.arange(m) % 2, 1, -1); o_ = np.stack([.35 * s + u * .35, .30 - .25 * t, np.full(m, 1.)], -1); wy = np.stack([s * r.uniform(.3, 1., m), -r.uniform(.45, 1., m), r.uniform(.1, .6, m)], -1); sz = leaf * r.uniform(.75, 1.2, m) * (1 - .35 * t); A.append(p); O.append(o_); W.append(wy); S.append(sz); K.append(np.clip(.25 + .45 * t + .25 * z / .17, 0, 1))
        drift = np.sin(d * 4.2 + x0 * 5 + seed) * .5 + .5; take = r.random(m) < rich * np.clip(.34 + 1.2 * drift * (t + .25), 0, 1.3); q = p[take]; q = q + np.stack([r.normal(0, .025, len(q)), r.normal(0, .02, len(q)), r.uniform(.03, .07, len(q))], -1); FA.append(q); FO.append(o_[take] + [0, .2, 0])
    g.leaves(*(np.concatenate(x) for x in (A, O, W, S)), kind, light=np.concatenate(K)); fa = np.concatenate(FA)
    if len(fa) and flower: g.flowers(fa, np.concatenate(FO), .036 if flower != 'magenta' else .044, flower, 5 if flower != 'magenta' else 3)
    return g.make(name)
def mound(name, r0=(.42, .34, .36), seed=0, flower='white', many=60, kind='vine', leaf=.092, n=520):
    """A round bush standing on the origin."""
    g = Green(seed); r = g.r; i = np.arange(n) + .5; h = 1 - i / n * 1.45; a = i * 2.39996; q = np.sqrt(np.maximum(1 - h ** 2, 0)); d = np.stack([q * np.cos(a), h, q * np.sin(a)], -1); lump = 1 + .16 * np.sin(d[:, 0] * 5 + seed) * np.cos(d[:, 2] * 4 + seed * 2) + .10 * np.sin(d[:, 1] * 7 + d[:, 0] * 6); R = np.array(r0); c = d * R * lump[:, None] * r.uniform(.78, 1.02, (n, 1)) + [0, R[1] * .55, 0]; w = d * .9 + r.normal(0, .5, (n, 3)) + [0, .25, 0]
    b = Pile().ball((0, R[1] * .5, 0), R * .80, 10); v = np.concatenate(b.v); g.body(v, np.array([[x[0], x[k], x[k + 1]] for x in b.f for k in range(1, len(x) - 1)]), v - [0, R[1] * .4, 0], (.012, .035, .010)); g.leaves(c, d + [0, .15, 0], w, leaf * r.uniform(.7, 1.2, n), kind, light=np.clip(.15 + .55 * (d[:, 1] * .5 + .5) + .8 * (lump - 1), 0, 1))
    if many: j = r.choice(np.where(d[:, 1] > -.25)[0], min(many, n // 2), False, p=None); g.flowers(c[j] + d[j] * .035, d[j], .044 if flower != 'magenta' else .050, flower, 5 if flower != 'magenta' else 3)
    return g.make(name)
def roundtree(name, high=1.7, r0=.48, seed=0, fruit='orange', kind='dark', clouds=6):
    """An orange or pomegranate tree: a bare stem and a crown of several round clouds."""
    g = Green(seed); r = g.r; top = high - r0; y = np.linspace(0, top, 7); g.stem(np.stack([.03 * np.sin(y * 3 + seed), y, .03 * np.cos(y * 2.4)], -1), np.linspace(.055, .035, 7), (.14, .085, .045), 7); C = [(np.array([0, top, 0]), r0 * .78)]
    for k in range(clouds): a = k * 2.4 + seed; e = -.15 + .75 * (k / clouds); C.append((np.array([math.cos(a) * r0 * .55, top + r0 * e, math.sin(a) * r0 * .55]), r0 * r.uniform(.42, .58)))
    for c, q in C:
        n = int(1050 * q); i = np.arange(n) + .5; h = 1 - 2 * i / n; a = i * 2.39996; k = np.sqrt(1 - h * h); d = np.stack([k * np.cos(a), h, k * np.sin(a)], -1); p = c + d * q * r.uniform(.86, 1.04, (n, 1)); keep = np.ones(n, bool)
        for c2, q2 in C: keep &= np.linalg.norm(p - c2, axis=1) > q2 * .86
        b = Pile().ball(c, q * .85, 8); v = np.concatenate(b.v); g.body(v, np.array([[x[0], x[m], x[m + 1]] for x in b.f for m in range(1, len(x) - 1)]), v - c, (.010, .030, .010)); p, d = p[keep], d[keep]; all_ = unit(p - [0, top - r0 * .2, 0]); g.leaves(p, d * .6 + all_ * .6, d + r.normal(0, .6, d.shape), r.uniform(.065, .105, len(p)), kind, light=np.clip(.35 + .5 * d[:, 1], 0, 1))
        if fruit: j = r.choice(len(p), max(1, len(p) // 22), False); g.flowers(p[j] + d[j] * .03, d[j], .058, fruit, 5, .5)
    return g.make(name)
def palm(name, high=2.6, seed=0, fronds=30, long=1.05, lean=.12, thick=.085):
    """A date palm: trunk of old leaf bases, arching fronds, hanging dates."""
    g = Green(seed); r = g.r; m = int(high / .085); t = np.linspace(0, 1, m * 2); tr = np.stack([lean * t ** 1.8, high * t, 0 * t], -1); g.stem(tr, thick * (1.18 - .35 * t + .30 * np.exp(-t * 14)) * np.where(np.arange(m * 2) % 2, 1.13, .90), (.20, .125, .065), 9); top = tr[-1] + [0, .03, 0]; L, O, W, S, K = [], [], [], [], []
    for i in range(fronds):
        a = i * 2.39996 + r.normal(0, .15); q = i / (fronds - 1); e = 1.45 - 1.95 * q ** .9 + r.normal(0, .08); l = long * r.uniform(.88, 1.08) * (.72 + .45 * math.sin(PI * min(1, q * .75 + .2))); n = 13; p = [top.copy()]; h = np.array([math.cos(a), 0, math.sin(a)])
        for j in range(n - 1): x = e - (1.25 + .35 * q) * (j / n) ** 1.3; p.append(p[-1] + (h * math.cos(x) + np.array([0, math.sin(x), 0])) * l / (n - 1))
        p = np.array(p); g.stem(p[::2], np.linspace(.020, .005, 7), (.16, .22, .05), 3); k = 27; u = np.linspace(.13, 1., k); c = np.stack([np.interp(u, np.linspace(0, 1, n), p[:, z]) for z in range(3)], -1); tan = unit(np.gradient(c, axis=0)); side = unit(np.cross(tan, [0, 1, 0])); upn = np.cross(side, tan)
        for s in (-1, 1): ll = l * .36 * np.sin(PI * np.clip(u * .80 + .16, 0, 1)) ** .7; w = tan * .75 + s * side * .95 + upn * .25 - np.array([0, .30, 0]) * u[:, None]; L.append(c); O.append(upn * .8 + s * side * .15 + [0, .35, 0] + h * .3); W.append(w); S.append(ll); K.append(np.clip(.78 - .62 * q + .15 * u, 0, 1))
    g.leaves(*(np.concatenate(x) for x in (L, O, W, S)), 'palm', wide=.085, fold=.03, soft=.55, light=np.concatenate(K))
    for i in range(5):
        a = i * 1.257 + .5; b = top + np.array([math.cos(a) * .15, -.20, math.sin(a) * .15]); n = 22; q = b + r.normal(0, 1, (n, 3)) * [.045, .085, .045]; g.stem([top, b + [0, .12, 0], b], .010, (.55, .28, .04), 3); g.flowers(q, q - b + [math.cos(a) * .05, 0, math.sin(a) * .05], .038, 'orange', 3, .6)
    return g.make(name)
def cypress_(name, high=1.9, seed=0):
    g = Green(seed); r = g.r; n = 950; t = ((np.arange(n) + .5) / n) ** .85; a = np.arange(n) * 2.39996; R = high * .105 * np.sin(PI * np.clip(t * .90 + .09, 0, 1)) ** .65 * (1 - .30 * t); R = R * r.uniform(.82, 1.06, n); o = np.stack([np.cos(a), np.full(n, .25), np.sin(a)], -1); p = np.stack([R * np.cos(a), high * (.04 + .93 * t), R * np.sin(a)], -1); b = Pile().lathe([(high * .02, 0), (high * .07, high * .1), (high * .085, high * .35), (high * .05, high * .7), (.005, high * .97)], n=8); v = np.concatenate(b.v); g.body(v, np.array([[x[0], x[m], x[m + 1]] for x in b.f for m in range(1, len(x) - 1)]), v * [1, 0, 1] + [0, .01, 0], (.008, .026, .010)); g.leaves(p, o, o * .45 + [0, 1., 0] + r.normal(0, .18, (n, 3)), high * r.uniform(.045, .075, n), 'dark', wide=.30, light=np.clip(.2 + .5 * np.sin(a * 3 + t * 9) ** 2 * .6 + .2 * t, 0, 1)); return g.make(name)
def fanleaf(name, seed=0, n=9, size=.62):
    """Banana-like great leaves, for the corners."""
    g = Green(seed); r = g.r
    for i in range(n):
        a = i * 2.39996; h = np.array([math.cos(a), 0, math.sin(a)]); s = np.array([-h[2], 0, h[0]]); m = 9; t = np.linspace(0, 1, m); l = size * r.uniform(.8, 1.15); e = 1.35 - .5 * (i / n) - 1.5 * t ** 1.4; c = np.cumsum(np.stack([np.cos(e) * h[0], np.sin(e), np.cos(e) * h[2]], -1), 0) * l / m; w = .17 * l / .62 * np.sin(PI * np.clip((t - .18) / .82, 0, 1)) ** .6 + .006; P = np.concatenate([c - s * w[:, None] + [0, .03, 0], c, c + s * w[:, None] + [0, .03, 0]]); f = [[j + k * m, j + 1 + k * m, j + 1 + (k + 1) * m] for k in (0, 1) for j in range(m - 1)] + [[j + k * m, j + 1 + (k + 1) * m, j + (k + 1) * m] for k in (0, 1) for j in range(m - 1)]; f = np.array(f)[:, ::-1]; col = np.array(GREENS['lime'][0]) * .6 + np.array(GREENS['lime'][1]) * .4 * r.uniform(.6, 1.2); g.body(P, f, np.tile([0, 1, 0], (len(P), 1)) + h * .5, col)
    return g.make(name)
