"""The Hanging Gardens of Babylon: three tiers of tall arcades in lapis-blue glazed brick, a gate between two towers at the head of the grand stair, a pavilion with a stepped golden roof, and over every edge the gardens: vines in flower, palms, cypresses, falls of water from tier to tier into a turquoise pool.
Seven levels, from the ground up (every mesh starts with its level's number):
 1 plinth, basin and the lower arcade   2 first terrace (frieze, battlements), grand stair, winged bulls   3 second arcade and the gate with its towers
 4 second terrace, third arcade and its terrace   5 pavilion, stepped roof, star   6 water: falls, pool, mist, lotus   7 the gardens and the lanterns
Beasts are sculpted in babylon_beasts.py, plants in babylon_green.py."""
from babylon_green import *; import babylon_beasts as beasts
NIGHT = False
# ---------------------------------------------------------------- stuff of Babylon
def glaze(name, stops, mortar=(.012, .030, .10), brick=(.19, .062), rough=.16, coat=.7, bump=.35, tone=.25):
    """Glazed brick: every brick has its own shade out of `stops`."""
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; n = N(m); b = n.n['Principled BSDF']; tc = n('TexCoord'); p = n('SeparateXYZ', {0: tc.outputs['Object']}).outputs; q = n('SeparateXYZ', {0: n('VectorMath', {0: tc.outputs['Normal']}, operation='ABSOLUTE').outputs[0]}).outputs; flat = n.math('GREATER_THAN', q[2], .75); sidew = n.math('GREATER_THAN', q[0], q[1]); u = n.math('ADD', n.math('MULTIPLY', p[0], n.math('SUBTRACT', 1., sidew)), n.math('MULTIPLY', p[1], sidew)); u = n.math('ADD', n.math('MULTIPLY', u, n.math('SUBTRACT', 1., flat)), n.math('MULTIPLY', p[0], flat)); v = n.math('ADD', n.math('MULTIPLY', p[2], n.math('SUBTRACT', 1., flat)), n.math('MULTIPLY', p[1], flat))
    t = n('TexBrick', {'Vector': n('CombineXYZ', {0: u, 1: v}).outputs[0], 'Color1': (0., 0., 0.), 'Color2': (1., 1., 1.), 'Mortar': (.5, .5, .5), 'Scale': 1., 'Mortar Size': .0045, 'Mortar Smooth': .3, 'Bias': 0., 'Brick Width': brick[0], 'Row Height': brick[1]}); k = n('RGBToBW', {0: t.outputs['Color']}).outputs[0]; c = n.ramp(k, *stops); c = n.mix(1., c, n.ramp(n.noise(.9, 4), (.3, 1 - tone), (.7, 1 + tone)), 'MULTIPLY'); c = n.mix(t.outputs['Fac'], c, (*mortar, 1.)); a = n.hollow(.3); c = n.mix(n.ramp(a, (.25, .7), (.85, 0.)), c, n.mix(1., c, (.22, .20, .30, 1.), 'MULTIPLY'))
    h = n.math('SUBTRACT', n.math('ADD', n.math('MULTIPLY', k, .35), n.math('MULTIPLY', n.noise(.05, 3), .30)), t.outputs['Fac']); nb = n('Bump', {'Height': h, 'Strength': bump, 'Distance': .012}); n.to(nb.inputs['Normal'], n('Bevel', {'Radius': .012}, samples=3).outputs[0]); n.to(b.inputs['Base Color'], c); n.to(b.inputs['Normal'], nb.outputs[0]); n.to(b.inputs['Roughness'], n.math('ADD', rough, n.math('MULTIPLY', k, .14))); b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .08; MATS[name] = m; return m
BLUE = lambda: glaze('lapis brick', [(0., (.008, .034, .25)), (.4, (.011, .055, .36)), (.8, (.014, .085, .46)), (1., (.018, .145, .54))])
DEEP = lambda: glaze('night brick', [(0., (.006, .018, .125)), (.6, (.008, .034, .22)), (1., (.012, .060, .30))], tone=.15)
SAND = lambda: glaze('sand brick', [(0., (.50, .29, .12)), (.5, (.66, .42, .19)), (1., (.80, .56, .29))], (.30, .18, .09), rough=.55, coat=0., bump=.5)
TURQ = lambda: stuff('turquoise', (.010, .30, .34), .16, 0., bump=.10, fine=.02, hollow=.6, hollowsize=.15, dirt=(.1, .25, .3), tone=.25, coat=.6)
CREAM = lambda: stuff('cream glaze', (.90, .78, .55), .26, 0., bump=.08, fine=.02, hollow=.75, hollowsize=.18, dirt=(.50, .28, .12), tone=.14, coat=.4)
STONE = lambda: stuff('pale stone', (.86, .70, .48), .48, 0., 'marble_01', 2.0, .7, .12, .02, .75, .3, worn=(.95, .84, .66), rounded=.01, dirt=(.48, .29, .14))
LEAF = lambda: stuff('gold leaf', (1., .58, .13), .24, .80, bump=.08, fine=.04, hollow=.80, hollowsize=.14, dirt=(.40, .14, .03), tone=.10)
def glow(name, colour, day, night): return stuff(name, (1., .7, .4), .6, emit=colour, glow=night if NIGHT else day, hollow=0, bump=0)
LAMP = lambda: glow('lamp', (1., .46, .13), 2.2, 8.)
# ---------------------------------------------------------------- building blocks
def sound(o):
    """All faces look outward (the game and the live page hide backs)."""
    import bmesh
    b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(o.data); b.free(); return o
class Set:
    """Piles by material."""
    MAT = dict(blue=BLUE, deep=DEEP, sand=SAND, gold=LEAF, cream=CREAM, turq=TURQ, stone=STONE, crimson=CRIMSON, ivory=IVORY, lamp=LAMP)
    def __init__(o): o.p = {}
    def __getattr__(o, k):
        if k.startswith('_') or k == 'p': raise AttributeError(k)
        return o.p.setdefault(k, Pile())
    def make(o, name, smooth=True, angle=35): return [sound(p.make(f'{name} {k}', Set.MAT[k](), smooth, angle)) for k, p in o.p.items() if p.n]
def many(objs, places): [copies(x, places) for x in objs]
def rect(w, zf, zb, e=0.): w += e; return [(w, zf + e), (w, zb - e), (-w, zb - e), (-w, zf + e)]
def star(o, c, r, turn=0., n=12, h=.35):
    """A flat flower for the tile bands: n petals of 4 triangles and a boss."""
    R = np.array([[math.cos(turn), 0, math.sin(turn)], [0, 1, 0], [-math.sin(turn), 0, math.cos(turn)]]); V, F = [], []
    for i in range(n): a = i * 2 * PI / n; b = PI / n * .86; p = lambda q, x, z: [q * math.sin(a + x), q * math.cos(a + x), z]; k = len(V); V += [p(.22 * r, 0, 0), p(.78 * r, -b, 0), p(r, 0, 0), p(.78 * r, b, 0), p(.68 * r, 0, r * h * .6)]; F += [[k, k + 1, k + 4], [k + 1, k + 2, k + 4], [k + 2, k + 3, k + 4], [k + 3, k, k + 4]]
    o.add(np.array(V) @ R.T + np.array(c, float), F); return o
def boss(o, c, r, turn=0.):
    s, k = math.sin(turn), math.cos(turn); m = 8; R = np.array([[k, 0, s], [0, 1, 0], [-s, 0, k]]); V = [[r * math.sin(i * 2 * PI / m), r * math.cos(i * 2 * PI / m), 0] for i in range(m)] + [[.6 * r * math.sin(i * 2 * PI / m), .6 * r * math.cos(i * 2 * PI / m), r * .5] for i in range(m)]; o.add(np.array(V) @ R.T + np.array(c, float), [[i, (i + 1) % m, m + (i + 1) % m, m + i] for i in range(m)] + [list(range(m, 2 * m))])
def petals(cream, gold, c, r, turn=0., n=12): star(cream, c, r, turn, n); s, k = math.sin(turn), math.cos(turn); boss(gold, np.array(c) + np.array([s, 0, k]) * r * .06, r * .30, turn)
def ring(o, c, r, t, a0=0., a1=PI, n=14, leg=0., m=6):
    a = np.linspace(a0, a1, n); p = np.stack([c[0] + r * np.cos(a), c[1] + r * np.sin(a), np.full(n, c[2])], -1)
    if leg: p = np.concatenate([[[c[0] + r, c[1] - leg, c[2]]], p, [[c[0] - r, c[1] - leg, c[2]]]])
    o.tube(p, t, m, side=(0, 0, 1))
def arch(w, h, ow, oh, deep=.5, S=None, col=True, back=True, lamp=True):
    """One bay of an arcade, middle at x = 0, face at z = 0: lapis wall with a tall arch, a ring of cream and turquoise voussoirs, gold rims, a slim gold-capped column on its left edge, a lantern in the arch."""
    S = S or Set(); r = ow / 2; y = oh - r; k = 16; a = np.linspace(0, PI, k + 1); o = [(-w / 2, 0), (-r, 0)] + [(-r * math.cos(x), y + r * math.sin(x)) for x in a] + [(r, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)]; S.blue.plate(o, deep, (0, 0, -deep)); t = min(.135, (w - ow) / 2 - .045)
    for i in range(11): b0, b1 = (PI * (i + e) / 11 for e in (.03, .97)); q = [(R * math.cos(b), y + R * math.sin(b)) for R, b in ((r + .012, b0), (r + t, b0), (r + t, (b0 + b1) / 2), (r + t, b1), (r + .012, b1), (r + .012, (b0 + b1) / 2))]; (S.turq if i % 2 else S.cream).plate(q, .045, (0, 0, -.004), .012)
    for s in (-1, 1):
        n = max(4, round(y / .20))
        for i in range(n): (S.turq if i % 2 else S.cream).box((s * (r + t * .5 + .006), (i + .5) * y / n, .018), (t - .012, y / n - .012, .046), .012)
    ring(S.gold, (0, y, .022), r, .020, leg=y, m=5, n=13); ring(S.gold, (0, y, .016), r + t + .012, .020, leg=y, m=5, n=13)
    for s in (-1, 1): petals(S.cream, S.gold, (s * (w / 2 - .125) if w - ow > .30 else s * (w / 2 - .10), h - .15, .006), min(.095, (w - ow) * .28), 0., 10)
    if back: S.sand.box((0, h / 2, -deep - .03), (w, h, .06)); ring(S.gold, (0, y - .12, -deep + .01), r * .62, .018, leg=y - .12, m=5, n=11); S.crimson.plate([(-r * .6, 0), (r * .6, 0)] + [(r * .6 * math.cos(x), y - .12 + r * .6 * math.sin(x)) for x in np.linspace(0, PI, 10)], .012, (0, 0, -deep + .001))
    if lamp: lantern(S, (0, oh - .30, -.20), .085)
    if col: slim(S, (-w / 2, 0, .035), h, .062)
    return S
def lantern(S, c, r):
    x, y, z = c; S.lamp.lathe([(r * .55, -r * 1.1), (r * .86, -r * .5), (r * .86, r * .5), (r * .5, r * 1.1)], c, 8); S.gold.tube([(x, y + r * 1.2, z), (x, y + .32, z)], .008, 4); S.gold.lathe([(r * .3, r * 1.75), (r * 1.05, r * 1.05), (r * 1.05, r * .9), (r * .4, r * .9)], c, 8); S.gold.lathe([(.01, -r * 1.75), (r * .7, -r * 1.2), (r * .7, -r * 1.0), (r * .3, -r * 1.0)], c, 8)
    for i in range(6): a = i * PI / 3; S.gold.tube([(x + r * .95 * math.sin(a), y + h * r, z + r * .95 * math.cos(a)) for h in (-1.0, 0, .95)], .011, 4)
def slim(S, c, h, r):
    """Engaged column, cheap: cream shaft, gold foot, bands and palm-leaf head."""
    S.gold.lathe([(r * 1.7, 0), (r * 1.7, r * .9), (r * 1.15, r * 1.5), (r * 1.0, r * 1.6)], c, 10); S.cream.lathe([(r, r * 1.5), (r * .95, h * .5), (r * .88, h - r * 4.2)], c, 12, cap=False)
    for y in (h * .36, h - r * 4.6): S.gold.lathe([(r * 1.0, y - r * .45), (r * 1.22, y), (r * 1.0, y + r * .45)], c, 10, cap=False)
    S.gold.lathe([(r * .92, h - r * 4.2), (r * 1.15, h - r * 3.2), (r * 1.55, h - r * 2.0), (r * 2.05, h - r * 1.1), (r * 1.75, h - r * .9)], c, 16, flute=lambda a, y: 1 + .09 * np.cos(a * 8)); S.turq.box((c[0], h - r * .45, c[2]), (r * 3.6, r * .9, r * 3.0), .01)
def merlon(s=1., d=.17):
    """The stepped tooth of a Babylonian wall, rising to a point: lapis, a cream inlay, a gold edge and tip."""
    S = Set(); W, H = .36 * s, .46 * s; st = [(-.5, 0), (.5, 0), (.5, .34), (.34, .34), (.34, .60), (.18, .60), (.18, .84), (-.18, .84), (-.18, .60), (-.34, .60), (-.34, .34), (-.5, .34)]; q = lambda k, o=0: [(x * W * k, y * H * (k * .5 + .5) + o) for x, y in st]; S.blue.plate(q(1.), d, (0, 0, -d / 2), .008)
    for z, t in ((d / 2 - .003, 0), (-d / 2 + .003, PI)): S.cream.moved(Pile().plate([(x, y) for x, y in q(.50, .045 * s)], .016, (0, 0, 0), .006), (0, 0, z), t); S.gold.moved(Pile().plate([(0, .15 * s), (.055 * s, .215 * s), (0, .28 * s), (-.055 * s, .215 * s)], .016, (0, 0, .012), .008), (0, 0, z), t)
    for sx in (-1, 1):
        for x0, x1, y in ((.5, .34, .34), (.34, .18, .60)): S.gold.box((sx * (x0 + x1) / 2 * W, y * H + .010, 0), ((x0 - x1) * W + .02, .020, d + .025))
    S.gold.box((0, .84 * H + .010, 0), (.36 * W + .02, .022, d + .025)); S.gold.add([(-.15 * W, .86 * H, -d * .4), (.15 * W, .86 * H, -d * .4), (.15 * W, .86 * H, d * .4), (-.15 * W, .86 * H, d * .4), (0, 1.16 * H, 0)], [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]]); return S
BAND = .50
def band(S, path, y, closed=True):
    """The frieze over the arches: gold, a dark lapis field for the lions, gold, a cream row with rosettes, a gold lip. 0 to BAND + .24 high."""
    P = lambda h: [(q[0], h, q[1]) for q in path]; S.deep.sweep([(0, -.02), (.045, -.02), (.045, BAND), (0, BAND)], P(y), closed); S.gold.sweep([(.04, 0), (.085, .0), (.095, .025), (.085, .05), (.04, .05)], P(y), closed); S.gold.sweep([(.04, 0), (.085, 0), (.095, .02), (.085, .04), (.04, .04)], P(y + BAND - .04), closed); S.cream.sweep([(0, 0), (.09, 0), (.10, .14), (0, .14)], P(y + BAND), closed); S.turq.sweep([(0, 0), (.13, .0), (.15, .035), (0, .035)], P(y + BAND + .14), closed); S.gold.sweep([(0, 0), (.16, 0), (.20, .03), (.20, .075), (.17, .085), (0, .085)], P(y + BAND + .175), closed)
    p = [np.array(q, float) for q in path]
    for a, b in zip(p, p[1:] + (p[:1] if closed else [])):
        L = np.linalg.norm(b - a); d = (b - a) / L; nn = np.array([-d[1], d[0]]); t = math.atan2(nn[0], nn[1]); n = max(1, round(L / .17))
        for i in range(n): c = a + d * (i + .5) * L / n + nn * .097; star(S.turq if i % 2 else S.gold, (c[0], y + BAND + .07, c[1]), .060, t, 6, .5)
LIONS, BULLS, TEETH = [], [], []
def tier(level, w, zf, zb, y, h, bw, ow, oh, n_front, skip=(), falls=(), pylon=.42, d=.5, side=None):
    """A storey: bays on four sides, corner pylons, frieze, battlements, deck. skip: bays left out in front (the stair or the gate); falls: bays that are plain wall with a lion's mouth for the water."""
    H = h - BAND - .26; A = arch(bw, H, ow, oh, d).make(f'{level} arch'); pl = []; fw = []; X = (np.arange(n_front) - (n_front - 1) / 2) * bw; assert abs(n_front * bw / 2 + pylon - w) < .03, (n_front * bw / 2 + pylon, w)
    for i, x in enumerate(X):
        pl.append(((x, y, zb), PI, 1))
        if i in falls: fw.append(x)
        elif i not in skip: pl.append(((x, y, zf), 0, 1))
        if i not in skip and i not in falls: LIONS.append(((x, y + H + .065, zf + .045), 0, .42, x < 0))
        if i not in skip: (LIONS.append(((x, y + H + .065, zb - .045), PI, .42, i % 4 == 0)) if i % 2 == 0 else None)
    D = zf - zb - 2 * pylon; m = round(D / bw); sz = D / m / bw
    for j in range(m):
        z = zb + pylon + (j + .5) * D / m
        for s in (-1, 1): pl.append(((s * w, y, z), s * PI / 2, (sz, 1, 1))); LIONS.append(((s * (w + .045), y + H + .065, z), s * PI / 2, .42, s > 0))
    many(A, pl); S = Set()
    if fw:
        F = Set(); F.blue.box((0, H / 2, -d / 2), (bw, H, d)); k = bw * .36; F.turq.plate([(-k, 0), (k, 0), (k, H - .55)] + [(k * math.cos(a), H - .55 + k * math.sin(a)) for a in np.linspace(0, PI, 14)[1:-1]] + [(-k, H - .55)], .02, (0, 0, -.002)); ring(F.gold, (0, H - .55, .022), k, .026, leg=H - .55, n=17); [petals(F.cream, F.gold, (q * k * .72, yy, .015), .07, 0, 8) for q in (-1, 1) for yy in np.linspace(.3, H - .75, 5)]; slim(F, (-bw / 2, 0, .035), H, .062); many(F.make(f'{level} fall wall'), [((x, y, zf), 0, 1) for x in fw])
    c = .5 if d > .3 else d; S.sand.box((0, y + H / 2, (zf + zb) / 2), (2 * w - 2 * d - .1, H, zf - zb - 2 * d - .1)); S.sand.box((0, y + H + (h - H) / 2 - .02, (zf + zb) / 2), (2 * w, h - H - .04, zf - zb))
    for s in (-1, 1):
        for z in (zf - pylon / 2, zb + pylon / 2): S.blue.box((s * (w - pylon / 2), y + H / 2, z), (pylon + .10, H, pylon + .10), .012); S.gold.box((s * (w - pylon / 2), y + .06, z), (pylon + .16, .12, pylon + .16), .02); [S.gold.box((s * (w - pylon / 2), y + q, z), (pylon + .14, .035, pylon + .14), .01) for q in (H * .33, H * .66, H - .03)]
        for zz, t in ((zf + .05, 0), (zb - .05, PI)):
            for q in (.5, 1.5, 2.5): petals(S.cream, S.gold, (s * (w - pylon / 2), y + H * q / 3, zz), pylon * .32, t, 12)
        for q in (.5, 1.5, 2.5): petals(S.cream, S.gold, (s * (w + .05), y + H * q / 3, zf - pylon / 2), pylon * .32, s * PI / 2, 12); petals(S.cream, S.gold, (s * (w + .05), y + H * q / 3, zb + pylon / 2), pylon * .32, s * PI / 2, 12)
    gap = [X[i] for i in skip]; path = rect(w, zf, zb)
    if gap: g = max(gap) + bw / 2; path = [(g, zf), *path, (-g, zf)]
    band(S, path, y + H, not gap); top = y + h; S.stone.box((0, top - .03, (zf + zb) / 2), (2 * w - .1, .06, zf - zb - .1)); S.make(f'{level} tier')
    for i, (a, b) in enumerate(zip(path, path[1:] + ([] if gap else path[:1]))):
        a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); u = (b - a) / L; nn = np.array([-u[1], u[0]]); n = max(1, round(L / .46))
        for j in range(n): q = a + u * (j + .5) * L / n + nn * .07; TEETH.append(((q[0], top, q[1]), math.atan2(nn[0], nn[1]), 1.))
    return top
T = [dict(w=5.0, zf=2.45, zb=-4.9, y=.28, h=2.95, bw=.916, ow=.60, oh=1.93, n_front=10, skip=(3, 4, 5, 6), falls=(1, 8)), dict(w=3.86, zf=.95, zb=-4.45, y=3.23, h=2.55, bw=.86, ow=.56, oh=1.55, n_front=8, skip=(2, 3, 4, 5), falls=(0, 7)), dict(w=2.72, zf=-.50, zb=-4.0, y=5.78, h=2.10, bw=.77, ow=.50, oh=1.15, n_front=6, falls=(0, 5), pylon=.41)]
TOP = [t['y'] + t['h'] for t in T]
# ---------------------------------------------------------------- parts
def plinth():
    S = Set(); S.stone.box((0, .09, 0), (10.5, .18, 10.3), .03); S.stone.box((0, .23, -1.15), (10.2, .10, 7.6), .02); S.turq.sweep([(0, 0), (.02, 0), (.02, .06), (0, .06)], [(x, .06, z) for x, z in rect(5.25, 5.15, -5.15)], True)
    for s in (-1, 1):  # basins each side of the stair, rim of tiles
        x0, x1, z0, z1 = 1.72, 5.06, 2.55, 4.98; p = [(s * x1, z1), (s * x1, z0), (s * x0, z0), (s * x0, z1)]; p = p if s > 0 else p[::-1]; c = [(x, .18, z) for x, z in p]; S.cream.sweep([(0, 0), (0, .30), (-.20, .30), (-.20, 0)], c, True); S.gold.sweep([(.0, .27), (.03, .275), (.03, .315), (-.02, .33), (-.18, .33), (-.22, .315), (-.22, .27)], c, True); S.blue.sweep([(.0, .03), (.012, .03), (.012, .25), (0, .25)], c, True)
        for a, b, t in (((s * x0, z1), (s * x1, z1), 0), ((s * x1, z0), (s * x1, z1), s * PI / 2)):
            a, b = np.array(a), np.array(b); n = round(np.linalg.norm(b - a) / .27); nn = np.array([math.sin(t), math.cos(t)]); [petals(S.cream, S.gold, (*(a + (b - a) * (i + .5) / n + nn * .012)[:1], .32, (a + (b - a) * (i + .5) / n + nn * .012)[1]), .088, t, 10) for i in range(n)]
    S.make('1 plinth')
def stair():
    S = Set(); y0, y1, z0, z1, w = .18, TOP[0], 5.05, 1.95, 2.3; n = 20; r, t = (y1 - y0) / n, (z0 - z1) / n
    for i in range(n): z = z0 - i * t; y = y0 + (i + 1) * r; S.stone.box((0, (y0 + y) / 2 - .05 * (i > 0), z - t / 2 - .15), (w, y - y0 + .1 * (i > 0), t + .30), .012); S.blue.box((0, y - r / 2 - .005, z + .003), (1.24, r * .62, .012)); [S.gold.box((s * .66, y - r / 2 - .005, z + .004), (.05, r * .62, .016), .004) for s in (-1, 1)]; [star(S.gold if k % 2 else S.cream, (x, y - r / 2 - .005, z + .009), r * .27, 0, 8) for k, x in enumerate(np.linspace(-.5, .5, 7))]; S.gold.box((0, y - .012, z + .006), (w, .018, .02), .004)
    S.sand.box((0, y1 / 2, 1.55), (w + 1., y1 - .1, 1.6)); S.stone.box((0, y1 - .03, 1.5), (3.5, .06, 1.2), .01)
    for s in (-1, 1):  # cheek walls that step down, a lion on each block
        for k in range(4):
            a, b = z0 + .02 - k * .78, z0 + .02 - (k + 1) * .78; h = y0 + (k + 1) * (y1 - y0) / 4 + .30 - y0; x = s * (w / 2 + .20); S.blue.box((x, y0 + h / 2, (a + b) / 2), (.40, h, a - b), .01); S.cream.box((x, y0 + h + .03, (a + b) / 2), (.46, .07, a - b + .05), .015); S.gold.box((x, y0 + h + .085, (a + b) / 2), (.50, .05, a - b + .09), .015); S.gold.box((x, y0 + h - .03, (a + b) / 2), (.43, .03, a - b + .02), .008)
            petals(S.cream, S.gold, (x, y0 + h - .22, a + .006), .135, 0, 12); 
    S.make('2 stair')
def gate():
    """Two towers and an arch, as at the Ishtar Gate: rows of bulls and lions, gold bands, higher battlements."""
    y, h, zf, zb = TOP[0], 3.05, 1.42, .30; S = Set(); tw = 1.04; cx = 1.22
    for s in (-1, 1):
        x = s * cx; S.blue.box((x, y + h / 2, (zf + zb) / 2), (tw, h, zf - zb), .015); R = lambda e=0.: [(x + tw / 2 + e, zf + e), (x + tw / 2 + e, zb - e), (x - tw / 2 - e, zb - e), (x - tw / 2 - e, zf + e)]; P = lambda yy: [(a, yy, b) for a, b in R()]
        S.gold.sweep([(0, 0), (.07, 0), (.07, .10), (.03, .14), (0, .14)], P(y), True); S.cream.sweep([(0, 0), (.025, 0), (.025, .15), (0, .15)], P(y + .14), True); [S.gold.sweep([(0, 0), (.035, 0), (.045, .02), (.035, .04), (0, .04)], P(y + q), True) for q in (.29, 1.06, 1.83, 2.50)]
        for q in np.linspace(-.42, .42, 6): star(S.turq, (x + q, y + .215, zf + .026), .055, 0, 8, .5)
        S.cream.sweep([(0, 0), (.05, 0), (.06, .16), (0, .16)], P(y + 2.54), True); S.turq.sweep([(0, 0), (.09, .0), (.11, .04), (0, .04)], P(y + 2.70), True); S.gold.sweep([(0, 0), (.12, 0), (.17, .04), (.17, .09), (.13, .10), (0, .10)], P(y + 2.74), True); S.blue.sweep([(0, 0), (.10, 0), (.10, .21), (0, .21)], P(y + 2.84), True)
        for q in np.linspace(-.40, .40, 5): petals(S.gold, S.cream, (x + q, y + 2.62, zf + .056), .075, 0, 8)
        for q in (-.30, 0, .30): palmette(S.gold, (x + q, y + 1.95, zf + .005), .40 if q == 0 else .32, 0, 7)
        BULLS.append(((x, y + .36, zf + .004), 0, .60, s < 0)); LIONS.append(((x, y + 1.13, zf + .004), 0, .62, s < 0)); BULLS.append(((s * (cx + tw / 2 + .004), y + .36, (zf + zb) / 2), s * PI / 2, .60, s > 0)); LIONS.append(((s * (cx + tw / 2 + .004), y + 1.13, (zf + zb) / 2), s * PI / 2, .62, s > 0))
        for q in (-.37, 0, .37): TEETH.append(((x + q, y + h, zf - .02), 0, .88)); TEETH.append(((x + q, y + h, zb + .02), PI, .88))
        for q in (.37,): [TEETH.append(((x + e * (tw / 2 - .0), y + h, (zf + zb) / 2), e * PI / 2, .88)) for e in (-1, 1)]
    # the arch between
    w, oh, hh, zz = 2 * (cx - tw / 2), 1.92, 2.52, 1.16; r = .48; A = [(-w / 2, 0), (-r, 0)] + [(-r * math.cos(a), oh - r + r * math.sin(a)) for a in np.linspace(0, PI, 25)] + [(r, 0), (w / 2, 0), (w / 2, hh), (-w / 2, hh)]; S.blue.plate(A, 1.0, (0, y, zz - 1.0))
    for i in range(17): b0, b1 = (PI * (i + e) / 17 for e in (.03, .97)); S_ = S.turq if i % 2 else S.cream; S_.plate([(R * math.cos(b), oh - r + R * math.sin(b)) for R, b in ((r + .015, b0), (r + .19, b0), (r + .19, b1), (r + .015, b1))], .05, (0, y, zz - .004), .012)
    ring(S.gold, (0, y + oh - r, zz + .03), r, .032, leg=oh - r, n=25, m=8); ring(S.gold, (0, y + oh - r, zz + .03), r + .205, .026, n=25, m=8); S.gold.box((0, y + hh - .02, zz - .3), (w, .05, .72), .01); S.cream.box((0, y + hh + .07, zz - .3), (w, .14, .68)); S.gold.box((0, y + hh + .17, zz - .3), (w, .06, .80), .01); [petals(S.gold, S.turq, (q, y + hh + .07, zz + .045), .06, 0, 8) for q in np.linspace(-.55, .55, 7)]; [TEETH.append(((q, y + hh + .20, zz - .03), 0, .8)) for q in (-.45, -.15, .15, .45)]
    # steps that go on inside, a warm glow behind
    S.sand.box((0, y + hh / 2, zb - .35), (w + .2, hh, .1))
    for i in range(6): S.stone.box((0, y + .07 * (i + 1), zz - .2 - .15 * i), (.96, .14 * (i + 1), .16), .01)
    S.lamp.plate([(-.40, 0), (.40, 0)] + [(.40 * math.cos(a), 1.35 + .40 * math.sin(a)) for a in np.linspace(0, PI, 14)], .01, (0, y, zb - .29)); lantern(S, (0, y + 1.52, zz - .25), .13)
    S.make('3 gate'); bx = Set(); bx.sand.box((0, y + 1.2, -.72), (3.4, 2.5, .6)); bx.make('3 gate back')
def pavilion():
    y, w, zf, zb = TOP[2], 1.62, -1.20, -3.50; S = Set(); S.cream.box((0, y + .06, (zf + zb) / 2), (2 * w + .3, .12, zf - zb + .3), .02); S.gold.box((0, y + .13, (zf + zb) / 2), (2 * w + .2, .04, zf - zb + .2), .01); y += .15; h = 1.72; c, g, t = Pile(), Pile(), Pile(); r = .105; 
    c.lathe([(r * 1.0, .16), (r * 1.0, h * .5), (r * .86, h - .36)], n=48, flute=flutes(12, .10)); g.lathe([(r * 1.7, 0), (r * 1.75, .06), (r * 1.35, .10), (r * 1.4, .14), (r * 1.1, .18)], n=24); [g.lathe([(r * .95, q - .035), (r * 1.2, q), (r * .95, q + .035)], n=20, cap=False) for q in (h * .30, h * .36, h - .37)]; g.lathe([(r * .9, h - .36), (r * 1.1, h - .2), (r * 1.6, h - .06)], n=20)
    for k, (m, hh, o_) in enumerate(((7, .20, .9), (7, .30, 1.1))):
        for i in range(m): a = (i + .5 * k) * 2 * PI / m; leaf_curl(g, (r * .9 * math.sin(a), h - .34, r * .9 * math.cos(a)), a, r * .48, hh, r * o_, n=6)
    t.box((0, h - .02, 0), (r * 3.6, .08, r * 3.6), .01); C = [sound(c.make('5 column cream', CREAM())), g.make('5 column gold', LEAF()), sound(t.make('5 column turquoise', TURQ()))]; xs = (-w + .14, -.62, .62, w - .14); zs = (zf - .14, (zf + zb) / 2, zb + .14); many(C, [((x, y, z), 0, 1) for x in xs for z in zs if not (abs(x) < 1 and z == zs[1])])
    S.crimson.box((0, y + h / 2, zb + .5), (2.3, h, .06)); S.lamp.ball((0, y + .95, zb + .78), .22, 16)  # the golden tree of life before a crimson wall
    palmette(S.gold, (0, y + .35, zb + .90), 1.0, 0, 11); S.gold.lathe([(.26, 0), (.26, .08), (.10, .14), (.07, .45)], (0, y, zb + .92), 16); [S.crimson.tube([(s * (w - .30), y + h, zf - .22), (s * (w - .22), y + h * .6, zf - .2), (s * (w - .14), y + h * .32, zf - .24), (s * (w - .20), y + .05, zf - .24)], [.13, .09, .045, .10], 10, flat=.5) for s in (-1, 1)]
    y += h; path = rect(w, zf, zb); P = lambda q, e=0: [(a, q, b) for a, b in rect(w, zf, zb, e)]; S.deep.box((0, y + .22, (zf + zb) / 2), (2 * w, .44, zf - zb)); S.gold.sweep([(0, 0), (.06, 0), (.07, .03), (.06, .06), (0, .06)], P(y), True); S.cream.sweep([(0, 0), (.07, 0), (.09, .12), (0, .12)], P(y + .38), True); S.gold.sweep([(0, 0), (.12, 0), (.18, .04), (.18, .09), (.14, .11), (0, .11)], P(y + .50), True)
    for s, t_, L in ((1, 0, w), (-1, PI, w)): [petals(S.cream, S.gold, (q, y + .22, zf + .005 if t_ == 0 else zb - .005), .115, t_, 12) for q in np.linspace(-w + .2, w - .2, 11) if t_ or abs(q) > .8]; [petals(S.cream, S.gold, (s * (w + .005), y + .22, q), .115, s * PI / 2, 12) for q in np.linspace(zb + .2, zf - .2, 8)]
    winged(S.gold, S.turq, (0, y + .30, zf + .10), 1.25); y += .61; 
    for a, b in zip(path, path[1:] + path[:1]):
        a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); u = (b - a) / L; nn = np.array([-u[1], u[0]]); n = round(L / .40); [TEETH.append(((*(a + u * (j + .5) * L / n + nn * .05)[:1], y, (a + u * (j + .5) * L / n + nn * .05)[1]), math.atan2(nn[0], nn[1]), .78)) for j in range(n)]
    zc = (zf + zb) / 2
    for k, (e, hh) in enumerate(((1.10, .34), (.80, .30), (.50, .28))):  # a small ziggurat of blue and gold on the roof
        S.blue.box((0, y + hh / 2, zc), (2 * e, hh, 2 * e * .86), .01); S.gold.box((0, y + hh - .01, zc), (2 * e + .09, .06, 2 * e * .86 + .09), .02); n = round(e / .13); [petals(S.cream, S.gold, (q, y + hh * .46, zc + e * .86 + .005), .09, 0, 10) for q in np.linspace(-e + .13, e - .13, n)]; [petals(S.cream, S.gold, (s * (e + .005), y + hh * .46, zc + q * .86), .09, s * PI / 2, 10) for q in np.linspace(-e + .13, e - .13, n) for s in (-1, 1)]; y += hh
    S.gold.lathe([(.30, 0), (.32, .05), (.22, .10), (.26, .16), (.12, .24), (.06, .34), (.10, .40), (.05, .46)], (0, y, zc), 24); ishtar(S.gold, S.turq, (0, y + 1.05, zc), .74); S.make('5 pavilion')
def ishtar(g, t, c, r):
    """The eight-rayed star of Ishtar in a ring, both sides alike."""
    for i in range(8):
        a = i * PI / 4; u, v = np.array([math.sin(a), math.cos(a), 0]), np.array([math.cos(a), -math.sin(a), 0]); R = r * (1.0 if i % 2 == 0 else .80); p = lambda q, x, z: np.array(c) + u * q + v * x + np.array([0, 0, z]); w = r * .20; V = [p(r * .12, 0, .075), p(R * .45, w, 0), p(R, 0, 0), p(R * .45, -w, 0), p(R * .45, 0, .07), p(r * .12, 0, -.075), p(R * .45, 0, -.07)]; g.add(V, [[0, 4, 1], [1, 4, 2], [2, 4, 3], [3, 4, 0], [5, 1, 6], [1, 2, 6], [2, 3, 6], [3, 5, 6]])
    a = np.linspace(0, 2 * PI, 49); g.tube(np.stack([c[0] + r * .74 * np.sin(a), c[1] + r * .74 * np.cos(a), np.full(49, c[2])], -1), .042, 8, side=(0, 0, 1)); [g.ball((c[0] + r * 1.0 * math.sin(b), c[1] + r * 1.0 * math.cos(b), c[2]), .050, 8) for b in np.arange(8) * PI / 4 + PI / 8]; t.ball(c, (r * .17, r * .17, .11), 14)
def winged(g, t, c, s):
    """The winged sun over the gate of the pavilion."""
    q = Pile()
    for h in (-1, 1):
        for row, (n, L, w, dy) in enumerate(((10, .98, .050, -.02), (8, .68, .044, .03), (6, .40, .040, .07))):
            for i in range(n): a = -.50 + .62 * i / (n - 1); root = np.array([h * .12, dy + .05 * i / n, .02 * row]); l = L * (.60 + .40 * i / (n - 1)); feather(q, root, root + [h * math.cos(a) * l, math.sin(a) * l * .8, .015 * row], w, 6)
    for i in range(5): feather(q, (0, -.05, .01), ((i - 2) * .09, -.34, .02), .045, 6)
    q.tube(np.stack([.155 * np.sin(np.linspace(0, 2 * PI, 25)), .155 * np.cos(np.linspace(0, 2 * PI, 25)), np.full(25, .05)], -1), .03, 6, side=(0, 0, 1)); g.moved(q, c, 0, s); t.ball((c[0], c[1], c[2] + .05 * s), (.13 * s, .13 * s, .07 * s), 14)
def animals():
    small = lambda: beasts.lion_relief(1100, 560)
    for nm, f, where in (('small lion', small, [q for q in LIONS if q[2] < .5]), ('lion', beasts.lion_relief, [q for q in LIONS if q[2] > .5]), ('bull', beasts.bull_relief, BULLS)):
        d = f(); o = [mesh(f'2 {nm}', *d['body'], LEAF()), mesh(f'2 {nm} mane', *d['mane'], CREAM())]
        for flip in (0, 1):
            pl = [(at, t, (s * (-1 if flip else 1), s, s)) for at, t, s, l in where if bool(l) == bool(flip)]
            if flip: o2 = [x.copy() for x in o]; [bpy.context.scene.collection.objects.link(x) for x in o2]; many(o2, pl)
            else: many(o, pl)
    many(merlon().make('2 merlon'), TEETH); d = beasts.guardian(20000, 11000); G, L = beasts.guard_gold(); o = [mesh('2 guard body', *d['body'], IVORY()), mesh('2 guard face', *d['face'], IVORY()), mesh('2 guard hair', *d['hair'], LAPIS()), sound(G.make('2 guard gold', LEAF())), sound(L.make('2 guard lapis', LAPIS()))]; S = Set(); pl = []
    for s in (-1, 1): S.cream.box((s * 2.24, .46, 4.18), (.98, .62, 2.05), .03); S.gold.box((s * 2.24, .80, 4.18), (1.06, .07, 2.13), .02); S.gold.box((s * 2.24, .30, 4.18), (1.05, .05, 2.12), .02); [petals(S.turq, S.gold, (s * 2.24 + q, .55, 5.208), .11, 0, 12) for q in (-.33, 0, .33)]; [petals(S.turq, S.gold, (s * 2.733, .55, 4.18 + q), .11, s * PI / 2, 12) for q in np.linspace(-.85, .85, 6)]; pl.append(((s * 2.24, .83, 4.62), 0, (.86, .86, .78)))
    S.make('2 pedestal'); many(o, pl)
VIEWS = dict(front=((-2.6, 4.3, 30.0), (0, 5.85, 0), 27.5), hero=((-7.4, 2.7, 18.2), (-.25, 5.75, 0), 38), lion=((-4.4, 4.5, 9.0), (-1.95, 4.28, 1.3), 25), side=((-21., 9., 13.), (0, 4.9, -.5), 32), back=((14., 9., -24.), (0, 5.2, -.5), 32))
def wonder(): plinth(); [tier(i + 1 + (i > 0), **t) for i, t in enumerate(T)]; stair(); gate(); pavilion(); animals(); waters(); gardens(); lamps()
def count(tag):
    M = [x for x in bpy.data.objects if x.type == 'MESH']; f = lambda m: sum(len(p.vertices) - 2 for p in m.polygons); d = {x.data.name: f(x.data) for x in M}; print(tag, 'with copies', sum(d[x.data.name] for x in M), 'different', sum(d.values()), 'objects', len(M), flush=True); return d
def build(look='living', land=True):
    LIONS.clear(); BULLS.clear(); TEETH.clear(); wonder(); d = count('triangles of the wonder:')
    if os.environ.get('TELL'): print(sorted(((n * sum(1 for x in bpy.data.objects if x.type == 'MESH' and x.data.name == k), n, k) for k, n in d.items()), reverse=True)[:22])
    if land: setting()
# ---------------------------------------------------------------- water
def waterstuff():
    if 'pool' in MATS: return MATS['pool'], MATS['fall'], MATS['mist'], MATS['foam']
    R = []
    m = bpy.data.materials.new('pool'); m.use_nodes = True; n = N(m); b = n.n['Principled BSDF']; w = n.noise(.55, 3); c = n.ramp(w, (.3, (.002, .20, .23)), (.7, (.010, .42, .42))); n.to(b.inputs['Base Color'], c); b.inputs['Roughness'].default_value = .035; b.inputs['Coat Weight'].default_value = .5; b.inputs['Coat Roughness'].default_value = .02; n.to(b.inputs['Normal'], n('Bump', {'Height': n.noise(.16, 3, dist=.8), 'Strength': .22, 'Distance': .03}).outputs[0]); n.to(b.inputs['Emission Color'], (.01, .62, .66, 1.)); b.inputs['Emission Strength'].default_value = 1.1 if NIGHT else .10; R.append(m)
    m = bpy.data.materials.new('fall'); m.use_nodes = True; n = N(m); b = n.n['Principled BSDF']; uv = n('UVMap').outputs[0]; q = n('Mapping', {'Vector': uv, 'Scale': (16., 1.1, 1.)}).outputs[0]; k = n('TexNoise', {'Vector': q, 'Scale': 1., 'Detail': 5., 'Roughness': .62}).outputs['Fac']; s = n('SeparateXYZ', {0: uv}).outputs; side = n.math('MULTIPLY', n.math('MULTIPLY', s[0], n.math('SUBTRACT', 1., s[0])), 4.); a = n.ramp(n.math('ADD', k, n.math('MULTIPLY', n.math('SUBTRACT', side, .7), .22)), (.36, .10), (.50, .62), (.64, .97)); c = n.ramp(k, (.38, (.16, .58, .66)), (.56, (.62, .88, .92)), (.68, (.96, .98, .98))); n.to(b.inputs['Base Color'], c); b.inputs['Roughness'].default_value = .12; n.to(b.inputs['Alpha'], a); n.to(b.inputs['Emission Color'], n.mix(1., c, (.10, .78, 1., 1.) if NIGHT else (.7, .95, 1., 1.), 'MULTIPLY')); b.inputs['Emission Strength'].default_value = .62 if NIGHT else .22; n.to(b.inputs['Normal'], n('Bump', {'Height': k, 'Strength': .5, 'Distance': .03}).outputs[0]); R.append(m)
    m = bpy.data.materials.new('mist'); m.use_nodes = True; n = N(m); s = n('SeparateXYZ', {0: n('UVMap').outputs[0]}).outputs; x, y = (n.math('MULTIPLY', n.math('SUBTRACT', s[i], .5), 2.) for i in (0, 1)); r = n.math('SQRT', n.math('ADD', n.math('MULTIPLY', x, x), n.math('MULTIPLY', y, y))); g = n.math('POWER', n.math('SUBTRACT', 1., r, clamp=True), 1.5); a = n.math('MULTIPLY', n.math('MULTIPLY', g, n.ramp(n.noise(.35, 4), (.35, .25), (.65, 1.))), .42); e = n('BsdfDiffuse', {'Color': (.9, .95, 1., 1.)}); em = n('Emission', {'Color': (.10, .75, .85, 1.) if NIGHT else (1., .88, .74, 1.), 'Strength': .5 if NIGHT else .45}); ad = n('AddShader'); n.to(ad.inputs[0], e.outputs[0]); n.to(ad.inputs[1], em.outputs[0]); mx = n('MixShader', {0: a}); n.to(mx.inputs[1], n('BsdfTransparent').outputs[0]); n.to(mx.inputs[2], ad.outputs[0]); n.to(n.n['Material Output'].inputs[0], mx.outputs[0]); R.append(m)
    R.append(stuff('foam', (.90, .96, .97), .4, sss=.2, hollow=0, emit=(.3, .9, 1.), glow=.6 if NIGHT else .08)); [MATS.__setitem__(k, m) for k, m in zip(('pool', 'fall', 'mist', 'foam'), R)]; return R
def fall(x, zf, y1, y0, w=.50, seed=0):
    """Water over a golden spout, clear of the cornice, down to y0."""
    P_, F_, M_, W_ = waterstuff(); r = np.random.default_rng(seed); S = Set(); lip = zf + .34; S.gold.box((x, y1 + .015, zf + .14), (w + .14, .05, .56), .015); [S.gold.box((x + s * (w / 2 + .05), y1 + .09, zf + .14), (.06, .16, .56), .02) for s in (-1, 1)]; [S.gold.ball((x + s * (w / 2 + .05), y1 + .18, zf + .40), .055, 8) for s in (-1, 1)]; S.make('6 spout')
    H = y1 + .09 - y0
    for k, (ww, oz, nu) in enumerate(((1., .0, 15), (.82, .055, 13))):
        t = np.linspace(0, 1, 34); s = t * (H + .5) - .5; y = np.where(s < 0, y1 + .09, y1 + .09 - np.maximum(s, 0)); z = np.where(s < 0, lip + s, lip + .17 * np.sqrt(np.maximum(s, 0) + 1e-6)) + oz * np.clip(s * 4, 0, 1); u = np.linspace(0, 1, nu); U, Tt = np.meshgrid(u, t); X = x + (U - .5) * w * ww * (1 + .16 * Tt ** 2) + .012 * np.sin(Tt * 11 + U * 9 + seed); Z = z[:, None] + .020 * np.sin(U * 21 + Tt * 5 + k * 2) * Tt - .06 * (2 * U - 1) ** 2 * Tt; Y = np.repeat(y[:, None], nu, 1); i = np.arange(34 * nu).reshape(34, nu); q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); o = mesh('6 fall', np.stack([X, Y, Z], -1).reshape(-1, 3), q, F_, uv=np.stack([U, Tt * H + k * 3.3 + seed], -1).reshape(-1, 2)); o.visible_shadow = False
    zz = lip + .17 * math.sqrt(H) + .03; B = Pile()
    for i in range(70): a = r.random() * 6.283; d = abs(r.normal(0, .5)); B.ball((x + math.cos(a) * w * .62 * d + r.normal(0, w * .25), y0 + .01 + abs(r.normal(0, .07)) * (1.3 - min(d, 1.2)), zz + math.sin(a) * .15 * d), r.uniform(.012, .042), 6)
    B.make('6 foam', W_, angle=None); V, F, UV = [], [], []
    for i in range(7): c = np.array([x + r.normal(0, w * .30), y0 + r.uniform(.02, .24), zz + .04 + .05 * i]); q = r.uniform(.26, .46); k = len(V); V += [c + [a * q * 1.25, b * q * .8, 0] for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; UV += [(0, 0), (1, 0), (1, 1), (0, 1)]; F.append([k, k + 1, k + 2, k + 3])
    o = mesh('6 mist', np.array(V), np.array(F), M_, uv=UV); o.visible_shadow = False
    if NIGHT: lamp((x, y0 + .35, zz + .35), 16, (.10, .80, 1.), .2)
def waters():
    P_, *_ = waterstuff()
    for s in (-1, 1):
        for k, (x, zf, y1, y0) in enumerate(((1.925, -.50, TOP[2], TOP[1] + .03), (3.01, .95, TOP[1], TOP[0] + .03), (3.206, 2.45, TOP[0], .42))): fall(s * x, zf, y1, y0, (.40, .46, .54)[k], k + 3 * (s > 0))
        Q = Pile(); Q.box((s * 3.39, .405, 3.765), (3.3, .03, 2.4)); Q.make('6 pool', P_)
        R = Pile(); S = Set()
        for x, z0, z1, y, w in ((1.925, -2.4, -.5, TOP[2], .36), (2.3, -.42, .10, TOP[1], 1.2), (3.01, .0, .95, TOP[1], .42), (3.1, 1.0, 1.75, TOP[0], .9), (3.206, 1.5, 2.45, TOP[0], .5)): R.box((s * x, y + .02, (z0 + z1) / 2), (w, .04, z1 - z0)); [S.cream.box((s * x + e * (w / 2 + .03), y + .03, (z0 + z1) / 2), (.06, .07, z1 - z0), .01) for e in (-1, 1)]
        R.make('6 channels', P_); S.make('6 channel rims')
    g = Green(5); r = g.r
    for s in (-1, 1):  # lotus: pads and flowers
        for i in range(17):
            x, z = s * r.uniform(2.95, 4.85), r.uniform(3.35, 4.72); q = r.uniform(.075, .15); a0 = r.random() * 6; a = np.linspace(.25, 6.03, 11) + a0; V = np.r_[[[x, .432, z]], np.stack([x + q * np.cos(a), np.full(11, .442), z + q * np.sin(a)], -1)]; g.body(V, [[0, k + 1, k] for k in range(1, 11)], np.tile([0, 1, 0], (12, 1)), np.array([.06, .23, .05]) * r.uniform(.7, 1.3))
            if i % 3 == 0: c = np.array([[x, .47, z]]); [g.flowers(c + [0, e * .012, 0], [[r.normal(0, .15), 1, .25]], .085 - .02 * e, 'pink' if i % 2 else 'white', 7, .5 + .45 * e) for e in range(3)]
    g.make('6 lotus')
# ---------------------------------------------------------------- gardens
def gardens():
    r = np.random.default_rng(21); V = dict(mag=curtain('7 vine magenta', .60, 1.25, 1, 'magenta', 1.1), mag2=curtain('7 vine magenta long', .55, 1.75, 2, 'magenta', .8), wht=curtain('7 vine white', .55, 1.40, 3, 'white', .55), org=curtain('7 vine orange', .55, 1.15, 4, 'orange', .60, 'lime'), ivy=curtain('7 ivy', .55, 1.70, 5, None, 0., 'vine'), lim=curtain('7 ivy light', .50, 1.05, 6, 'white', .10, 'lime'), vio=curtain('7 vine violet', .50, 1.2, 7, 'violet', .9)); pv = {k: [] for k in V}
    Mo = dict(mag=mound('7 bush magenta', seed=1, flower='magenta', many=135), wht=mound('7 bush white', seed=2, flower='white', many=75), org=mound('7 bush orange', seed=3, flower='orange', many=70, kind='lime'), grn=mound('7 bush green', seed=4, many=0, kind='vine'), red=mound('7 bush red', seed=5, flower='red', many=80, kind='dark')); pm = {k: [] for k in Mo}
    vine = lambda k, x, y, z, t=0., w=1., l=1.: pv[k].append(((x, y, z), t, (w * (1 if r.random() < .5 else -1), l, 1.)))
    bush = lambda k, x, y, z, q=1.: pm[k].append(((x, y, z), r.random() * 6.28, (q, q * r.uniform(.85, 1.1), q)))
    # front edges: always over a pier, never over an arch, so that the arcades stay clear
    F0, F1, F2 = ((t['zf'] + .17, top + .02) for t, top in zip(T, TOP)); sides = (-1, 1)
    for s in sides:
        e = 1 if s > 0 else 0
        for k, x, w, l, (z, y) in (('mag', 4.70, 1.25, 1.45, F0), (('wht', 'ivy')[e], 3.66, .80, 1.25, F0), (('org', 'mag')[e], 2.74, .80, 1.4, F0), (('ivy', 'wht')[e], 1.88, .7, .8, F0), (('wht', 'org')[e], 3.62, 1.05, 1.3, F1), ('mag2', 2.57, .80, 1.0, F1), (('mag', 'wht')[e], 2.46, 1.15, 1.15, F2), (('ivy', 'mag')[e], 1.55, .74, .78, F2), (('org', 'lim')[e], .78, .66, .72, F2)): vine(k, s * x, y, z, 0., w, l)
        vine('mag', s * 1.66, TOP[0] + 3.07, 1.50, 0, .62, 1.1); vine('ivy', s * 1.80, TOP[0] + 3.07, 1.0, s * PI / 2, 1., 1.); vine(('wht', 'org')[e], s * .62, TOP[0] + 3.07, 1.50, 0., .45, .62)
        # the long sides
        for t, top, m, L in zip(T, TOP, (7, 6, 4), (1.15, .95, .75)):
            D = t['zf'] - t['zb'] - .84
            for j in range(m + 1): vine(('mag', 'ivy', 'wht', 'mag2', 'org', 'lim', 'mag')[(j * 3 + e + m) % 7], s * (t['w'] + .17), top + .02, t['zb'] + .42 + j * D / m, s * PI / 2, .72, L * r.uniform(.75, 1.2))
        py = TOP[2] + .15 + 1.72 + .61; vine('mag', s * 1.50, py, -1.04, 0, .62, .66); vine('wht', s * 1.74, py, -1.5, s * PI / 2, .7, .8); vine('mag', s * 1.74, py, -2.7, s * PI / 2, .8, .7)
    vine('mag', 0, TOP[2] + .02, F2[0], 0, .8, .74); [vine('mag' if i % 3 else 'wht', x, top + .02, t['zb'] - .17, PI, .8, L) for t, top, L in zip(T, TOP, (1.2, 1., .8)) for i, x in enumerate(np.arange(-t['w'] + .4, t['w'] - .2, t['bw']))]
    K = ['mag', 'grn', 'wht', 'org', 'grn', 'red', 'mag', 'wht']
    for s in sides:
        for i, (x, q) in enumerate(((4.70, 1.05), (4.15, .78), (3.72, .95), (2.68, .95), (2.22, .8), (1.80, .8))): bush(K[(i + (s > 0) * 2) % 8], s * x, TOP[0] + .02, 2.10, q)
        for i, (x, q) in enumerate(((3.58, .95), (2.58, .95), (2.15, .75), (1.9, .8))): bush(K[(i * 3 + (s > 0)) % 8], s * x, TOP[1] + .02, .62, q)
        for i, (x, q) in enumerate(((2.45, .9), (1.52, .8), (1.1, .62), (.72, .72))): bush(K[(i * 2 + (s > 0)) % 8], s * x, TOP[2] + .02, -.80, q)
        for t, top in zip(T, TOP):
            for i, z in enumerate(np.arange(t['zb'] + .35, t['zf'] - .7, .78)): bush(K[(i * 5 + (s > 0) * 3) % 8], s * (t['w'] - .36), top + .02, z, r.uniform(.75, 1.05))
        for x, z, q in ((1.42, -1.42, .6), (1.42, -2.3, .55), (1.42, -3.2, .6), (.95, -1.34, .42)): bush('mag' if z < -2 else 'grn', s * x, TOP[2] + 2.48, z, q)
        for k in range(4): bush(('mag', 'wht', 'mag', 'org')[k], s * 1.35, .18 + (k + 1) * (TOP[0] - .18) / 4 + .40, 5.07 - (k + .5) * .78, .62)
        bush('grn', s * 1.45, TOP[0] + 3.07, .95, .75); bush('mag', s * 1.05, TOP[0] + 3.07, 1.02, .62)
        for x, z, q in ((4.86, 2.72, .62), (2.0, 2.9, .7), (4.8, 4.75, .34)): bush(('wht', 'grn', 'org')[int(z) % 3], s * x, .40, z, q)
    for k in V: many([V[k]], pv[k]) if pv[k] else bpy.data.objects.remove(V[k])
    for k in Mo: many([Mo[k]], pm[k])
    P1, P2 = palm('7 palm', 2.15, 1), palm('7 palm leaning', 1.75, 2, 28, .95, .30); a, b = [], []
    for s in sides: a += [((s * 4.38, TOP[0], 1.55), 1.0 * s, 1.0), ((s * 4.35, TOP[0], -3.7), 2., 1.05), ((s * 3.28, TOP[1], -3.3), 3.1, .85), ((s * 2.22, TOP[2], -3.4), .6, .82)]; b += [((s * 4.38, TOP[0], -1.0), 1.57 - s * 1.57, 1.0), ((s * 3.34, TOP[1], .15), 1.57 - s * 1.57, 1.0), ((s * 2.24, TOP[2], -1.15), 1.57 - s * 1.57, .84)]
    many([P1], a); many([P2], b); C = cypress_('7 cypress', 1.9); R_ = roundtree('7 orange tree', 1.45, .44, 3); R2 = roundtree('7 pomegranate', 1.30, .40, 5, 'red', 'vine'); c, d, e = [], [], []
    for s in sides: c += [((s * 2.60, TOP[0], 1.62), 1., 1.02), ((s * 1.56, TOP[1], -.02), 2., 1.0), ((s * 2.36, TOP[1], .02), 2.6, .86), ((s * 3.3, TOP[1], -1.3), .6, .95), ((s * 4.4, TOP[0], -2.3), .2, 1.05), ((s * 1.95, TOP[2], -2.3), .2, .72)]; d += [((s * 3.72, TOP[0], 1.72), s, 1.0), ((s * 4.4, TOP[0], .3), s * 2, 1.05)]; e += [((s * 3.3, TOP[1], -2.2), s, 1.0), ((s * 1.05, TOP[1], .02), s * 2 + 1, .95)]
    many([C], c); many([R_], d); many([R2], e); Fa = fanleaf('7 banana', 1); many([Fa], [((s * x, y, z), s * 1.3 + x, q) for s in sides for x, y, z, q in ((1.98, TOP[0], 2.0, .9), (3.3, TOP[1], .72, .8), (4.90, .42, 3.05, .8), (2.05, .42, 2.85, 1.))])
def lamps():
    k = 1. if NIGHT else .22; warm = (1., .47, .14); y = TOP[0]
    lamp((0, y + 1.25, .72), 42 * k, warm, .12); lamp((0, TOP[2] + 1.25, -2.0), 60 * k, warm, .2)
    if NIGHT:
        for t in T:
            for i in range(t['n_front']):
                if i not in t.get('skip', ()) and i not in t['falls']: lamp(((i - (t['n_front'] - 1) / 2) * t['bw'], t['y'] + t['oh'] - .45, t['zf'] - .12), 11, warm, .07)
            D = t['zf'] - t['zb'] - .84; m = round(D / t['bw'])
            for j in range(m): [lamp((s * (t['w'] - .12), t['y'] + t['oh'] - .45, t['zb'] + .42 + (j + .5) * D / m), 9, warm, .07) for s in (-1, 1)]
        for s in (-1, 1): lamp((s * 2.3, 1.1, 6.3), 60, warm, .2); lamp((s * 1.25, y + .45, 2.25), 40, warm, .12); lamp((s * 3.4, .9, 3.9), 22, (.06, .75, .85), .5); lamp((s * 1.3, TOP[2] + .5, -.35), 34, warm, .1); lamp((s * 2.9, TOP[0] + .5, 2.15), 20, warm, .1); lamp((s * 2.0, TOP[1] + .5, .5), 34, warm, .1); lamp((s * .9, TOP[2] + 2.9, -.75), 10, warm, .1); lamp((s * 4.3, 1.2, 4.6), 26, warm, .2)
# ---------------------------------------------------------------- the country round it
def haze(m, far=95., most=.86):
    """Things far away take the colour of the evening air."""
    most = .97 if NIGHT else most
    n = N(m); o = n.n['Material Output']; old = o.inputs[0].links[0].from_socket; d = n('CameraData').outputs['View Distance']; f = n.math('MULTIPLY', n.math('POWER', n.math('DIVIDE', n.math('SUBTRACT', d, 26.), far, clamp=True), .75), most); e = n('Emission', {'Color': (.012, .022, .060, 1.) if NIGHT else (.62, .43, .30, 1.), 'Strength': 1. if NIGHT else .80}); x = n('MixShader', {0: f}); n.to(x.inputs[1], old); n.to(x.inputs[2], e.outputs[0]); n.to(o.inputs[0], x.outputs[0]); return m
def setting():
    if NIGHT:  # a deeper blue, and stars
        w = bpy.context.scene.world; n = N(w); b = n.n['Background']; n.to(b.inputs[0], n.mix(1., b.inputs[0].links[0].from_socket, (.34, .55, 1.25, 1.), 'MULTIPLY')); q = np.random.default_rng(8); St = Pile(); d = unit(np.stack([q.uniform(-1, 1, 420), q.uniform(.05, .9, 420), -q.uniform(.5, 1, 420)], -1)); [St.add(np.array([[1, 0, 0], [0, 1, 0], [-1, 0, 0], [0, -1, 0]]) * .05 * q.uniform(.5, 1.6) ** 2 + p * 130, [[0, 1, 2, 3]]) for p in d]; St.make('stars', stuff('star', (0, 0, 0), 1., emit=(.75, .85, 1.), glow=3., hollow=0, bump=0), angle=None)
    r = np.random.default_rng(4); S = haze(stuff('plaza', (.50, .36, .22), .75, 0., 'white_sandstone_blocks_02', 4.5, .85, .3, .03, .4)); G = haze(stuff('meadow', (.13, .17, .045), .9, 0., 'coast_sand_rocks_02', 5., .45, .5, .05, .4, .6, tone=.5)); hg = lambda x, z: -.06 + .5 * np.clip((np.hypot(x * .9, z) - 13) / 12, 0, 1) * (fbm(x, z, 9., 5) + .2) + np.clip((-z - 50) / 60, 0, 1) ** 1.3 * 11 * fbm(x + 50, z, 34., 8); ground(hg, G, 110, 260, -150, 40); Pile().box((0, -.10, 4), (15, .20, 30), .0).make('plaza', S); L = leafstuff().copy(); L.name = 'far leaf'; haze(L)
    P = [palm(f'far palm {i}', h, 11 + i, 26, 1.3, l, .10) for i, (h, l) in enumerate(((3.3, .25), (2.7, .5)))]; B = mound('far bush', (.9, .6, .8), 9, many=0, leaf=.17, n=420, kind='dark'); [(x.data.materials.clear(), x.data.materials.append(L)) for x in (*P, B)]; pl = [[], []]; bs = []
    for i in range(110):
        x = r.choice([-1, 1]) * (6.9 + abs(r.normal(0, 1)) * 9); z = -7 - abs(r.normal(0, 1)) * 15 + (abs(x) - 7) * .3; pl[i % 2].append(((x, float(hg(np.array([x]), np.array([z]))[0]), z), r.random() * 6, r.uniform(.9, 1.5)))
    for i in range(150): x = r.choice([-1, 1]) * (7.2 + abs(r.normal(0, 1)) * 8); z = -5 - abs(r.normal(0, 1)) * 14; bs.append(((x, float(hg(np.array([x]), np.array([z]))[0]) - .1, z), r.random() * 6, r.uniform(.7, 1.7)))
    [many([p], q) for p, q in zip(P, pl)]; many([B], bs)
    W = Pile(); [W.box((x, 2.4, -52), (7.1, 5.2, 2.)) for x in np.arange(-77, 78, 7)]; [W.box((x, 3.2, -51.4), (2.4, 7., 3.4)) for x in np.arange(-80.5, 82, 7)]; [W.box((x, 5.3, -51), (.7, .8, .6)) for x in np.arange(-80, 80, 1.17)]; [W.box((x + e, 7.0, -50), (.6, .8, .6)) for x in np.arange(-80.5, 82, 7) for e in (-.9, 0, .9)]
    for k in range(3): W.box((-27, 3. + 3. * k, -78), (26 - k * 4, 3.2, 20 - k * 3))  # the temple tower, far off in the haze
    W.make('city', haze(stuff('mudbrick', (.50, .33, .19), .85, hollow=.4)))
if __name__ == '__main__':
    import argparse; a = argparse.ArgumentParser(); a.add_argument('--view', default='hero'); a.add_argument('--light', default='gold'); a.add_argument('--w', type=int, default=560); a.add_argument('--h', type=int, default=700); a.add_argument('--s', type=int, default=12); a.add_argument('--look', default='living'); a.add_argument('--bare', action='store_true'); a.add_argument('--out', default=''); o = a.parse_args()
    import warnings; warnings.filterwarnings('ignore'); start(); NIGHT = o.light == 'night'; light(o.light, **(dict(exposure=1.05, power=1.0, strength=.085) if NIGHT else dict(exposure=.5) if o.light == 'gold' else {})); build(o.look, not o.bare)
    for v in o.view.split(','): camera(*VIEWS[v]); f = o.out or f'out/babylon-{v}-{o.light}.png'; picture(f, o.w, o.h, o.s); bloom(f)
