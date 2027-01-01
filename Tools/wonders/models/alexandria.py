"""The Pharos of Alexandria. Which parts belong to which level (the names of the meshes begin with the number):
  1 island      rocks, terrace walls of big blocks, paving, front stair, sea wall
  2 court       fortified walls with merlons, four corner pavilions, gate with pylons, the two colossi (king, queen), fire bowls
  3 tower low   ramp on arches with the great door, square tower up to the blue band, its lower windows
  4 tower high  square tower above the band, tall windows with balconies, dolphin frieze, brackets, balustrade, four Tritons
  5 octagon     eight-sided tower, corner columns, windows, star band, brackets, balustrade
  6 lantern     round tower, eight columns, bronze mirror, the great fire
  7 crown       entablature, gold dome, Poseidon; at night the two beams
The sea, its foam and spray, the ships and the far coast are setting().   x right, y up, z to the viewer."""
from orn import *; import orn
import alexandria_figures as figs
YC, TZ = 1.50, -.75           # floor of the court; middle of the tower (z)
S1, T1 = YC, 5.90             # square tower: foot, top; half widths
W1, W1t = 2.34, 1.98
F2, T2, A2, A2t = 6.10, 8.02, 1.44, 1.26
F3, T3, R3, R3t = 8.20, 9.02, 1.00, .95
FL, HC = 9.18, 1.20           # lantern floor, height of its columns
LD = FL + HC                  # where the entablature begins
NIGHT = False; SCALE = .945     # all is drawn a little too large and made smaller at the end
half = lambda y: W1 + (W1t - W1) * (y - S1) / (T1 - S1)
TILT = math.atan((W1 - W1t) / (T1 - S1)); TILT2 = math.atan((A2 - A2t) / (T2 - F2))
def turnm(a, tilt=0.): c, s = math.cos(a), math.sin(a); t = -tilt; return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]) @ np.array([[1, 0, 0], [0, math.cos(t), -math.sin(t)], [0, math.sin(t), math.cos(t)]])
# ---------------------------------------------------------------- stuff
def STONE(): return stuff('pharos stone', (1, 1, 1), .36, 0., 'marble_01', 2.0, .55, .14, .02, .70, .22, coat=.12, dirt=(.46, .29, .15), attr='tint', tone=.10)
def CUT(): return stuff('cut marble', (.93, .86, .74), .32, 0., 'marble_01', 2.4, .6, .08, .02, .8, .22, worn=(.99, .96, .90), sss=.05, coat=.2, dirt=(.46, .28, .14), tone=.08)
def GRANITE(): return stuff('red granite', (.40, .125, .085), .22, 0., bump=.06, fine=.02, hollow=.7, hollowsize=.16, coat=.5, tone=.25, dirt=(.25, .12, .08))
def DARK(): return stuff('mortar', (.10, .065, .04), .9, hollow=0)
def BRASS(): return stuff('triton bronze', (.72, .36, .13), .25, 1., bump=.10, fine=.03, hollow=.8, hollowsize=.10, dirt=(.10, .16, .12), tone=.25)
def PANE(): return stuff('warm pane', (.9, .4, .1), .5, emit=(1., .36, .055), glow=2.1 if NIGHT else 1.3, hollow=0, bump=0)
PALE, WARM, HONEY = np.array([.92, .83, .68]), np.array([.87, .73, .54]), np.array([.80, .63, .42])
class Blocks(Pile):
    """Squared stones, each with its own shade."""
    def __init__(o, seed=1, tone=PALE, other=WARM, vary=.07): super().__init__(); o.c = []; o.r = np.random.default_rng(seed); o.tone, o.other, o.vary = tone, other, vary
    def stone(o, c, s, bev=.014, turn=0., tone=None):
        n = o.n; o.box(c, s, bev, turn); k = o.r.random(); t = (o.tone * (1 - k * k) + o.other * k * k if tone is None else tone) * (1 + o.r.normal(0, o.vary)); o.c.append(np.tile(np.clip(t, 0, 1), (o.n - n, 1)))
    def face(o, c, w, h, turn, bev=.007, deep=.07):
        """Only the front of a stone, with its broken edges: c = middle of the face."""
        n = o.n; x, y = w / 2, h / 2; q = lambda a, b, z: [(-a, -b, z), (a, -b, z), (a, b, z), (-a, b, z)]; P = np.array(q(x - bev, y - bev, 0) + q(x, y, -bev) + q(x, y, -deep)); k, s = math.cos(turn), math.sin(turn); P = np.stack([P[:, 0] * k + P[:, 2] * s, P[:, 1], -P[:, 0] * s + P[:, 2] * k], -1); o.add(P + np.array(c), [[0, 1, 2, 3]] + [[j + i, j + 4 + i, j + 4 + (i + 1) % 4, j + (i + 1) % 4] for j in (0, 4) for i in range(4)])
        k = o.r.random(); t = (o.tone * (1 - k * k) + o.other * k * k) * (1 + o.r.normal(0, o.vary)); o.c.append(np.tile(np.clip(t, 0, 1), (o.n - n, 1)))
    def make(o, name, mat=None): return mesh(name, np.concatenate(o.v), o.f, mat or STONE(), True, 35, colours=dict(tint=np.concatenate(o.c)))
def poly(m, ap, c=(0, TZ), y=0.): a = (np.arange(m) + .5) * 2 * PI / m; r = ap / math.cos(PI / m); return [(c[0] + r * math.sin(x), y, c[1] + r * math.cos(x)) for x in a]
def ring(pile, m, ap, y, prof, c=(0, TZ)): pile.sweep(prof, poly(m, ap, c, y), True)
def solid(pile, m, pts, c=(0, TZ)):
    """A many-sided tower through [(half width, height)]."""
    P = np.concatenate([np.array(poly(m, a, c, y)) for a, y in pts]); k = len(pts); pile.add(P, [[j * m + i, j * m + (i + 1) % m, (j + 1) * m + (i + 1) % m, (j + 1) * m + i] for j in range(k - 1) for i in range(m)] + [list(range(m))[::-1], [(k - 1) * m + i for i in range(m)]])
def layer(B, m, ap, y0, y1, h, L, deep, holes=None, quoin=0., c=(0, TZ), start=0, sides=None, out=0.):
    """Courses round an m-sided tower. ap(y): half width; holes: {side: [(u0, u1, y0, y1)]}."""
    n = max(1, round((y1 - y0) / h)); h = (y1 - y0) / n; r = B.r
    for i in range(n):
        y = y0 + (i + .5) * h; A_ = ap(y)
        for j in (range(m) if sides is None else sides):
            a = j * 2 * PI / m; hw = A_ * math.tan(PI / m); lo, hi = -hw, hw
            if m == 4: lo, hi = (lo + deep - quoin, hi - deep + quoin) if (i + j) % 2 else (lo - quoin, hi + quoin)
            cuts = [(lo, hi)]
            for u0, u1, v0, v1 in (holes or {}).get(j, []):
                if v0 - .25 * h < y < v1 + .25 * h: cuts = [q for p, s in cuts for q in ((p, min(s, u0)), (max(p, u1), s)) if q[1] - q[0] > .03]
            for p, s in cuts:
                k = max(1, round((s - p) / L)); e = np.linspace(p, s, k + 1); 
                if k > 1: e[1:-1] += ((i % 2) - .5) * L * .5 + r.uniform(-.06, .06, k - 1) * L
                if k > 1 and (i % 2): e = np.sort(np.clip(e, p, s))
                for q0, q1 in zip(e[:-1], e[1:]):
                    if q1 - q0 < .02: continue
                    pu = quoin if quoin and (max(abs(q0), abs(q1)) > hw - .31) else 0.; u = (q0 + q1) / 2; d = A_ - deep / 2 + pu + out + r.uniform(0, .006); edge_ = m == 4 and (pu or max(abs(q0), abs(q1)) > hw - deep - .05); dd = d if edge_ else d + deep / 2; at = (c[0] + math.sin(a) * dd + math.cos(a) * u, y, c[1] + math.cos(a) * dd - math.sin(a) * u)
                    if edge_: B.stone(at, (q1 - q0 - .005, h - .005, deep), .009, a)
                    else: B.face(at, q1 - q0 - .005, h - .005, a)
def band(blue, gold, m, ap, y, h, c=(0, TZ), out=.035):
    ring(blue, m, ap, y, [(0, 0), (out, 0), (out, h), (0, h)], c)
    for q in (y - .012, y + h - .022): ring(gold, m, ap, q, [(out - .01, 0), (out + .022, .004), (out + .032, .017), (out + .022, .030), (out - .01, .034)], c)
def along(m, ap, n, c=(0, TZ), half_=None, off=.5):
    """n places on each side: (x, z, turn)."""
    out = []
    for j in range(m):
        a = j * 2 * PI / m; hw = half_ or ap * math.tan(PI / m)
        for i in range(n): u = (i + off) / n * 2 * hw - hw if off else (i / (n - 1) * 2 - 1) * hw; out.append((c[0] + math.sin(a) * ap + math.cos(a) * u, c[1] + math.cos(a) * ap - math.sin(a) * u, a))
    return out
# ---------------------------------------------------------------- small things that repeat
def rosette(o, c, r, turn=0., n=8):
    """A flower of few triangles: petals with a ridge, a raised heart."""
    P, F = [], []
    for i in range(n):
        a = i * 2 * PI / n; d, s = np.array([math.sin(a), math.cos(a), 0]), np.array([math.cos(a), -math.sin(a), 0]); w = r * 2.1 / n; k = len(P); P += [d * r * .16, d * r * .62 - s * w, d * r, d * r * .62 + s * w, d * r * .60 + np.array([0, 0, r * .22])]; F += [[k + j, k + 4, k + (j + 1) % 4] for j in range(4)]
    q = Pile().add(P, F); q.ball((0, 0, r * .08), (r * .26, r * .26, r * .20), 8); return o.moved(q, c, turn)
orn.rosette = rosette
def arch(w, h, n=14): a = np.linspace(0, PI, n); r = w / 2; return [(r, 0)] + [(r * math.cos(x), h - r + r * math.sin(x)) for x in a] + [(-r, 0)]
def ribbon(pile, path, w, d, z=0.):
    """A flat moulding round an opening: w wide (outwards), d thick, on z."""
    p = np.array(path, float); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); n = np.stack([t[:, 1], -t[:, 0]], 1); n[0], n[-1] = (1, 0), (-1, 0); q = p + n * w; k = len(p); z3 = lambda a, zz: np.c_[a, np.full(k, zz)]; b = min(d, w) * .25; P = np.concatenate([z3(p, z), z3(p, z + d - b), z3(p + n * b, z + d), z3(q - n * b, z + d), z3(q, z + d - b), z3(q, z)]); pile.add(P, [[j * k + i, (j + 1) * k + i, (j + 1) * k + i + 1, j * k + i + 1] for j in range(5) for i in range(k - 1)])
def window(w, h, rich=True, door=False):
    """Piles for an arched opening: its foot in the wall's face at the origin."""
    st, g, bl, pn, br = (Pile() for _ in range(5)); p = arch(w, h); r = w / 2
    for s in (-1, 1): a = np.linspace(0, PI / 2, 8); o = [(s * r, h - r)] + [(s * r * math.cos(x), h - r + r * math.sin(x)) for x in a[1:]] + [(s * r, h + .0)]; st.plate(o if s > 0 else o[::-1], .16, (0, 0, -.14)); st.box((s * (r + .004), h / 2, -.08), (.02, h, .16))
    ribbon(bl, p, .07 * (1 + door * .5), .035); k = .07 * (1 + door * .5); zz = .045
    for off in (0, k): q = np.array(arch(w + 2 * off, h + off)); g.tube(np.c_[q, np.full(len(q), zz)], .0135, 6)
    st.box((0, -.035, .05), (w + .34, .07, .18), .012); [st.box((s * (r + .09), -.10, .035), (.06, .08, .10), .01) for s in (-1, 1)]; st.box((0, h * .5, -.19), (w + .1, h + .1, .02)) if False else None
    pn.add([(x, y, -.135) for x, y in p], [list(range(len(p)))]); 
    if door:
        for s in (-1, 1):
            br.box((s * r * .5, (h - r) / 2, -.10), (r - .012, h - r, .03), .006); [br.box((s * r * .5, (h - r) * (.14 + .24 * i) , -.082), (r * .72, (h - r) * .18, .02), .008) for i in range(4)]; [g.ball((s * r * (.5 + .3 * k_), (h - r) * (.02 + .24 * i), -.075), .012, 6) for i in range(1, 4) for k_ in (-1, 0, 1)]
        orn.palmette(g, (0, h + .10, .03), .30, 0, 7)
    nx = 3 if w > .3 else 2
    for i in range(1, nx): x = -r + w * i / nx; br.box((x, (h - r) / 2 + (0 if not door else (h - r) / 2), -.11), (.016, h - r if not door else .02, .02))
    for y in np.arange(.13, h - r + .01, .13) if not door else (h - r,): br.box((0, y, -.11), (w, .014, .018))
    for a in np.linspace(0, PI, 7)[1:-1]: br.tube([(0, h - r, -.11), (r * math.cos(a), h - r + r * math.sin(a), -.11)], .008, 5)
    br.tube([(r * .5 * math.cos(a), h - r + r * .5 * math.sin(a), -.11) for a in np.linspace(0, PI, 11)], .008, 5)
    if rich: g.ball((0, h + k + .045, .05), (.035, .05, .03), 10); st.box((0, h + k + .035, .03), (.10, .13, .07), .015)
    return [(st, CUT()), (g, GOLD()), (bl, LAPIS()), (pn, PANE()), (br, BRASS())]
def many(name, piles, places):
    for i, (p, m) in enumerate(piles):
        if p.n: copies(p.make(f'{name} {m.name}', m), places)
def bracket(d, h, w):
    """A carved console: a scroll that carries a balcony. Back at z = 0, top at 0."""
    st, g = Pile(), Pile(); t = np.linspace(0, 1, 14); o = [(0, 0), (d, 0), (d, -h * .16)] + [(d * (1 - .86 * x ** .8) - .10 * d * math.sin(x * 2 * PI), -h * (.16 + .84 * x)) for x in t[1:]] + [(0, -h)]; n = len(o); P = np.array([(s * w / 2, y, z) for s in (-1, 1) for z, y in o]); st.add(P, [list(range(n)), list(range(n, 2 * n))[::-1]] + [[i, n + i, n + (i + 1) % n, (i + 1) % n][::-1] for i in range(n)])
    for s in (-1, 1): a = np.linspace(0, 4.4 * PI, 30); r = h * .17 * np.exp(-.14 * a); g.tube(np.stack([np.full(30, s * (w / 2 + .004)), -h * .24 + r * np.cos(a), d * .78 - r * np.sin(a)], -1), np.maximum(r * .16, .004), 5)
    leaf_curl(g, (0, -h * .98, .02), 0, w * .42, h * .62, d * .36, .28, 7); return [(st, CUT()), (g, GOLD())]
def baluster(h):
    p = Pile(); p.lathe([(.030, 0), (.030, .10 * h), (.016, .16 * h), (.034, .38 * h), (.030, .48 * h), (.014, .72 * h), (.022, .80 * h), (.014, .86 * h), (.030, .92 * h), (.030, h)], n=10); return p
def balustrade(name, m, ap, y, h, n, c=(0, TZ), posts=True, sides=None, lamps=True):
    st, g = Pile(), Pile(); 
    for q, hh, w in ((y, .05, .055), (y + h - .055, .055, .060)): ring(st, m, ap, q, [(-w, 0), (w, 0), (w, hh), (-w, hh), (-w, 0)], c)
    ring(g, m, ap, y + h - .004, [(-.034, 0), (-.02, .016), (.02, .016), (.034, 0)], c); P = [((x, y + .045, z), 0, 1) for x, z, a in along(m, ap, n, c)]; copies(baluster(h - .095).make(name + ' balusters', CUT()), P)
    if posts:
        for (x, _, z) in poly(m, ap, c): t = math.atan2(x - c[0], z - c[1]); st.box((x, y + h * .54, z), (.15, h * 1.08, .15), .012, t); g.box((x, y + h * 1.10, z), (.18, .035, .18), .01, t); g.ball((x, y + h * 1.10 + .075, z), .062, 12)
    st.make(name + ' rails', CUT()); g.make(name + ' gilding', GOLD())
def slim(h, r):
    """A slender column with a gold leaf capital."""
    st, g = Pile(), Pile(); b, cap = r * .9, r * 2.3; H = h - cap; st.box((0, b * .15, 0), (r * 2.8, b * .3, r * 2.8), .008); g.lathe([(r * 1.3, b * .3), (r * 1.42, b * .48), (r * 1.2, b * .68), (r * 1.24, b * .84), (r * 1.02, b)], n=28); st.lathe([(r * (1 - .14 * x ** 1.5), b + (H - b) * x) for x in np.linspace(0, 1, 5)], n=64, flute=flutes(16, .09, False)); q = r * .86
    g.lathe([(q * 1.02, H - .01), (q * 1.16, H + .05 * cap), (q * 1.0, H + .10 * cap), (q * 1.04, H + cap * .5), (q * 1.40, H + cap * .86)], n=24)
    for k, (hh, o_, t0) in enumerate(((.46, .34, 0.), (.74, .50, PI / 8))): [leaf_curl(g, (q * .98 * math.sin(a), H + cap * .09, q * .98 * math.cos(a)), a, q * .36, cap * hh, q * o_, .32, 6) for a in t0 + np.arange(8) * PI / 4]
    for i in range(4): a = PI / 4 + i * PI / 2; g.ball((q * 1.45 * math.sin(a), H + cap * .76, q * 1.45 * math.cos(a)), q * .24, 8)
    st.box((0, H + cap * .93, 0), (q * 3.0, cap * .14, q * 3.0), .008); return [(st, CUT()), (g, GOLD())]
def dolphin(s=1.):
    """A leaping dolphin in relief, nose to the right."""
    g = Pile(); t = np.linspace(0, 1, 16); x, y = -.5 + t, .24 * np.sin(PI * (t * .95 + .03)) - .06; w = np.interp(t, [0, .15, .5, .75, .86, 1], [.022, .045, .115, .105, .06, .018]); g.tube(np.stack([x, y, .03 + 0 * t], -1) * s, w * s, 9, flat=.45, side=(0, 0, 1))
    for a, b in (((-.5, -.04), (-.66, .10)), ((-.5, -.04), (-.66, -.14)), ((.02, .22), (-.08, .36)), ((.12, .06), (.02, -.14))): feather(g, np.array([*a, .03]) * s, np.array([*b, .05]) * s, .055 * s, 5)
    return g
def winged_sun(g, red, c, s, turn=0.):
    q = Pile(); [wing(w := Pile(), h, 1., .12, ((9, .62, .07), (9, .40, .06))) or q.moved(w, (h * .12, .02, 0)) for h in (-1, 1)]; a = np.linspace(0, 2 * PI, 25); q.tube(np.stack([.17 * np.sin(a), .17 * np.cos(a), 0 * a + .05], -1), .03, 7); g.moved(q, c, turn, s); d = Pile().ball((0, 0, .05), (.155, .155, .06), 18); red.moved(d, c, turn, s)
# ---------------------------------------------------------------- 1 the island
def outside(x, z): """How far a place lies outside the terrace."""; dx, dz = np.abs(x) - 4.1, np.abs(z + .25) - 3.72; return np.hypot(np.maximum(dx, 0), np.maximum(dz, 0)) + np.minimum(np.maximum(dx, dz), 0)
def ROCK():
    if 'island rock' in MATS: return MATS['island rock']
    m = stuff('island rock', (.37, .25, .165), .74, 0., 'marble_cliff_01', 2.2, .9, 1., .06, .85, .5, worn=(.60, .45, .31), tone=.35, dirt=(.20, .13, .09)); n = N(m); b = n.n['Principled BSDF']; l = b.inputs['Base Color'].links[0].from_socket; r = b.inputs['Roughness'].links[0].from_socket; y = n('SeparateXYZ', {0: n('NewGeometry').outputs['Position']}).outputs[2]; w = n.ramp(n.math('ADD', y, n.math('MULTIPLY', n.noise(.5, 3), .4)), (.30, 1.), (.62, 0.)); n.to(b.inputs['Base Color'], n.mix(w, l, n.mix(1., l, (.34, .30, .26, 1), 'MULTIPLY'))); n.to(b.inputs['Roughness'], n.math('ADD', n.math('MULTIPLY', r, n.math('SUBTRACT', 1., n.math('MULTIPLY', w, .7))), .02)); return m
def rocks():
    f = HERE + '/out/alexandria-rocks.npz'
    if not os.path.exists(f):
        D = {}
        for k, t in (('boulder_01', 2800), ('namaqualand_boulder_02', 2400), ('rock_07', 2200)):
            o = borrow(k, None, 1.); import bmesh; b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4); b.to_mesh(o.data); o.data.calc_loop_triangles(); v = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', v); q = np.empty(len(o.data.loop_triangles) * 3, np.int32); o.data.loop_triangles.foreach_get('vertices', q); bpy.data.objects.remove(o); v, q = figs.fewer(v.reshape(-1, 3), q.reshape(-1, 3), t); v = v / max(np.ptp(v[:, 0]), np.ptp(v[:, 1])); D[k + ':v'] = np.stack([v[:, 0], v[:, 2], -v[:, 1]], -1); D[k + ':f'] = q
        np.savez(f, **D)
    d = np.load(f); return {k[:-2]: (d[k], d[k[:-2] + ':f']) for k in d.files if k.endswith(':v')}
def fit(v, q, half_=5.50):
    """A rock moved inwards until all of it lies on the island's ground."""
    (x, y, z), t, s = q; w = v * s; X, Z = w[:, 0] * math.cos(t) + w[:, 2] * math.sin(t), -w[:, 0] * math.sin(t) + w[:, 2] * math.cos(t); up_ = w[:, 1] + y > 0; X, Z = X[up_], Z[up_]; return ((min(max(x, -half_ - X.min()), half_ - X.max()), y, min(max(z, -5.25 - Z.min()), 5.45 - Z.max())), t, s)
def island():
    R = rocks(); r = np.random.default_rng(14); M = ROCK()
    # the body of the rock
    n = 112; x, z = np.meshgrid(np.linspace(-5.5, 5.5, n), np.linspace(-5.4, 5.4, n)); d = outside(x, z); w = fbm(x + 40, z + 20, 2.2, 3); e = np.abs(fbm(x + 9, z + 70, 1.1, 8) - .5) * 2; h = .05 + 1.75 * np.clip(1 - (d + .35 * (w - .5)) / 1.35, -.6, 1) * (.45 + 1.0 * w) - e * .6; s = .17; k = np.floor(h / s); fr = h / s - k; h = (k + np.clip((fr - .3) * 2.2, 0, 1)) * s * .7 + h * .3; h = np.where((np.abs(x) < 3.2) & (z > 3.2), np.minimum(h, .30 - .5 * np.clip(z - 4.75, 0, 9)), h); h = np.where(d < -.3, .2, h)
    i = np.arange(n * n).reshape(n, n); q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); jx = .10 * (fbm(x, z, .5, 21) - .5) * 2; q = q[(outside(x, z).ravel()[q] > -.5).all(1)]; mesh('1 rock', np.stack([x + jx, h, z + jx], -1).reshape(-1, 3), q, M, angle=50)
    pl = {k: [] for k in R}; names = list(R)
    for i in range(46):
        a = i / 46 * 2 * PI + r.uniform(-.06, .06); c, s = math.sin(a), math.cos(a); t = min(4.50 / max(abs(c), 1e-6), (4.35 if s < 0 else 4.25) / max(abs(s), 1e-6)); t = t * .88 + min(t, 5.0) * .12; p = np.array([c * t, s * t]) * r.uniform(.97, 1.03)
        if s > 0 and abs(p[0]) < 3.5 and p[1] > 3: continue
        w_ = r.uniform(1.15, 1.75); pl[names[i % 3]].append(((p[0], -.35, p[1]), r.random() * 6.28, (w_, w_ * r.uniform(1.1, 2.3), w_ * r.uniform(.8, 1.))))
    for k, x, z, y, s, t in (('boulder_01', -3.6, 4.45, -.25, 1.3, 1.), ('namaqualand_boulder_02', 3.55, 4.5, -.25, 1.35, 2.), ('rock_07', -2.6, 4.95, -.25, .9, 3.), ('rock_07', 2.7, 5.0, -.3, .95, 5.), ('boulder_01', -1.6, 5.15, -.25, .6, 4.), ('namaqualand_boulder_02', 1.65, 5.15, -.25, .6, .5), ('boulder_01', -4.6, 3.5, -.3, 2.0, 2.), ('namaqualand_boulder_02', 4.6, 3.5, -.3, 2.0, 4.), ('namaqualand_boulder_02', -3.9, 4.35, -.3, 1.7, 1.2), ('boulder_01', 3.95, 4.4, -.3, 1.7, 5.), ('rock_07', -4.75, 2.1, -.3, 2.1, .4), ('rock_07', 4.75, 2.0, -.3, 2.2, 3.3), ('boulder_01', -4.7, .5, -.3, 2.1, 3.9), ('boulder_01', 4.7, .4, -.3, 2.1, .9), ('rock_07', -3.2, 4.75, -.3, 1.3, 2.2), ('namaqualand_boulder_02', 3.15, 4.8, -.3, 1.25, 1.9)): pl[k].append(((x, y, z), t, (s, s * 1.15, s)))
    for k, p in pl.items():
        if p: v, f = R[k]; v = v * [1.35, 1.6, 1.5]; p = [fit(v, q) for q in p]; copies(mesh('1 ' + k, v, f, M, angle=60), p)
    # terrace: big stones, leaning in a little
    B = Blocks(3, WARM, HONEY, .08); hw = lambda y: 4.12 - .10 * y
    for (ax, az, bx, bz) in ((-4.1, 3.45, 4.1, 3.45), (4.1, 3.45, 4.1, -3.95), (4.1, -3.95, -4.1, -3.95), (-4.1, -3.95, -4.1, 3.45)):
        a, b = np.array([ax, az]), np.array([bx, bz]); L = np.linalg.norm(b - a); dr = (b - a) / L; nn = np.array([-dr[1], dr[0]]); t = math.atan2(nn[0], nn[1])
        for i in range(7): 
            k = round(L / .58); e = np.linspace(0, L, k + 1); e[1:-1] += (i % 2 - .5) * .29 + B.r.uniform(-.05, .05, k - 1)
            for q0, q1 in zip(e[:-1], e[1:]): c = a + dr * (q0 + q1) / 2 + nn * (.05 * (3 - i) / 3 - .2); c = c + nn * .25; B.face((c[0], .05 + (i + .5) * .207, c[1]), q1 - q0 - .007, .20, t, .014, .12)
    B.make('1 terrace'); d_ = Pile(); d_.box((0, .70, -.25), (8.1, 1.40, 7.3)); d_.make('1 core', DARK()); P = Blocks(4, WARM, PALE, .05); nx, nz = 15, 13
    for i in range(nx):
        for j in range(nz): P.stone((-4 + (i + .5) * 8 / nx, YC - .05, -3.9 + (j + .5) * 7.3 / nz), (8 / nx - .01, .10, 7.3 / nz - .01), .008, 0, None if (i + j) % 2 else HONEY)
    # front terrace with the stair
    for sx in (-1, 1):
        for i in range(3):
            for k in range(4): P.stone((sx * (.95 + (k + .5) * .58), .0 + (i + .5) * .25 - .12 + .10, 4.66 - .0), (.57, .245, .5), .02); 
            for k in range(3): P.stone((sx * 3.18, (i + .5) * .25 - .02, 3.65 + k * .42), (.3, .245, .41), .02)
        P.stone((sx * 2.05, .72, 4.15), (2.45, .09, 1.55), .02); P.stone((sx * .88, .55, 4.25), (.26, 1.32, 1.75), .02); P.stone((sx * .88, 1.24, 4.22), (.34, .08, 1.85), .015)
    ns = 11
    for i in range(ns): y = .02 + (YC - .02) * (i + 1) / ns; z0 = 5.15 - 1.75 * i / ns; P.stone((0, y / 2, (z0 + 3.3) / 2), (1.52, y, z0 - 3.3), .014)
    P.stone((0, .02, 5.15), (2.3, .16, .7), .03); P.make('1 paving')
# ---------------------------------------------------------------- 2 the court
def court():
    B = Blocks(5, WARM, HONEY); g, bl, cut, rd = Pile(), Pile(), Pile(), Pile(); H = .72; c0 = (0, -.25); hx, hz = 4.0, 3.62
    runs = [((-3.4, 3.37), (-1.75, 3.37)), ((1.75, 3.37), (3.4, 3.37)), ((4.0, 2.75), (4.0, -3.25)), ((3.4, -3.87), (-3.4, -3.87)), ((-4.0, -3.25), (-4.0, 2.75))]; mer = []
    for a, b in runs:
        a, b = np.array(a), np.array(b); L = np.linalg.norm(b - a); d = (b - a) / L; nn = np.array([-d[1], d[0]]); t = math.atan2(nn[0], nn[1])
        for i in range(4):
            k = max(1, round(L / .40)); e = np.linspace(0, L, k + 1); e[1:-1] += (i % 2 - .5) * .19
            for q0, q1 in zip(e[:-1], e[1:]): c = a + d * (q0 + q1) / 2; B.stone((c[0], YC + .02 + (i + .5) * .15, c[1]), (q1 - q0 - .005, .145, .30), .009, t)
        p = [a + nn * .15, b + nn * .15]; cut.sweep([(0, 0), (.05, .01), (.07, .05), (.07, .09), (0, .10)], [(a[0] + nn[0] * .14, YC - .07, a[1] + nn[1] * .14), (b[0] + nn[0] * .14, YC - .07, b[1] + nn[1] * .14)][::-1]); m = (a + b) / 2
        bl.box((m[0], YC + .68, m[1]), (L, .11, .33), .004, t); [g.box((m[0], YC + y, m[1]), (L, .026, .37), .006, t) for y in (.63, .735)]; cut.box((m[0], YC + .77, m[1]), (L, .05, .42), .01, t); nmer = round(L / .42); mer += [((*(q := a + d * (i + .5) * L / nmer)[:1], YC + .795, q[1]), t, 1) for i in range(nmer)]
        for i in range(round(L / .36)): q = a + d * (i + .5) * L / round(L / .36) + nn * .165; rosette(g, (q[0], YC + .682, q[1]), .042, t, 6)
    q = Pile(); [q.box((0, y, 0), (w, .085, .20 - .02 * i), .008) for i, (y, w) in enumerate(((.04, .30), (.12, .21), (.20, .12)))]; gg = Pile().box((0, .253, 0), (.13, .022, .17), .006); many('2 merlon', [(q, CUT()), (gg, GOLD())], mer); B.make('2 walls')
    # corner pavilions (one made, four stand)
    w = .60; B = Blocks(8, WARM, HONEY); y0, y1 = -.55, 1.42; ap = lambda y: w - .012 * y; hole = {j: [(-.17, .17, .30, 1.02)] for j in range(4)}; layer(B, 4, ap, y0, y1, .15, .32, .2, hole, .02, c=(0, 0)); g2, b2, c2, rf, dk = (Pile() for _ in range(5)); solid(dk, 4, [(w - .16, y0), (w - .16, y1)], (0, 0)); band(b2, g2, 4, ap(1.1), 1.14, .15, (0, 0), .045); ring(c2, 4, w - .03, y1 - .02, cornice(.20, .17), (0, 0)); ring(g2, 4, w + .145, y1 + .125, [(0, 0), (.04, .01), (.04, .03), (0, .04)], (0, 0)); c2.box((0, y1 + .08, 0), (w * 2, .14, w * 2)); ring(c2, 4, w - .01, -.07, [(0, 0), (.06, .01), (.08, .06), (.08, .10), (0, .11)], (0, 0))
    yy = y1 + .15; c2.lathe([(.60, yy - .02), (.60, yy + .03), (.54, yy + .05), (.54, yy + .17), (.60, yy + .19), (.60, yy + .22)], n=40); g2.lathe([(.60, yy + .19), (.625, yy + .205), (.60, yy + .225)], n=40); [rosette(g2, (.545 * math.sin(a), yy + .11, .545 * math.cos(a)), .045, a, 6) for a in np.arange(16) * PI / 8]
    u = np.linspace(0, 1, 11); pr = [(.55 * math.cos(x * PI / 2 * .95), yy + .22 + .55 * math.sin(x * PI / 2 * .95)) for x in u]; rf.lathe(pr, n=48)
    for i in range(12): a = i * PI / 6; g2.tube([((q + .004) * math.sin(a), y, (q + .004) * math.cos(a)) for q, y in pr], .016, 5)
    for a in (np.arange(4) + .5) * PI / 2: palmette(g2, ((w + .10) * 1.36 * math.sin(a), yy, (w + .10) * 1.36 * math.cos(a)), .30, a, 5)
    yt = yy + .76; g2.lathe([(.10, yt - .03), (.12, yt + .01), (.05, yt + .05), (.085, yt + .12), (.05, yt + .19), (.018, yt + .22), (.016, yt + .42)], n=16); [g2.tube([(0, yt + .36, 0), (k * .055, yt + .39, 0), (k * .065, yt + .44, 0), (k * .06, yt + .54 + .04 * (k == 0), 0)], [.012, .012, .012, .002], 6) for k in (-1, 0, 1)]
    spots = [((sx * 4.0, YC, z), 0, 1) for sx in (-1, 1) for z in (3.37, -3.87)]; o = B.make('2 pavilion stone'); copies(o, spots); many('2 pavilion', [(g2, GOLD()), (b2, LAPIS()), (c2, CUT()), (rf, stuff('blue tiles', (.022, .105, .42), .20, bump=.3, fine=.04, coat=.6, tone=.35, hollow=.5)), (dk, DARK())], spots)
    many('2 pavilion window', window(.34, .72, False), [((x + math.sin(a) * (ap(.6) + .0), YC + .30, z + math.cos(a) * ap(.6)), a, 1) for (x, _, z), _, _ in spots for a in np.arange(4) * PI / 2])
    # the gate: two pylons and a beam with the winged sun
    GZ = 3.42; B = Blocks(9, np.array([.78, .54, .30]), np.array([.72, .47, .25]), .06)
    for s in (-1, 1):
        cx = s * 1.20; y0, y1 = .60, 3.42; n = 19; h = (y1 - y0) / n
        for i in range(n):
            y = y0 + (i + .5) * h; k = (y - y0) / (y1 - y0); W, D = 1.16 - .20 * k, .92 - .18 * k; e = [-W / 2, -W / 2 + (.30 if i % 2 else .46), (.02 if i % 2 else .10) + .06, W / 2 - (.26 if i % 2 else 0), W / 2][:4 + i % 2] + ([] if i % 2 else [])
            for q0, q1 in zip(e[:-1], e[1:]): B.stone((cx + (q0 + q1) / 2, y, GZ), (q1 - q0 - .005, h - .005, D), .009)
        W, D = .96, .74; pa = [(cx + a * W / 2, y1 - .02, GZ + b * D / 2) for a, b in ((1, 1), (1, -1), (-1, -1), (-1, 1))]; cav = [(0, 0), (.03, 0), (.045, .03), (.03, .06), (.025, .10), (.04, .18), (.085, .25), (.15, .29), (.15, .34), (0, .34)]; bl.sweep(cav, pa, True); cut.box((cx, y1 + .15, GZ), (W, .30, D)); g.sweep([(.13, .28), (.165, .285), (.165, .345), (.13, .35)], pa, True); g.sweep([(.0, -.02), (.05, 0), (.058, .03), (.05, .06), (0, .07)], pa, True)
        for j in range(4):
            a, b = np.array(pa[j]), np.array(pa[(j + 1) % 4]); k = round(np.linalg.norm(b - a) / .085); nn = np.cross(b - a, [0, 1, 0]); nn = -nn / np.linalg.norm(nn); nn = nn if nn @ (a + b - 2 * np.array([cx, a[1], GZ])) > 0 else -nn
            for i in range(k): p = a + (b - a) * (i + .5) / k; g.tube([p + nn * .03 + [0, .07, 0], p + nn * .045 + [0, .18, 0], p + nn * .095 + [0, .255, 0], p + nn * .145 + [0, .29, 0]], .011, 5)
        # a tall panel with an eagle and a palm, masts with red pennants
        zf = lambda y: GZ + (.92 - .18 * (y - .6) / 2.82) / 2; R = turnm(0, math.atan(.09 / 2.82)); q = Pile().box((0, 0, 0), (.52, 1.30, .03), .008); bl.moved(q, (cx, 2.42, zf(2.42) + .005), R); q = Pile(); a = .52; [q.box((sx * .26, 0, .015), (.03, 1.33, .03), .006) for sx in (-1, 1)]; [q.box((0, sy * .65, .015), (.55, .03, .03), .006) for sy in (-1, 1)]; eagle(q, (0, .02, .06), .42, 0, .95); rosette(q, (0, .46, .02), .12, 0, 10); palmette(q, (0, -.60, .03), .36, 0, 9); g.moved(q, (cx, 2.42, zf(2.42) + .005), R)
        for dx in (s * .42,):
            x = cx + dx; g.tube([(x, .9, GZ + .50), (x, 4.42, GZ + .44)], .020, 8); g.ball((x, 4.46, GZ + .44), .045, 10); nn = 15; t = np.linspace(0, 1, nn); U, V = np.meshgrid(t, np.linspace(-1, 1, 6), indexing='ij'); dd = s if dx * s > 0 else s; P = np.stack([x + .02 * dd + dd * U * .62 * .8, 4.24 + V * .10 * (1 - .8 * U) - .14 * U ** 1.5, GZ + .44 + .06 * np.sin(U * 8 + dx * 5) * U], -1); v, f = figs.grid(P); rd.add(v, np.r_[f, f[:, ::-1]])
    for i in range(3): B.stone((0, 2.72 + .17 * i, GZ), (1.42, .165, .60), .012)
    for s in (-1, 1): g.box((s * .60, 2.10, GZ), (.10, 1.20, .74), .02)
    bl.box((0, 2.92, GZ), (1.44, .34, .66), .01); [g.box((0, y, GZ), (1.42, .035, .72), .008) for y in (2.74, 3.10)]; winged_sun(g, rd, (0, 2.90, GZ + .34), .60); cut.sweep([(0, 0), (.03, .05), (.10, .12), (.14, .14), (.14, .18), (0, .18)], [(.66, 3.11, GZ + .33), (-.66, 3.11, GZ + .33)]); cut.box((0, 3.2, GZ), (1.4, .17, .66))
    B.make('2 gate')
    # the colossi
    ped = Pile(); gp = Pile(); 
    for s in (-1, 1): ped.box((s * 2.42, 1.00, 4.12), (.86, .50, .92), .03); ped.box((s * 2.42, .80, 4.12), (.98, .12, 1.04), .02); gp.sweep([(0, 0), (.05, .01), (.05, .05), (0, .06)], [(s * 2.42 + a * .43, 1.20, 4.12 + b * .46) for a, b in ((1, 1), (1, -1), (-1, -1), (-1, 1))], True); meander(gp, (s * 2.42 - .38, 4.585), (s * 2.42 + .38, 4.585), .93, .15, t=.014, normal=(0, 1))
    ped.make('2 pedestals', GRANITE()); gp.make('2 pedestal gilding', GOLD()); M = dict(skin=stuff('black stone', (.030, .034, .040), .20, 0., bump=.05, fine=.02, hollow=.4, hollowsize=.1, coat=.7, tone=.3), cloth=CUT(), gold=GOLD(), blue=LAPIS(), white=CUT(), red=stuff('sun stone', (.75, .05, .02), .15, coat=.8, hollow=0))
    for n, s in (('king', -1), ('queen', 1)):
        for k, (v, f) in figs.load(n).items(): place(mesh(f'2 {n} {k}', v, f, M[k], angle=60), (s * 2.42, 1.25, 4.10), 0, 2.02 if s < 0 else 1.98)
    tr = Pile(); tripod(tr, (0, 0, 0), .62, .20); rng = np.random.default_rng(5); at = [(s * .88, 1.28, 4.98) for s in (-1, 1)]; copies(tr.make('2 fire bowls', GOLD()), [(p, 0, 1) for p in at])
    for p in at: fire('2 fire', (p[0], p[1] + .56, p[2]), .42, .13, 9, rng); lamp((p[0], p[1] + .85, p[2] + .05), 26 if NIGHT else 10, (1., .45, .13), .1)
    for p, n_, m in ((g, '2 court gold', GOLD()), (bl, '2 court lapis', LAPIS()), (cut, '2 court mouldings', CUT()), (rd, '2 pennants', stuff('pennant', (.55, .02, .02), .6, sheen=.5, hollow=.2))): p.make(n_, m)
    if NIGHT: [lamp((s * 2.4, 1.75, 4.95), 16, (1., .55, .22), .15) for s in (-1, 1)]; [lamp((s * 2.9, 2.1, 2.6), 22, (1., .50, .18), .2) for s in (-1, 1)]; [lamp((s * 3.2, 2.1, -1.), 26, (1., .50, .18), .2) for s in (-1, 1)]
# ---------------------------------------------------------------- 3 and 4 the square tower
def lower():
    B = Blocks(21); BND = 3.62; holes = {0: [(-.46, .46, 2.30, 3.42), (-1.44, -1.06, 2.42, 3.32), (1.06, 1.44, 2.42, 3.32)], **{j: [(x - .19, x + .19, 2.42, 3.32) for x in (-1.1, 0, 1.1)] for j in (1, 2, 3)}}
    layer(B, 4, half, YC, BND, .150, .40, .30, holes, .045); B.make('3 tower stones'); d, c, g, bl = Pile(), Pile(), Pile(), Pile(); solid(d, 4, [(half(YC) - .2, YC), (half(BND) - .2, BND)]); d.make('3 core', DARK())
    ring(c, 4, W1, YC, [(0, 0), (.20, 0), (.20, .14), (.16, .17), (.16, .30), (.06, .36), (0, .38)]); ring(g, 4, W1, YC + .16, [(.15, 0), (.19, .01), (.20, .035), (.19, .06), (.15, .07)]); band(bl, g, 4, half(BND + .1), BND, .24, out=.05)
    for x, z, a in along(4, half(BND + .1) + .052, 13): rosette(g, (x, BND + .12, z), .075, a, 8)
    pl = [(np.array([math.sin(a) * (half(2.42)) + math.cos(a) * u, 2.42, TZ + math.cos(a) * half(2.42) - math.sin(a) * u]), turnm(a, TILT), 1) for j in range(4) for a in [j * PI / 2] for u in ((-1.25, 1.25) if j == 0 else (-1.1, 0, 1.1))]; many('3 window', window(.38, .90), pl); many('3 great door', window(.92, 1.12, True, True), [((0, 2.30, TZ + half(2.3)), turnm(0, TILT), 1)])
    # the ramp on arches, from both sides up to the door
    zf = TZ + half(YC) + .02; D = .80; yt = 2.30; x1, x0 = .78, 3.42; top = lambda x: yt - (x - x1) / (x0 - x1) * (yt - YC - .10); R = Blocks(23, WARM, PALE); RL = Pile()
    c.box((0, (YC + yt) / 2, zf + D / 2 + .05), (2 * x1, yt - YC, D + .10), .02); c.box((0, yt - .04, zf + D / 2 + .07), (2 * x1 + .1, .08, D + .2), .02); ad = Pile(); ribbon(bl, arch(.56, .58), .06, .03); bl.v[-1] += [0, YC, zf + D + .10]; d2 = Pile().add([(x, y + YC, zf + D + .108) for x, y in arch(.56, .58)], [list(range(16))]); d2.make('3 vault', DARK()); g.tube([(x, y + YC, zf + D + .14) for x, y in arch(.68, .64)], .013, 6)
    for s in (-1, 1):
        nb = 4; w = (x0 - x1) / nb
        for i in range(nb):
            a, b = x1 + i * w, x1 + (i + 1) * w; m = (a + b) / 2; r = w * .34; hh = max(top(b) - YC - .22, .05); r_ = min(r, hh); ar = [(m + r * math.cos(q), YC + max(hh - r_, 0) + r_ * math.sin(q)) for q in np.linspace(0, PI, 13)]; o = [(a, YC), (a, top(a)), (b, top(b)), (b, YC), (m + r, YC)] + ar + [(m - r, YC)]; o = [(s * x, y) for x, y in o]; o = o[::-1] if s > 0 else o; c.plate(o, D, (0, 0, zf)); ribbon(c, [(s * (x), y) for x, y in ([(m + r, YC)] + ar + [(m - r, YC)])][::s], .05, .025, zf + D)
        tl = [(x0, top(x0)), (x1, top(x1)), (x1, top(x1) + .27), (x0, top(x0) + .27)]; o = [(s * x, y) for x, y in tl]; c.plate(o if s < 0 else o[::-1], .09, (0, 0, zf + D - .07)); g.tube([(s * x0, top(x0) + .285, zf + D - .025), (s * x1, top(x1) + .285, zf + D - .025)], .024, 8); bl_ = [(s * x, y) for x, y in [(x0, top(x0) + .07), (x1, top(x1) + .07), (x1, top(x1) + .20), (x0, top(x0) + .20)]]; bl.plate(bl_ if s < 0 else bl_[::-1], .03, (0, 0, zf + D + .005))
        for i in range(11): x = x1 + (i + .5) * (x0 - x1) / 11; rosette(g, (s * x, top(x) + .135, zf + D + .03), .048, 0, 6)
        for x in (x0 + .05, x1): c.box((s * x, top(x) + .18, zf + D - .03), (.16, .44, .17), .015); g.ball((s * x, top(x) + .47, zf + D - .03), .075, 12)
        st = 14; [R.stone((s * (x1 + (i + .5) * (x0 - x1) / st), top(x1 + (i + .5) * (x0 - x1) / st) - .0, zf + D / 2 - .05), ((x0 - x1) / st - .004, .09, D - .1), .01) for i in range(st)]
    R.make('3 ramp steps'); [p.make(n_, m) for p, n_, m in ((c, '3 mouldings', CUT()), (g, '3 gold', GOLD()), (bl, '3 lapis', LAPIS()))]
    if NIGHT: lamp((0, 2.9, zf + .55), 14, (1., .5, .18), .1); [lamp((s * 1.7, 1.85, zf + 1.15), 9, (1., .5, .18), .1) for s in (-1, 1)]
def upper():
    y0, FR = 3.86, 5.28; B = Blocks(31); WY, WH = 4.06, 1.08; hole = {j: [(x - .23, x + .23, WY, WY + WH) for x in (-.98, 0, .98)] for j in range(4)}; layer(B, 4, half, y0, FR, .150, .40, .30, hole, .045); B.make('4 tower stones'); d, c, g, bl = (Pile() for _ in range(4)); solid(d, 4, [(half(y0) - .2, y0), (half(FR) - .2, T1)]); d.make('4 core', DARK()); solid(c, 4, [(half(FR) - .01, FR + .25), (half(5.8) - .01, 5.89)])
    many('4 window', window(.46, WH), [(np.array([math.sin(a) * half(WY) + math.cos(a) * u, WY, TZ + math.cos(a) * half(WY) - math.sin(a) * u]), turnm(a, TILT), 1) for a in np.arange(4) * PI / 2 for u in (-.98, 0, .98)])
    # a balcony before each window, on two brackets
    bw, bd = .80, .36; q, qg = Pile(), Pile(); q.sweep([(0, 0), (.03, .01), (.05, .05), (.05, .09), (0, .09)], [(bw / 2 - .05, -.09, 0), (bw / 2 - .05, -.09, 0)][:1] + [(bw / 2 - .05, -.09, bd - .05), (-bw / 2 + .05, -.09, bd - .05), (-bw / 2 + .05, -.09, 0)]); q.v.pop(); q.f = []; q.n = 0
    q.box((0, -.045, bd / 2), (bw, .09, bd), .018); q.box((0, -.10, bd / 2 - .02), (bw - .08, .04, bd - .06), .01); qg.box((0, -.045, bd / 2 + .004), (bw + .016, .026, bd + .016), .006); q.box((0, .30, bd - .05), (bw, .05, .075), .01); [q.box((s * (bw / 2 - .04), .30, bd / 2), (.075, .05, bd), .01) for s in (-1, 1)]; [q.box((s * (bw / 2 - .045), .15, bd - .05), (.085, .32, .085), .008) for s in (-1, 1)]; [qg.ball((s * (bw / 2 - .045), .36, bd - .05), .042, 10) for s in (-1, 1)]; qg.box((0, .329, bd - .05), (bw - .1, .010, .045))
    b = baluster(.28); [q.moved(b, (x, 0, bd - .05)) for x in np.linspace(-.25, .25, 5)]; [q.moved(b, (s * (bw / 2 - .04), 0, z)) for s in (-1, 1) for z in (.09, .19)]
    for bb, tgt in zip(bracket(.30, .34, .09), (q, qg)): [tgt.moved(bb[0], (s * .27, -.11, 0)) for s in (-1, 1)]
    many('4 balcony', [(q, CUT()), (qg, GOLD())], [(np.array([math.sin(a) * (half(WY)) + math.cos(a) * u, WY - .02, TZ + math.cos(a) * half(WY) - math.sin(a) * u]), a, 1) for a in np.arange(4) * PI / 2 for u in (-.98, 0, .98)])
    # frieze of dolphins and tridents
    band(bl, g, 4, half(5.4), FR, .31, out=.06); ap = half(5.4) + .065; D = dolphin(.40); E = Pile().add(np.concatenate(D.v) * [-1, 1, 1], [f[::-1] for f in D.f]); tr = Pile(); tr.tube([(0, -.12, .02), (0, .125, .02)], .009, 6); [tr.tube([(0, .0, .02), (s * .045, .02, .02), (s * .05, .06, .02), (s * .05, .115, .02)], [.008, .008, .008, .003], 6) for s in (-1, 1)]
    L = along(4, ap, 5); pos = [((x, FR + .155, z), a, 1) for x, z, a in L]; copies(tr.make('4 tridents', GOLD()), pos)
    for s, p in ((1, D), (-1, E)): copies(p.make('4 dolphins', GOLD()), [((x + math.cos(a) * -s * .19, FR + .145, z - math.sin(a) * -s * .19), a, 1) for (x, _, z), a, _ in pos])
    ring(c, 4, half(5.6), FR + .31, [(0, 0), (.08, 0), (.10, .05), (.10, .08), (0, .09)]); SL = T1 - .02; AP = W1t + .46; many('4 bracket', bracket(.42, .25, .10), [((x, SL, z), a, 1) for x, z, a in along(4, half(5.8), 9)]); ring(c, 4, W1t + .30, SL, [(-.8, 0), (.0, 0), (.06, .03), (.10, .035), (.13, .07), (.15, .09), (.15, .16), (.17, .18), (.17, .22), (-.8, .22)]); ring(g, 4, W1t + .30, SL + .165, [(.15, 0), (.19, .012), (.195, .03), (.19, .05), (.15, .058)])
    dentils(c, [(x, z) for x, _, z in poly(4, W1t + .30)], SL + .045, .05, .06, True); balustrade('4 balustrade', 4, W1t + .33, F2, .36, 22, posts=False); [p.make(n_, m) for p, n_, m in ((c, '4 mouldings', CUT()), (g, '4 gold', GOLD()), (bl, '4 lapis', LAPIS()))]
    # the Tritons on their pedestals
    q, qg = Pile(), Pile(); q.box((0, .24, 0), (.62, .48, .62), .025); q.box((0, .04, 0), (.72, .09, .72), .02); qg.box((0, .475, 0), (.70, .045, .70), .012); q.box((0, .52, 0), (.66, .05, .66), .012); [palmette(qg, (.315 * math.sin(a), .13, .315 * math.cos(a)), .32, a, 7) for a in np.arange(4) * PI / 2]; cr = W1t + .22; spots = [((sx * cr, F2 - .01, TZ + sz * cr), math.atan2(sx, sz), 1) for sx in (-1, 1) for sz in (1, -1)]; many('4 triton pedestal', [(q, CUT()), (qg, GOLD())], spots)
    for k, (v, f) in figs.load('triton').items(): copies(mesh('4 triton ' + k, v, f, BRASS(), angle=60), [((p[0], p[1] + .54, p[2]), t * .62 if abs(t) < 1.6 else t, 1.20) for p, t, _ in spots])
    if NIGHT: [lamp((math.sin(a) * 2.1, F2 + .25, TZ + math.cos(a) * 2.1), 20, (1., .48, .16), .15) for a in np.arange(4) * PI / 2]; [lamp((math.sin(a) * 2.75, 4.35, TZ + math.cos(a) * 2.75), 9, (1., .5, .18), .1) for a in (0, PI / 2, -PI / 2)]
# ---------------------------------------------------------------- 5 the octagon
def octagon():
    ap = lambda y: A2 + (A2t - A2) * (y - F2) / (T2 - F2); FR = 7.50; B = Blocks(41); WY, WH = F2 + .42, .84; layer(B, 8, ap, F2, FR, .14, .32, .22, {j: [(-.19, .19, WY, WY + WH)] for j in range(8)}); B.make('5 octagon stones'); d, c, g, bl = (Pile() for _ in range(4)); solid(d, 8, [(ap(F2) - .17, F2), (ap(T2) - .17, T2)]); d.make('5 core', DARK()); solid(c, 8, [(ap(FR) - .01, FR + .2), (ap(T2) - .01, T2 - .05)]); at8 = np.arange(8) * PI / 4
    many('5 window', window(.38, WH), [((math.sin(a) * ap(WY), WY, TZ + math.cos(a) * ap(WY)), turnm(a, TILT2), 1) for a in at8]); ring(c, 8, A2, F2, [(0, 0), (.14, 0), (.14, .10), (.10, .13), (.05, .18), (0, .20)]); ring(g, 8, A2, F2 + .10, [(.10, 0), (.14, .01), (.15, .025), (.13, .045), (.08, .05)])
    r = ap(6.9) / math.cos(PI / 8) + .03; many('5 column', slim(FR - F2 - .18, .078), [((math.sin(a) * r, F2 + .18, TZ + math.cos(a) * r), a, 1) for a in at8 + PI / 8]); band(bl, g, 8, ap(7.6), FR, .25, out=.10)
    for x, z, a in along(8, ap(7.6) + .105, 3): rosette(g, (x, FR + .125, z), .085, a, 10)
    SL = T2 - .04; many('5 bracket', bracket(.27, .20, .075), [((x, SL, z), a, 1) for x, z, a in along(8, ap(7.9), 3)]); ring(c, 8, A2t + .22, SL, [(-.7, 0), (0, 0), (.05, .03), (.08, .035), (.11, .08), (.11, .14), (.13, .155), (.13, .18), (-.7, .18)]); ring(g, 8, A2t + .22, SL + .125, [(.11, 0), (.15, .012), (.155, .028), (.15, .045), (.11, .05)]); balustrade('5 balustrade', 8, A2t + .22, F3 - .03, .30, 8); [p.make(n_, m) for p, n_, m in ((c, '5 mouldings', CUT()), (g, '5 gold', GOLD()), (bl, '5 lapis', LAPIS()))]
    if NIGHT: [lamp((math.sin(a) * 1.3, F3 + .18, TZ + math.cos(a) * 1.3), 9, (1., .48, .16), .1) for a in np.arange(6) * PI / 3]
# ---------------------------------------------------------------- 6 the round tower and the lantern
def fire(name, at, h, r, n, rng, core=True):
    """Living fire: twisting tongues that glow from white gold at the root to red at the tip, seen through at their edges."""
    m = MATS.get('fire')
    if not m:
        m = bpy.data.materials.new('fire'); m.use_nodes = True; k = N(m); MATS['fire'] = m; k.n.remove(k.n['Principled BSDF']); a = k('SeparateColor', {0: k('VertexColor', layer_name='heat').outputs[0]}).outputs[0]; f = k.math('SUBTRACT', 1., k('LayerWeight', {'Blend': .42}).outputs['Facing']); col = k.ramp(a, (0., (1., .52, .07)), (.28, (1., .36, .022)), (.62, (1., .17, .004)), (1., (.85, .05, .001))); pw = k.ramp(a, (0., 1.5), (.35, .9), (1., .34)); e = k('Emission', {0: col, 1: k.math('MULTIPLY', k.math('MULTIPLY', pw, k.math('ADD', .25, k.math('POWER', f, 1.3))), 2.5)}); al = k.math('MULTIPLY', k.math('POWER', f, .85), k.ramp(a, (0., 1.), (.6, .95), (1., .5)), clamp=True); mx = k('MixShader', {0: al}); k.to(mx.inputs[1], k('BsdfTransparent').outputs[0]); k.to(mx.inputs[2], e.outputs[0]); k.to(k.n['Material Output'].inputs[0], mx.outputs[0])
    P = Pile(); C = []
    for i in range(n):
        a = i * 2.39996; q = r * math.sqrt(i / max(n - 1, 1)); H = h * (1. - .50 * (q / r) ** 1.4) * rng.uniform(.78, 1.05); t = np.linspace(0, 1, 15); ph = rng.random() * 6; sw = h * .105 * t ** .8; cx = q * math.sin(a) * (1 - .55 * t ** 1.5) + sw * np.sin(t * 6.5 + ph); cz = q * math.cos(a) * (1 - .55 * t ** 1.5) + sw * np.cos(t * 5.2 + ph * 1.7); w = h * .088 * (1.1 - .35 * q / r) * np.sin(PI * (t ** .75 * .90 + .085)) ** 1.1 * (1 - .35 * t) + .002; P.tube(np.stack([at[0] + cx, at[1] + H * t, at[2] + cz], -1), w, 9); C.append(np.repeat(t * H / h * .55 + t * .45, 9))
    for i in range(n * 2): t = rng.random(); e = np.array(at) + [rng.normal(0, r * .9), h * (.7 + .65 * t), rng.normal(0, r * .9)]; P.tube([e, e + [0, .018 * (h + .3), 0]], [.007 * h, .002], 4); C.append(np.full(8, .45))
    o = mesh(name, np.concatenate(P.v), P.f, m, True, None, colours=dict(heat=np.stack([np.concatenate(C)] * 3, -1))); o.visible_shadow = False; return o
def lantern():
    R = lambda y: R3 + (R3t - R3) * (y - F3) / (T3 - F3); B = Blocks(51); m = 24; c, g, bl, br = (Pile() for _ in range(4)); at8 = np.arange(8) * PI / 4; layer(B, m, lambda y: R(y), F3, T3, .12, .30, .16, {j: [(-.2, .2, F3 + .20, F3 + .62)] for j in range(0, 24, 3)}); B.make('6 round stones'); d = Pile(); solid(d, m, [(R3 - .12, F3), (R3t - .12, T3)]); d.make('6 core', DARK())
    many('6 window', window(.25, .42, False), [((math.sin(a) * (R(8.5) + .0), F3 + .20, TZ + math.cos(a) * (R(8.5) + .0)), a, 1) for a in at8]); ring(c, m, R3, F3, [(0, 0), (.09, 0), (.09, .07), (.05, .11), (0, .12)]); band(bl, g, 48, R3t - .005, T3 - .20, .15, out=.05); [rosette(g, ((R3t + .05) * math.sin(a), T3 - .125, TZ + (R3t + .05) * math.cos(a)), .055, a, 8) for a in np.arange(24) * PI / 12]
    ring(c, 48, R3t, T3 - .03, [(-.5, 0), (.02, 0), (.06, .04), (.12, .05), (.16, .09), (.16, .15), (.18, .17), (.18, .19), (-.9, .19)]); ring(g, 48, R3t, T3 + .115, [(.16, 0), (.20, .012), (.205, .028), (.20, .045), (.16, .05)]); dentils(c, [(x, z) for x, _, z in poly(24, R3t + .05)], T3 + .02, .035, .05, True)
    RC = .92; many('6 lantern column', slim(HC, .072), [((RC * math.sin(a), FL, TZ + RC * math.cos(a)), a, 1) for a in at8 + PI / 8])
    # low gold grilles between the columns
    for a in at8:
        p, q = (np.array([RC * math.sin(a + s * .31), RC * math.cos(a + s * .31)]) for s in (-1, 1)); [g.tube([(p[0], FL + y, TZ + p[1]), (q[0], FL + y, TZ + q[1])], .013, 6) for y in (.05, .23)]; [g.tube([(*(w := p + (q - p) * k)[:1], FL + .05, TZ + w[1]), (w[0], FL + .23, TZ + w[1])], .008, 5) for k in np.linspace(.08, .92, 7)]
    # the bowl of the fire and the mirror behind it
    br.lathe([(.30, FL), (.34, FL + .03), (.16, FL + .09), (.14, FL + .15), (.30, FL + .22), (.46, FL + .33), (.50, FL + .36), (.47, FL + .38), (.38, FL + .33), (.02, FL + .30)], (0, 0, TZ + .12), 40); MC = (0, FL + .69, TZ - .42); MR = .58; q = Pile(); q.lathe([(.01, .0), (MR * .3, .008), (MR * .6, .035), (MR * .85, .075), (MR * .96, .10)], n=56, cap=False); RM = np.array([[1, 0, 0], [0, math.cos(-1.49), math.sin(-1.49)], [0, -math.sin(-1.49), math.cos(-1.49)]]).T; RM = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]); mir = Pile(); mir.moved(q, MC, RM); mir.make('6 mirror', stuff('mirror', (.66, .45, .17), .06, 1., bump=.01, fine=.2, hollow=0, tone=.04), angle=None); q = Pile(); q.lathe([(MR * .94, .08), (MR * .95, .115), (MR * 1.02, .125), (MR * 1.08, .10), (MR * 1.08, .05), (MR * 1.0, -.01), (.01, -.05)], n=56, cap=False); [q.ball((MR * 1.01 * math.sin(a), .12, MR * 1.01 * math.cos(a)), .022, 8) for a in np.arange(28) * PI / 14]; g.moved(q, MC, RM); [br.tube([(s * .42, FL, MC[2] - .05), (s * MR * 1.06, MC[1], MC[2])], .03, 8) for s in (-1, 1)]
    fire('6 great fire', (0, FL + .30, TZ + .14), 1.16, .31, 46, np.random.default_rng(3)); k = 180 if NIGHT else 60; lamp((0, FL + .85, TZ + .18), k, (1., .46, .14), .28)
    [p.make(n_, m_) for p, n_, m_ in ((c, '6 mouldings', CUT()), (g, '6 gold', GOLD()), (bl, '6 lapis', LAPIS()), (br, '6 bronze', BRASS()))]
# ---------------------------------------------------------------- 7 the crown
def crown():
    c, g, bl = Pile(), Pile(), Pile(); m = 48; ring(c, m, .84, LD, [(0, 0), (.17, 0), (.17, .08), (.155, .09), (-.0, .09)]); c.lathe([(.99, LD + .01), (.99, LD + .30)], (0, 0, TZ), m); band(bl, g, m, .99, LD + .10, .12, out=.02); [rosette(g, (1.012 * math.sin(a), LD + .16, TZ + 1.012 * math.cos(a)), .05, a, 8) for a in np.arange(24) * PI / 12]; ring(c, m, .99, LD + .22, cornice(.17, .13)); ring(g, m, .99, LD + .31, [(.155, 0), (.19, .01), (.195, .025), (.185, .045), (.14, .05)]); q = Pile(); palmette(q, (0, 0, 0), .26, 0, 5); at8 = np.arange(8) * PI / 4 + PI / 8; copies(q.make('7 palmettes', GOLD()), [((1.08 * math.sin(a), LD + .345, TZ + 1.08 * math.cos(a)), a, 1) for a in np.arange(16) * PI / 8])
    y = LD + .34; RD, HD = .93, .70; t = np.linspace(0, 1, 15); pr = [(RD * 1.03, y), (RD * 1.03, y + .07), (RD, y + .08)] + [(RD * math.cos(x * PI / 2 * .93), y + .08 + HD * math.sin(x * PI / 2 * .93)) for x in t[1:]]; dm = Pile(); dm.lathe(pr, (0, 0, TZ), 64); dm.make('7 dome', GOLD()); pt = [(RD * math.cos(x * PI / 2 * .93) + .008, y + .08 + HD * math.sin(x * PI / 2 * .93)) for x in t]
    for i in range(16): a = i * PI / 8; g.tube([(r * math.sin(a), h, TZ + r * math.cos(a)) for r, h in pt], .024, 5)
    for i in range(16):  # lapis drops between the ribs
        a = (i + .5) * PI / 8
        for x in (.16, .36, .55): r, h = RD * math.cos(x * PI / 2), y + .08 + HD * math.sin(x * PI / 2); s = .062 * (1 - x * .75); q = Pile(); q.ball((0, 0, 0), (s, s * 1.5, .022), 12); bl.moved(q, (r * math.sin(a), h, TZ + r * math.cos(a)), turnm(a, x * PI / 2)); u = np.linspace(0, 2 * PI, 15); q = Pile(); q.tube(np.stack([(s + .006) * np.sin(u), (s * 1.5 + .008) * np.cos(u), 0 * u + .008], -1), .009, 5); g.moved(q, (r * math.sin(a), h, TZ + r * math.cos(a)), turnm(a, x * PI / 2))
    for i in range(32): a = i * PI / 16; g.ball((RD * 1.035 * math.sin(a), y + .035, TZ + RD * 1.035 * math.cos(a)), .030, 6)
    yt = y + .08 + HD - .03; c.lathe([(.30, yt - .05), (.30, yt), (.28, yt + .02), (.27, yt + .07), (.32, yt + .09), (.32, yt + .12)], (0, 0, TZ), 40); g.lathe([(.27, yt + .025), (.285, yt + .04), (.27, yt + .055)], (0, 0, TZ), 40); g.lathe([(.32, yt + .085), (.34, yt + .105), (.32, yt + .125)], (0, 0, TZ), 40)
    for k, (v, f) in figs.load('poseidon').items(): place(mesh('7 poseidon ' + k, v, f, GOLD(), angle=70), (0, yt + .12, TZ), .12, 1.58)
    [p.make(n_, m_) for p, n_, m_ in ((c, '7 mouldings', CUT()), (g, '7 gold', GOLD()), (bl, '7 lapis', LAPIS()))]
    if NIGHT: lamp((-.5, yt + .35, TZ + .75), 10, (1., .6, .28), .1); lamp((.55, yt + .3, TZ + .6), 5, (1., .5, .2), .1)
def beams():
    """Two soft cones of light: thin air that glows, strongest near the fire and in the middle of the cone."""
    for name, d, L, r1, k in (('7 beam left', (-1, .10, .34), 24, 3.6, 1.), ('7 beam right', (1, .13, .16), 24, 3.6, 1.)):
        d = unit_(np.array(d, float)); c = np.array([0, FL + .74, TZ]) + d * .55; u = np.cross(d, [0, 1, 0]); u /= np.linalg.norm(u); w = np.cross(u, d)
        for q, (sz, pw) in enumerate(((1., .30), (.52, .34), (.22, .55))):
            n, a = 40, np.linspace(0, 2 * PI, 48, endpoint=False); t = np.linspace(0, 1, n) ** 1.5; r = (.34 + (r1 - .34) * t) * sz; V = (c + np.outer(t * L, d))[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * u + np.sin(a)[None, :, None] * w); v, f = figs.grid(V, True)
            m = MATS.get('beam%d' % q)
            if not m: m = bpy.data.materials.new('beam%d' % q); MATS['beam%d' % q] = m; m.use_nodes = True; x = N(m); x.n.remove(x.n['Principled BSDF']); h = x('SeparateColor', {0: x('VertexColor', layer_name='far').outputs[0]}).outputs[0]; fc = x.math('POWER', x.math('SUBTRACT', 1., x('LayerWeight', {'Blend': .5}).outputs['Facing'], clamp=True), 2.2); fall = x.math('POWER', x.math('SUBTRACT', 1., h, clamp=True), 2.4); e = x('Emission', {0: (1., .66, .32, 1.), 1: x.math('MULTIPLY', x.math('MULTIPLY', fc, fall), pw)}); s = x('AddShader'); x.to(s.inputs[0], x('BsdfTransparent').outputs[0]); x.to(s.inputs[1], e.outputs[0]); x.to(x.n['Material Output'].inputs[0], s.outputs[0])
            o = mesh(name, v, f, m, colours=dict(far=np.repeat(np.stack([t] * 3, -1), 48, 0))); o.visible_shadow = False; o.visible_diffuse = False
def unit_(v): return v / np.linalg.norm(v)
# ---------------------------------------------------------------- the country round it
def swell(x, z):
    """Height of the sea and how much foam lies on it."""
    d = np.maximum(outside(x, z) - .55, 0) + .25 * (fbm(x + 30, z, 1.6, 2) - .5); h = np.zeros_like(x); fm = np.zeros_like(x); far = np.clip(np.hypot(x, z) / 60, 0, 1)
    for a, l, am, ph, st in ((.5, 3.4, .060, 0., 1.6), (.9, 2.1, .035, 1., 1.5), (-.2, 5.6, .075, 2., 1.4), (1.5, 1.3, .018, 3., 1.3), (.2, .8, .010, .7, 1.2)): k = 2 * PI / l; p = k * (x * math.sin(a) + z * math.cos(a)) + ph + 2.2 * fbm(x + 50, z + 90, 7., int(ph) + 4); s = (.5 + .5 * np.sin(p)) ** st; h += am * 2 * (s - .4)
    ring_ = lambda c, w: np.exp(-((d - c) / w) ** 2); g = fbm(x + 70, z + 11, 2.4, 9); b = ring_(.85 + .5 * (g - .5), .13) * np.clip((g - .36) * 5, 0, 1); b2 = ring_(1.95 + .9 * (g - .5), .17) * np.clip((.60 - g) * 5, 0, 1); h += .30 * b + .26 * b2 + .12 * np.exp(-d / .25); fm = 1.10 * np.exp(-np.maximum(d, 0) / .40) + .95 * b + .8 * b2 + .55 * np.exp(-((d - .6) / .5) ** 2) * g * 1.3 + np.clip((h - .16) * 2.2, 0, .35) * (1 - far); return h, np.clip(fm, 0, 1.3), d
def sea():
    n = 760; s = np.linspace(-1, 1, n); sp = lambda k, a, b: np.sign(s) * (a * np.abs(s) + (b - a) * np.abs(s) ** 5); gx = sp(0, 10.5, 210.); gz = np.where(s < 0, -(10. * np.abs(s) + 330 * np.abs(s) ** 6), 9. * np.abs(s) + 26 * np.abs(s) ** 4); x, z = np.meshgrid(gx, gz); h, fm, d = swell(x, z); fl = np.clip(1 - (np.hypot(x, z) - 25) / 60, 0, 1); h = h * fl; sh = np.exp(-np.maximum(d, 0) / 2.1); deep, mid, shal = np.array([.004, .060, .135]), np.array([.006, .20, .27]), np.array([.050, .56, .50]); k = np.clip(np.exp(-np.maximum(d, 0) / 8.), 0, 1)[..., None]; c = deep * (1 - k) + mid * k; c = c * (1 - sh[..., None]) + shal * sh[..., None]; c = c * (1 + np.clip(h, -.1, .2)[..., None] * 1.6)
    if NIGHT: c = c * .55
    i = np.arange(n * n).reshape(n, n); q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); o = outside(x, z).ravel(); q = q[(o[q] > -.4).any(1)]
    m = bpy.data.materials.new('sea'); m.use_nodes = True; k_ = N(m); b = k_.n['Principled BSDF']; col = k_('VertexColor', layer_name='water').outputs[0]; f = k_('SeparateColor', {0: k_('VertexColor', layer_name='foam').outputs[0]}).outputs[0]; v = k_('TexVoronoi', {'Vector': k_('Mapping', {'Vector': k_.place(), 'Scale': (4.2, 4.2, 4.2)}).outputs[0]}, feature='DISTANCE_TO_EDGE'); nz = k_.noise(.30, 5, .65, dist=1.2); lace = k_.math('SUBTRACT', k_.math('MULTIPLY', k_.ramp(v.outputs[0], (.0, 1.), (.22, 0.)), .42), k_.math('MULTIPLY', nz, .95)); fo = k_.ramp(k_.math('ADD', f, lace), (.10, 0.), (.45, 1.)); k_.to(b.inputs['Base Color'], k_.mix(fo, col, (.86, .90, .88, 1.))); k_.to(b.inputs['Roughness'], k_.math('ADD', .075, k_.math('MULTIPLY', fo, .6))); b.inputs['IOR'].default_value = 1.33; b.inputs['Specular IOR Level'].default_value = .5 if NIGHT else .22
    hh = k_.math('ADD', k_.math('ADD', k_.noise(.55, 4, .5, dist=.6), k_.math('MULTIPLY', k_.noise(.16, 3), .35)), k_.math('MULTIPLY', fo, .5)); cd = k_('CameraData').outputs['View Distance']; bp = k_('Bump', {'Height': hh, 'Distance': .11}); k_.to(bp.inputs['Strength'], k_.ramp(k_.math('DIVIDE', cd, 200.), (.08, .55), (.5, .18))); k_.to(b.inputs['Normal'], bp.outputs[0]); MATS['sea'] = m
    mesh('sea', np.stack([x, h - .02, z], -1).reshape(-1, 3), q, m, colours=dict(water=c.reshape(-1, 3), foam=np.stack([fm.ravel()] * 3, -1)))
def spray():
    """Where a wave bursts on the rocks."""
    r = np.random.default_rng(9); V = []; octa = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float); fo = np.array([[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]]); pts, sz = [], []
    for x, z, H, n in ((-5.2, 4.4, 1.3, 7000), (-5.5, 1.2, 1.1, 3500), (5.4, 3.8, 1.2, 6000), (5.3, .2, .9, 2500), (-3.1, 5.15, .75, 3000), (3.2, 5.2, .8, 3000), (-5.1, -2.4, 1.1, 1000), (5.2, -2.6, 1.1, 1000)):
        o = unit_(np.array([x, 0, z])); a = r.normal(0, .55, n); d = np.stack([o[0] * np.cos(a) + o[2] * np.sin(a), 0 * a, o[2] * np.cos(a) - o[0] * np.sin(a)], -1); fn = r.integers(0, 9, n); vy = np.sqrt(2 * H * r.beta(2.2, 1.6, n)) * (1 + .12 * np.sin(fn * 2.4)); vh = r.uniform(.05, .42, n) * (1 + .5 * np.cos(fn * 1.7)); t = vy * r.uniform(.25, 1.5, n); y = vy * t - .5 * t ** 2; p = np.array([x, .05, z]) * [.985, 1, .985] + d * (vh * t)[:, None] + np.stack([0 * y, y, 0 * y], -1) + r.normal(0, .035, (n, 3)); k = y > 0; pts.append(p[k]); sz.append((r.gamma(2., .0036, n) * (1.3 - .5 * np.clip(y / H, 0, 1)))[k])
    p, s = np.concatenate(pts), np.clip(np.concatenate(sz), .003, .022); mesh('spray', (p[:, None] + octa * s[:, None, None] * [1, 1.35, 1]).reshape(-1, 3), (fo + np.arange(len(p))[:, None, None] * 6).reshape(-1, 3), stuff('spray', (.93, .96, .96), .5, hollow=0, bump=0, tone=0., emit=(.8, .9, .95), glow=.02 if NIGHT else .12), angle=None)
def mist():
    """The soft white of a burst: round puffs seen through at their edges and torn by noise."""
    m = bpy.data.materials.new('mist'); m.use_nodes = True; k = N(m); k.n.remove(k.n['Principled BSDF']); f = k.math('POWER', k.math('SUBTRACT', 1., k('LayerWeight', {'Blend': .5}).outputs['Facing'], clamp=True), 2.2); nz = k.ramp(k.noise(.16, 5, .65), (.42, 0.), (.72, 1.)); d = k('BsdfDiffuse', {0: (.95, .97, .98, 1.)}); e = k('Emission', {0: (.75, .85, .95, 1.), 1: .02 if NIGHT else .22}); ad = k('AddShader', {0: d.outputs[0], 1: e.outputs[0]}); mx = k('MixShader', {0: k.math('MULTIPLY', k.math('MULTIPLY', f, nz), .62)}); k.to(mx.inputs[1], k('BsdfTransparent').outputs[0]); k.to(mx.inputs[2], ad.outputs[0]); k.to(k.n['Material Output'].inputs[0], mx.outputs[0]); MATS['mist'] = m; r = np.random.default_rng(4); P = Pile()
    for x, z, H in BURST:
        o = unit_(np.array([x, 0, z])); sd = np.array([o[2], 0, -o[0]])
        for i in range(int(16 * H)): t = r.random(); q = r.normal(0, .5) * (1 - .3 * t); rr = H * r.uniform(.13, .26) * (1 - .45 * t); P.ball(np.array([x, .05, z]) * [.98, 1, .98] + o * (.25 * t + r.normal(0, .08)) + sd * q * H * .55 + [0, t * H * .85, 0], (rr, rr * 1.25, rr), 12)
    o = P.make('mist', m, angle=None); o.visible_shadow = False
BURST = ((-5.3, 4.5, 1.15), (-5.6, 1.2, 1.0), (5.5, 3.9, 1.1), (5.6, .2, .9), (-2.9, 5.5, .6), (3.2, 5.5, .6), (-5.1, -2.4, 1.1), (5.2, -2.6, 1.1))
def ship(sail=(.50, .030, .025)):
    """A round-bellied sea ship under sail, bow to +x, about 5 long."""
    hull, dk, g, sl, rp, oar = (Pile() for _ in range(6)); n, m = 34, 15; t = np.linspace(0, 1, n); X = -2.5 + 5 * t; sheer = .52 + 1.05 * np.clip((.24 - t) / .24, 0, 1) ** 2 + .55 * np.clip((t - .78) / .22, 0, 1) ** 2; keel = -.30 + .55 * np.clip((.16 - t) / .16, 0, 1) ** 1.6 + .16 * np.clip((t - .90) / .10, 0, 1) ** 2; wd = .56 * np.sin(PI * np.clip(t * .93 + .035, 0, 1)) ** .55; V = []
    for i in range(n): a = np.linspace(-1, 1, m); V.append(np.stack([np.full(m, X[i]) + .18 * (a ** 2 - .5) * (t[i] > .9), keel[i] + (sheer[i] - keel[i]) * np.abs(a) ** 2.2, wd[i] * np.sign(a) * np.abs(a) ** .55], -1))
    V = np.array(V); v, f = figs.grid(V); hull.add(v, np.r_[f, f[:, ::-1]]); dk.add(*figs.grid(np.stack([np.stack([X, sheer - .12, s * wd * .95], -1) for s in (1, -1)], 1)[3:-2]))
    for k, pl in ((-1, g), (1, g)): pl.tube(np.stack([X, sheer + .01, k * wd], -1), .032, 7); g.tube(np.stack([X[2:-2], sheer[2:-2] * .55, k * (wd[2:-2] + .012)], -1), .018, 6)
    a = np.linspace(0, 1, 16); g.tube(np.stack([-2.5 - .25 * np.sin(a * 2.4) + .30 * a ** 3, 1.55 + .75 * a, 0 * a], -1), .07 * (1 - .6 * a), 8); [g.tube(np.stack([-2.42 + .0 * a + .36 * a * math.cos(h), 2.25 + .36 * a * math.sin(h) + .0 * a, 0 * a], -1), .035 * (1 - a * .8), 6, side=(0, 0, 1)) for h in (.2, .7, 1.2)]; g.tube([(2.35, .05, 0), (2.75, .04, 0), (2.98, .05, 0)], [.10, .07, .05], 8); g.tube([(2.45, 1.05, 0), (2.62, 1.30, 0), (2.60, 1.55, 0), (2.48, 1.58, 0)], [.06, .05, .045, .02], 8)
    [g.ball((2.12, .52, s * .30), (.085, .06, .03), 10) for s in (-1, 1)]; rp.tube([(.25, .2, 0), (.25, 3.35, 0)], [.06, .035], 8); rp.tube([(.34, 3.0, -1.30), (.34, 3.02, 0), (.34, 3.0, 1.30)], [.022, .04, .022], 7)
    U, W = np.meshgrid(np.linspace(-1, 1, 20), np.linspace(0, 1, 16)); hw = 1.22 + .05 * W; by = .55 * np.sin(PI * np.clip(W * .86 + .07, 0, 1)) * (1 - .55 * U ** 2); P = np.stack([.38 + by, 2.97 - 2.05 * W + .10 * W * U ** 2, hw * U], -1); v, f = figs.grid(P); sl.add(v, np.r_[f, f[:, ::-1]]); R = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], float); sun = Pile(); at = lambda u, w: np.array([.40 + .55 * np.sin(PI * (w * .86 + .07)) * (1 - .55 * u ** 2), 2.97 - 2.05 * w, 1.24 * u])
    for s_ in (-1, 1):
        o = np.array([.020 * s_, 0, 0]); b = np.linspace(0, 2 * PI, 25); G_ = np.array([[at(.26 * q * math.sin(x), .5 + .155 * q * math.cos(x)) + o for x in b[:-1]] for q in (.02, .35, .7, 1.)]); g.add(*figs.grid(G_, True))
        for x in b[:-1:2]: g.add([at(.30 * math.sin(x - .1), .5 + .18 * math.cos(x - .1)) + o, at(.30 * math.sin(x + .1), .5 + .18 * math.cos(x + .1)) + o, at(.46 * math.sin(x), .5 + .275 * math.cos(x)) + o], [[0, 1, 2]])
    for s in (-1, 1): [rp.tube([(.25, 3.2, 0), (x, sheer[int((x + 2.5) / 5 * 33)], s * wd[int((x + 2.5) / 5 * 33)])], .010, 4) for x in (-1.2, -.3, 1.1)]; [oar.tube([(x, .42, s * .5), (x - .25, -.05, s * 1.25), (x - .32, -.2, s * 1.48)], [.018, .018, .04], 5) for x in np.linspace(-1.4, 1.5, 11)]
    rp.tube([(.25, 3.3, 0), (2.5, 1.2, 0)], .010, 4); rp.tube([(.25, 3.3, 0), (-2.3, 1.6, 0)], .010, 4); W = CEDAR(); return [(hull, stuff('hull', (.20, .075, .035), .4, 0., 'black_walnut_veneer_01', 1.2, .8, .2, coat=.3, hollow=.5)), (dk, stuff('deck', (.42, .25, .12), .6)), (g, GOLD()), (sl, stuff('sail%.2f' % sail[0], sail, .8, tex='rough_linen', size=1., texmix=.5, sheen=.2, hollow=.3)), (rp, W), (oar, W)]
def coast():
    """Alexandria far off on the sky line: low shore, palaces, a hill with a temple."""
    r = np.random.default_rng(3); m = stuff('haze', (.10, .10, .13) if not NIGHT else (.01, .015, .03), 1., hollow=0, bump=0, emit=(.34, .30, .36), glow=0. if NIGHT else .55); P = Pile(); x = np.linspace(-620, 620, 400); y = 1.5 + 9 * np.clip(fbm(x + 300, 0 * x, 60., 2) - .38, 0, 1) * 2.0 + 1.2 * fbm(x, 0 * x + 5, 9., 4); z = -260.; n = len(x); P.add(np.concatenate([np.stack([x, 0 * x - 1, 0 * x + z], -1), np.stack([x, y, 0 * x + z], -1)]), [[i, i + 1, n + i + 1, n + i] for i in range(n - 1)]); P.make('far coast', m, angle=None)
    if NIGHT: L = Pile(); [L.box((xx, np.interp(xx, x, y) + r.uniform(-.5, 1.5), z + 3), (.45, .5, .1)) for xx in r.uniform(-120, 120, 130)]; L.make('far lights', PANE(), angle=None)
def setting():
    sea(); spray(); mist(); coast()
    if NIGHT: [lamp(p, w, (1., .47, .13), .22) for p, w in (((-1.5, 1.5, 6.6), 26), ((1.5, 1.5, 6.6), 26), ((0, 1.9, 8.6), 22), ((-4.6, 1.3, 7.2), 16), ((4.9, 1.2, 6.9), 14), ((-7.6, 1.4, 3.), 14))]  # the fire's gleam on the water
    for i, (s, pl) in enumerate((((.50, .030, .025), [((-6.7, .0, 5.9), .55, .46), ((-13.2, .0, -38), .3, 1.0)]), ((.86, .76, .58), [((3.5, .0, 8.0), PI - .5, .44), ((13., .0, -36), PI - .4, 1.)]), ((.03, .12, .36), [((9.6, .0, -3.5), 2.4, .6), ((-17.5, 0, -52), .2, 1.2)]))): many(f'ship {i}', ship(s), pl); 
    if NIGHT: [lamp((p[0], .9, p[2] + .5), 4, (1., .5, .2), .2) for p in ((-6.7, 0, 5.9), (3.5, 0, 8.0))]
def build(look='living', land=True):
    global NIGHT; NIGHT = look == 'night'; rocks(); island(); court(); lower(); upper(); octagon(); lantern(); crown()
    if NIGHT: beams()
    own = [o for o in bpy.data.objects if o.type == 'MESH']; t = lambda m: sum(len(p.vertices) - 2 for p in m.polygons); K = {o.data.name: t(o.data) for o in own}; print('wonder triangles: with copies', sum(K[o.data.name] for o in own), 'different', sum(K.values())); by = {}; [by.__setitem__(o.name[0], by.get(o.name[0], 0) + K[o.data.name]) for o in own]; print('per level', by); big = sorted(((K[o.data.name], o.name) for o in own if o.data.users), reverse=True)[:0]
    
    V = [np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in own if o.name[0] in '12' or o.name.startswith('7 pos')]; print('box', np.min([v.min(0) for v in V], 0).round(2) * SCALE, np.max([v.max(0) for v in V], 0).round(2) * SCALE)
    print(sorted(((K[o.data.name] // 1000, o.name) for o in {o.data.name: o for o in own}.values()), reverse=True)[:16])
    if land: setting()
    bpy.context.view_layer.update(); S = Matrix.Scale(SCALE, 4)
    for o in bpy.data.objects:
        if o.type == 'LIGHT' and o.data.type == 'SUN': continue
        o.matrix_world = S @ o.matrix_world
def sky(kind):
    """The shared light, turned so that the sky behind the tower is at its best."""
    if kind == 'gold':
        o = light('gold', sun=(-48, 24), power=6.2, tint=(1., .57, .25), sky='kloofendal_48d_partly_cloudy_puresky', strength=.55, turn=75, exposure=.05); w = bpy.context.scene.world; n = N(w); bg = n.n['Background']; c = bg.inputs[0].links[0].from_socket; y = n.math('ABSOLUTE', n('SeparateXYZ', {0: n('TexCoord').outputs['Generated']}).outputs[2]); h = n.math('EXPONENT', n.math('MULTIPLY', y, -7.5)); cam = n('LightPath').outputs['Is Camera Ray']; h2 = n.math('EXPONENT', n.math('MULTIPLY', y, -15.)); lit = n.mix(n.math('MULTIPLY', h2, .85), n.mix(n.math('MULTIPLY', h, .62), n.mix(1., c, (.70, 1.08, 1.34, 1.), 'MULTIPLY'), (1.05, .86, .64, 1.)), (1.35, .70, .30, 1.)); n.to(bg.inputs[0], lit); n.to(bg.inputs[1], n.math('ADD', .40, n.math('MULTIPLY', cam, .62))); return o
    if kind == 'night':  # a deep blue sky with stars for the eye, the soft dusk picture for the light
        o = light('night', sun=(35, 40), power=.75, tint=(.42, .58, 1.), strength=.20, exposure=.30); w = bpy.context.scene.world; n = N(w); bg = n.n['Background']; d = n('TexCoord').outputs['Generated']; y = n.math('ABSOLUTE', n('SeparateXYZ', {0: d}).outputs[2]); c = n.ramp(y, (0., (.085, .085, .17)), (.10, (.030, .048, .125)), (.45, (.006, .014, .055)), (1., (.002, .005, .025))); v = n('TexVoronoi', {'Vector': d, 'Scale': 210.}); br = n('SeparateColor', {0: v.outputs['Color']}).outputs[0]; st = n.math('MULTIPLY', n.ramp(v.outputs['Distance'], (.03, 1.), (.17, 0.)), n.math('POWER', n.ramp(br, (.66, 0.), (1., 1.)), 1.8)); c = n.mix(1., c, n.mix(1., (.80, .88, 1., 1.), st, 'MULTIPLY'), 'ADD'); b2 = n('Background', {0: c, 1: 1.}); mx = n('MixShader', {0: n('LightPath').outputs['Is Camera Ray']}); n.to(mx.inputs[1], bg.outputs[0]); n.to(mx.inputs[2], b2.outputs[0]); n.to([q for q in w.node_tree.nodes if q.type == 'OUTPUT_WORLD'][0].inputs[0], mx.outputs[0]); return o
    return light(kind)
VIEWS = dict(front=((-2.2, 3.4, 31.5), (0, 5.75, 0), 27), hero=((-9.3, 1.5, 17.), (.1, 5.55, 0), 40.5), lantern=((-1.15, 9.7, 6.9), (.0, 10.72, TZ), 37), triton=((-4.6, 6.6, 6.2), (-1.9, 6.5, 1.2), 30), gate=((-3.6, 2.2, 10.6), (-.2, 2.35, 2.), 30))
if __name__ == '__main__':
    import argparse; a = argparse.ArgumentParser(); a.add_argument('--view', default='hero'); a.add_argument('--light', default='gold'); a.add_argument('--w', type=int, default=560); a.add_argument('--h', type=int, default=700); a.add_argument('--s', type=int, default=12); a.add_argument('--look', default=''); a.add_argument('--bare', action='store_true'); a.add_argument('--out', default=''); o = a.parse_args()
    t = time.time(); start(); sky(o.light); build(o.look or ('night' if o.light in ('night', 'dusk') else 'living'), not o.bare); print('built in', round(time.time() - t, 1))
    bpy.context.scene.cycles.transparent_max_bounces = 48
    for v in o.view.split(','): camera(*VIEWS[v]); f = o.out or f'out/alexandria-{v}-{o.light}.png'; picture(f, o.w, o.h, o.s); bloom(f)
