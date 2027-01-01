"""The Colossus of Rhodes: Helios in polished bronze and gold over the harbour mole, torch lifted, the sea wind in his crimson cloak.
Made by: python3 rhodes_body.py X.png; python3 rhodes_cloth.py kilt; python3 rhodes_cloth.py cloak; python3 rhodes_hair.py; then python3 rhodes.py --view hero
The seven levels, from the ground up (every mesh begins with the name of its level):
  1 mole      the harbour mole of great blocks, its paving, the round steps
  2 drum      the round marble drum, its mouldings, the gold frieze of ships and waves, the ships' prows
  3 beacons   cornice and upper plinth; the two columns with the deer, the fire bowls
  4 legs      his legs, greaves, sandals
  5 torso     trunk, kilt, belt
  6 arms      both arms, bracers, armbands, the cloak with its clasps, the bow
  7 head      head, curls, crown of rays, the torch with its fire"""
from orn import *; import human, rhodes_body as RB, trimesh
from human import unit
S, YP = 4.30, 2.50; X0, Y0, Z0 = .30, YP + .8455 * S, -.05
def world(v): return np.asarray(v) * S + np.array([X0, Y0, Z0])
HELIOS = lambda: stuff('helios', (.93, .40, .135), .22, 1., bump=.05, fine=.05, hollow=.90, hollowsize=.45, dirt=(.26, .15, .06), tone=.14)
ENAMEL = lambda: stuff('cloak', (.50, .020, .016), .33, .0, bump=.06, fine=.02, hollow=.75, hollowsize=.35, dirt=(.28, .05, .08), tone=.14, coat=.55)
STONE = lambda: stuff('mole stone', (.70, .58, .43), .75, 0., 'white_sandstone_blocks_02', 3., .5, .35, .03, .8, .3, worn=(.84, .74, .58), dirt=(.42, .28, .16), rounded=.015)
def warm(name, col, glow): return stuff(name, (0, 0, 0), .4, emit=col, glow=glow, hollow=0, bump=0)
# ---------------------------------------------------------------- helpers
def wrap(p, R):
    """A flat piece (x along, z out) bent round a drum of radius R."""
    q = Pile(); v = np.concatenate(p.v); a = v[:, 0] / R; r = R + v[:, 2]; q.v = [np.stack([r * np.sin(a), v[:, 1], r * np.cos(a)], -1)]; q.f = p.f; q.n = len(v); return q
def turned(a): return a * 2 * PI
def ring_blocks(o, r0, r1, y0, y1, n, gap=.012, bev=.02, shift=0., m=5):
    """A course of curved blocks."""
    for i in range(n):
        a0, a1 = (i + shift) * 2 * PI / n + gap / r1, (i + 1 + shift) * 2 * PI / n - gap / r1; a = np.linspace(a0, a1, m); sec = [(r0, y0), (r1, y0), (r1, y1 - bev), (r1 - bev, y1), (r0, y1)]; P = np.array([[r * math.sin(x), y, r * math.cos(x)] for x in a for r, y in sec]); k = 5
        o.add(P, [[j * k + q, j * k + (q + 1) % k, (j + 1) * k + (q + 1) % k, (j + 1) * k + q] for j in range(m - 1) for q in range(k)] + [list(range(k))[::-1], [(m - 1) * k + q for q in range(k)]])
def bead_ring(o, R, y, r, n, flat=1.): [o.ball((R * math.sin(a), y, R * math.cos(a)), (r, r * flat, r), 8) for a in np.linspace(0, 2 * PI, n, endpoint=False)]
def grid_mesh(o, g, closed=False, back=False):
    m, n = g.shape[:2]; i = np.arange(m * n).reshape(m, n); j = np.roll(i, -1, 1) if closed else None; q = (np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1) if closed else np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1)).reshape(-1, 4); o.add(g.reshape(-1, 3), q[:, ::-1] if back else q)
# ---------------------------------------------------------------- 1 the mole
def mole():
    st, pv = Pile(), Pile(); rng = np.random.default_rng(4); W, D = 9.9, 8.6
    for c, (w, d, y0, y1) in enumerate(((W, D, -.35, .20), (W - .22, D - .22, .20, .58))):  # two courses of great blocks round the edge
        for (a, b, nn) in (((-w / 2, d / 2), (w / 2, d / 2), (0, 1)), ((w / 2, -d / 2), (-w / 2, -d / 2), (0, -1)), ((w / 2, d / 2 - 1.11), (w / 2, -d / 2 + 1.11), (1, 0)), ((-w / 2, -d / 2 + 1.11), (-w / 2, d / 2 - 1.11), (-1, 0))):
            a, b, nn = np.array(a), np.array(b), np.array(nn); L = np.linalg.norm(b - a); n = 7 + c; dd = (b - a) / L; cuts = np.r_[0, np.sort((np.arange(1, n) + rng.uniform(-.22, .22, n - 1)) / n), 1] * L
            for x0, x1 in zip(cuts, cuts[1:]): m = a + dd * (x0 + x1) / 2 - nn * .55 + nn * rng.uniform(-.012, .012); st.box((m[0], (y0 + y1) / 2, m[1]), (x1 - x0 - .02, y1 - y0 - .012, 1.1), .035, math.atan2(nn[0], nn[1]))
    st.box((0, .1, 0), (W - 1.5, .8, D - 1.5)); nx, nz = 9, 8; px, pz = (W - 1.3) / nx, (D - 1.3) / nz
    for i in range(nx):
        for j in range(nz): pv.box((-W / 2 + .65 + (i + .5) * px, .55, -D / 2 + .65 + (j + .5) * pz), (px - .016, .11, pz - .016), .012)
    st.make('mole blocks', STONE()); pv.make('mole paving', MARBLE())
    m = Pile()
    dk = Pile()
    for k in range(4): ring_blocks(dk if k == 3 else m, 2.3, 3.62 - .25 * k, .60 + .135 * k, .60 + .135 * (k + 1), 26 - 2 * k, shift=.5 * (k % 2), bev=.022)
    m.make('mole steps', MARBLE()); dk.make('mole step dark', stuff('porphyry', (.030, .10, .13), .2, tex='marble_01', size=2., texmix=.8, coat=.5, worn=(.16, .28, .30), hollow=.5)); b = Pile(); b.lathe([(.16, 0), (.17, .03), (.12, .08), (.10, .24), (.17, .33), (.18, .38), (.10, .44), (.02, .46)], n=20); o = b.make('mole bollard', BRONZE()); copies(o, [((x, .58, z), 0, 1) for x in (-4.5, 4.5) for z in (-3.6, -1.2, .6)])
# ---------------------------------------------------------------- 2 the drum
RD = 2.42
def hull(n=24): return np.linspace(-1, 1, n)
def relief_ship():
    """A galley under sail, a flat relief about 1 wide, foot at 0."""
    q = Pile(); x = hull(); keel = .05 + .13 * np.abs(x) ** 3.2; deck = .17 + .10 * np.abs(x) ** 2.4 + .02 * x; X = x * .44
    P = []; 
    for d, z in ((0, .0), (.012, .03), (.05, .052), (.5, .066), (.95, .05), (1., .0)): P.append(np.stack([X, keel + (deck - keel) * d, np.full(24, z)], -1))
    grid_mesh(q, np.array(P)); q.tube(np.stack([X, deck, np.full(24, .045)], -1), .014, 6); q.tube(np.stack([X, keel * .45 + deck * .55, np.full(24, .062)], -1), .008, 6)
    k = np.linspace(0, 1, 12); q.tube(np.stack([-.405 - .07 * np.sin(k * PI), .215 + .25 * k, .03 + 0 * k], -1) + np.stack([.09 * k ** 3, 0 * k, 0 * k], -1), .020 * (1.1 - .6 * k), 6)  # the stern curls in
    q.tube(np.stack([.405 + .045 * np.sin(k * PI * .9), .215 + .17 * k, .03 + 0 * k], -1), .018 * (1.1 - .5 * k), 6); q.tube([(.38, .10, .04), (.50, .085, .04), (.56, .085, .035)], [.03, .018, .006], 6)  # stem and ram
    for i in range(9): a = -.30 + i * .07; q.tube([(a + .03, .165, .065), (a - .05, .02, .085)], [.006, .008], 5)
    q.tube([(0, .17, .03), (0, .66, .03)], .013, 6); q.tube([(-.25, .60, .05), (0, .625, .05), (.25, .60, .05)], .010, 6); u = np.linspace(-1, 1, 11); t = np.linspace(0, 1, 7); U, T_ = np.meshgrid(u, t); grid_mesh(q, np.stack([U * (.235 - .03 * np.sin(PI * T_)) + .03 * T_, .60 - .33 * T_ + .02 * (1 - U ** 2), .035 + .055 * np.sin(PI * (T_ * .8 + .15)) * (1 - .6 * U ** 2) + .005 * np.cos(U * 14)], -1)[::-1]); return q
def scroll_wave(n, L, h):
    """The running dog: waves that roll after one another."""
    q = Pile(); w = L / n
    for i in range(n): t = np.linspace(0, 1, 22); a = PI * 1.12 - t * 2.9 * PI; r = h * .44 * (1 - .74 * t); c = np.array([w * .60, h * .54]); x = c[0] + r * np.cos(a); y = c[1] + r * np.sin(a); x = np.r_[-.1 * w, w * .10, x]; y = np.r_[h * .06, h * .12, y]; q.tube(np.stack([x + i * w - L / 2, y, np.full(len(x), .018)], -1), h * np.r_[.055, .075, .095 * (1 - .55 * t)], 6)
    return q
def dolphin():
    q = Pile(); t = np.linspace(0, 1, 16); x = -.17 + .34 * t; y = .15 * np.sin(PI * (t * .92 + .04)) + .02; r = .062 * np.sin(PI * np.clip(t * .88 + .10, 0, 1)) ** .8 * (1 - .45 * (1 - t)) + .002; q.tube(np.stack([x, y, 0 * t + .02], -1), r, 10, flat=.8); q.tube([(.165, .045, .02), (.19, .020, .022), (.215, .005, .02)], [.022, .016, .006], 6)
    for a, b in (((-.165, .045, .02), (-.235, .035, .02)), ((-.165, .045, .02), (-.20, -.02, .02)), ((-.005, .195, .02), (-.05, .25, .02)), ((.06, .13, .035), (.02, .075, .05))): a, b = np.array(a), np.array(b); q.tube([a, (a + b) / 2 + [.008, .004, 0], b], [.022, .026, .003], 6, flat=.5)
    return q
def prow():
    """A bronze ship's beak that stands out of the wall (+z)."""
    b, g = Pile(), Pile(); k = np.linspace(0, 1, 12); a = np.linspace(0, 1, 9); R = []
    for t in k: w = .23 * (1 - t ** 1.7) + .022; top = .25 + .20 * t ** 2; low = -.20 + .10 * t; side = [(w * math.cos(PI / 2 * x) ** .55, low + (top - low) * (1 - math.cos(PI / 2 * x) ** .9 if 0 else x ** .8)) for x in a]; side = [(w * (math.sin(PI / 2 * min(1, x * 1.25 + .02)) ** .7), low + (top - low) * x) for x in a]; R.append([(s * x, y, .62 * t) for s, L in ((-1, side), (1, side[::-1])) for x, y in L])
    R = np.array(R); grid_mesh(b, R, closed=True); b.add(R[-1], [list(range(len(R[-1])))]); 
    for s in (-1, 1):
        for f in (.45, .72): g.tube([(s * (.23 * (1 - t ** 1.7) + .030), (-.20 + .10 * t) + (.45 + .10 * t + .10 * t) * f, .62 * t) for t in k], .017, 6)
        g.tube([(s * (.23 * (1 - t ** 1.7) + .022), .25 + .20 * t ** 2, .62 * t) for t in k], .024, 6); g.ball((s * .165, .10, .36), (.02, .055, .065), 10)
    t = np.linspace(0, 1, 20); an = t * 3.9; g.tube(np.stack([0 * t, .42 + .42 * t ** .9 - .18 * np.clip(t - .55, 0, 1) ** 1.2, .62 + .10 * np.sin(t * 2.2) - .34 * t ** 2.2], -1), .050 * (1.1 - .75 * t), 8); g.ball((0, .74, .33), .05, 10)
    for y, L in ((-.14, .30), (-.05, .36), (.04, .30)): g.box((0, y, .58 + L / 2), (.10, .035, L), .012); g.box((0, y, .58 + L), (.16, .045, .03), .01)
    b.box((0, -.05, .66), (.07, .25, .22), .02); return b, g
def drum():
    m, g, lp = Pile(), Pile(), Pile(); y = 1.14
    m.lathe([(RD + .22, y), (RD + .22, y + .07), (RD + .20, y + .10), (RD + .13, y + .12), (RD + .13, y + .20), (RD + .06, y + .22), (RD, y + .26)], n=128); g.lathe([(RD + .10, y + .115), (RD + .185, y + .13), (RD + .205, y + .16), (RD + .185, y + .19), (RD + .10, y + .205)], n=128, cap=False)
    lp.lathe([(RD, y + .25), (RD, 2.06)], n=128); g.lathe([(RD, y + .25), (RD + .035, y + .255), (RD + .035, y + .285), (RD, y + .29)], n=128, cap=False); g.lathe([(RD, 2.03), (RD + .035, 2.035), (RD + .035, 2.065), (RD, 2.07)], n=128, cap=False)
    wrap(scroll_wave(7, RD * 2 * PI / 12, .17), RD).make('drum waves', GOLD(), angle=None); o = bpy.context.scene.collection.objects[-1]; copies(o, [((0, y + .28, 0), i * PI / 6, 1) for i in range(12)])
    o = wrap(relief_ship(), RD).make('drum ship', GOLD(), angle=None); A6 = [i * PI / 3 for i in range(6)]; copies(o, [((0, 1.535, 0), a, (1, .80, 1)) for a in np.array(A6)] )
    o = wrap(dolphin(), RD).make('drum dolphin', GOLD(), angle=None); copies(o, [((0, 1.66 if s < 0 else 1.60, 0), a + s * .335, 1.15) for a in A6 for s in (-1, 1)])
    b, q = prow(); places = [((RD * .985 * math.sin(a), 1.66, RD * .985 * math.cos(a)), a, .82) for a in np.array(A6) + PI / 6]; copies(b.make('drum prow', BRONZE(), angle=40), places); copies(q.make('drum prow gold', GOLD(), angle=40), places)
    m.make('drum stone', MARBLE()); g.make('drum gold', GOLD()); lp.make('drum lapis', LAPIS())
# ---------------------------------------------------------------- 3 cornice, beacons
def deer():
    """A standing stag, cast in gold: limbs melted together, then smoothed."""
    p = Pile(); T = lambda pts, r, n=14: p.tube(pts, r, n)
    T([(-.34, .60, 0), (-.30, .62, 0), (-.16, .625, 0), (.02, .60, 0), (.18, .62, 0), (.28, .66, 0), (.34, .68, 0)], [.05, .105, .118, .108, .128, .112, .05], 18); T([(.22, .66, 0), (.33, .80, 0), (.39, .93, 0), (.42, 1.02, 0)], [.115, .080, .058, .050]); T([(.38, 1.03, 0), (.45, 1.04, 0), (.54, 1.00, 0), (.60, .975, 0)], [.045, .060, .040, .026])
    for s in (-1, 1):
        T([(.24, .58, s * .055), (.255, .42, s * .065), (.25, .27, s * .062), (.255, .13, s * .062), (.27, .03, s * .062)], [.062, .040, .026, .019, .023] if 1 else 0, 10); T([(-.27, .60, s * .05), (-.25, .47, s * .066), (-.31, .30, s * .066), (-.295, .15, s * .066), (-.28, .03, s * .066)], [.095, .068, .028, .020, .024], 10); T([(.40, 1.05, s * .04), (.35, 1.09, s * .10), (.33, 1.10, s * .135)], [.018, .022, .004], 8)
    T([(-.34, .64, 0), (-.40, .66, 0), (-.43, .60, 0)], [.03, .028, .006], 8); o = p.make('beacons deer', GOLD(), angle=None); bpy.context.view_layer.objects.active = o; d = o.modifiers.new('r', 'REMESH'); d.mode = 'VOXEL'; d.voxel_size = .013; d.use_smooth_shade = True; bpy.ops.object.modifier_apply(modifier='r'); d = o.modifiers.new('s', 'SMOOTH'); d.factor = .6; d.iterations = 7; bpy.ops.object.modifier_apply(modifier='s'); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = .35; bpy.ops.object.modifier_apply(modifier='d')
    a = Pile()
    for s in (-1, 1):
        t = np.linspace(0, 1, 12); C = np.stack([.39 - .16 * np.sin(t * 2.2) + .05 * t, 1.07 + .40 * t, s * (.03 + .17 * np.sin(t * 1.9))], -1); a.tube(C, .017 * (1.15 - .85 * t), 7)
        for k, L in ((2, .11), (5, .13), (8, .11)): c = C[k]; a.tube([c, c + [L * .6, L * .35, s * .02], c + [L * .8, L * 1.05, s * .03]], [.012, .010, .003], 6)
    return o, a.make('beacons antlers', GOLD(), angle=None)
COLX, COLZ = 4.30, 3.05
def beacons():
    m, g, lp = Pile(), Pile(), Pile(); y = 2.06; n = 128
    m.lathe([(RD, y), (RD + .05, y + .01), (RD + .05, y + .05), (RD + .12, y + .09), (RD + .30, y + .11), (RD + .30, y + .20), (RD + .33, y + .215), (RD + .36, y + .27), (RD + .36, y + .30), (RD + .20, y + .32), (1.5, y + .32)], n=n); g.lathe([(RD + .33, y + .20), (RD + .385, y + .225), (RD + .385, y + .255), (RD + .33, y + .275)], n=n, cap=False)
    for i in range(84): a = i * 2 * PI / 84; m.box(((RD + .16) * math.sin(a), y + .065, (RD + .16) * math.cos(a)), (.09, .085, .16), .01, a)
    m.lathe([(2.20, y + .31), (2.20, y + .36), (2.14, y + .39), (2.10, y + .41), (1.5, y + .44)], n=n); g.lathe([(2.10, y + .385), (2.17, y + .40), (2.17, y + .425), (2.08, y + .44), (0.01, y + .44)], n=n, cap=False)
    m.make('beacons cornice', MARBLE()); g.make('beacons cornice gold', GOLD())
    c, k = Pile(), Pile(); c.box((0, .17, 0), (.86, .34, .86), .025); c.box((0, .42, 0), (.70, .18, .70), .02); q, r = Pile(), Pile(); ionic(2.05, .20, q, r, 16); c.moved(q, (0, .51, 0)); k.moved(r, (0, .51, 0)); c.box((0, 2.64, 0), (.62, .16, .62), .02); k.sweep([(0, 0), (.04, .01), (.04, .05), (0, .06)], [(x * .31, 2.66, z * .31) for x, z in ((-1, 1), (1, 1), (1, -1), (-1, -1))], True); [rosette(k, (.0 + .431 * math.sin(a), .18, .431 * math.cos(a)), .12, a) for a in (0, PI / 2, -PI / 2)]
    P = [((s * COLX, .60, COLZ), 0, 1) for s in (-1, 1)]; copies(c.make('beacons column', MARBLE()), P); copies(k.make('beacons column gold', GOLD()), P); o, a = deer(); P = [((s * (COLX - .04), .60 + 2.72, COLZ), (0 if s < 0 else PI) , .78) for s in (-1, 1)]; copies(o, P); copies(a, P)
    t = Pile(); tripod(t, (0, 0, 0), 1.05, .34); P = [((s * 3.42, .60, 3.55), 0, 1) for s in (-1, 1)]; copies(t.make('beacons fire bowl', GOLD()), P)
    for i, s in enumerate((-1, 1)): fire((s * 3.42, 1.56, 3.55), .62, .22, 20 + i, 'beacons fire'); lamp((s * 3.42, 2.05, 3.65), 45 * NIGHT, (1., .42, .12), .2)
NIGHT = 1.
def fire(at, h, r, seed, name):
    """Tongues that lean with the wind, white-gold at the heart and red at the tips; thin edges let the sky through."""
    k = 'fire'
    if k not in MATS:
        m = bpy.data.materials.new(k); m.use_nodes = True; n = N(m); n.n.remove(n.n['Principled BSDF']); c = n('VertexColor', layer_name='heat').outputs[0]; e = n('Emission', {'Color': c, 'Strength': 2.3}); tr = n('BsdfTransparent'); f = n('LayerWeight', {'Blend': .42}).outputs['Facing']; a = n('VertexColor', layer_name='thin').outputs[0]; mx = n('MixShader', {0: n.math('MULTIPLY', n.math('SUBTRACT', 1., n.math('POWER', f, 2.6)), a)}); n.to(mx.inputs[1], tr.outputs[0]); n.to(mx.inputs[2], e.outputs[0]); n.to(n.n['Material Output'].inputs[0], mx.outputs[0]); MATS[k] = m
    rng = np.random.default_rng(seed); p = Pile(); H, TH = [], []; lev = np.array([(0, 1., .66, .10), (.3, 1., .47, .03), (.6, 1., .29, .008), (1., .80, .12, .002)])
    for i in range(15):
        a = i * 2.4; q = r * (.0 if i == 0 else .28 + .62 * rng.random()); L = h * (1. if i == 0 else rng.uniform(.38, .86) * (1 - .30 * q / r)); t = np.linspace(0, 1, 18); w = r * (.52 if i == 0 else rng.uniform(.24, .42)); ph = rng.random() * 6; sw = .16 * L * t * np.sin(t * 6.5 + ph); P = np.stack([at[0] + q * math.sin(a) * (1 - .75 * t ** 1.2) + sw + .24 * L * t ** 1.7, at[1] + L * t - .05 * h, at[2] + q * math.cos(a) * (1 - .75 * t ** 1.2) + .10 * L * t * np.cos(t * 5.5 + ph)], -1); R = 1.12 * w * np.sin(PI * (t ** .75 * .90 + .09)) ** 1.25 * (1 - .35 * t) + .003; p.tube(P, R, 12); x = np.clip((P[:, 1] - at[1]) / h * .75 + t * .35, 0, 1); H.append(np.repeat(np.stack([np.interp(x, lev[:, 0], lev[:, j]) for j in (1, 2, 3)], -1), 12, 0)); TH.append(np.repeat(np.clip(1.25 - t, .25, 1), 12))
    th = np.concatenate(TH); o = mesh(name, np.concatenate(p.v), p.f, MATS[k], colours=dict(heat=np.concatenate(H), thin=np.stack([th] * 3, -1))); o.visible_shadow = False; return o
# ---------------------------------------------------------------- 4 to 7 Helios
class Man:
    def __init__(o):
        o.b = RB.body(); o.v = o.b.pose(RB.STANCE); o.q = o.b.q2; W = o.b.S2 @ o.b.W0; o.w = lambda *n: W[:, [human.BONES.index(x) for x in n]].sum(1); o.f3 = np.r_[o.q[:, :3], o.q[:, [0, 2, 3]]]; o.P, o.G = o.b.P, o.b.G
    def part(o, *n, k=.3): w = o.w(*n); return trimesh.Trimesh(o.v, o.f3[(w[o.f3] > k).all(1)], process=False)
    def bone(o, a, b): d = o.P[b] - o.P[a]; L = np.linalg.norm(d); d = d / L; u = unit(A3(0, 0, 1) - d * d[2]); return o.P[a], d, L, u, np.cross(d, u)
    def sleeve(o, a, b, ts, angs, mesh_, lift=.006, smooth=(1, 1.5), closed=False):
        """Points of a shell that follows the limb: rows along ts, columns round it; angle 0 is the front."""
        from scipy.ndimage import gaussian_filter
        c, d, L, u, w = o.bone(a, b); T_, N_ = np.meshgrid(ts, angs, indexing='ij'); dr = np.cos(N_)[..., None] * u + np.sin(N_)[..., None] * w; base = c + d * (T_ * L)[..., None]; loc, ri, _ = mesh_.ray.intersects_location((base + dr * .30).reshape(-1, 3), -dr.reshape(-1, 3), multiple_hits=False); r = np.full(T_.size, np.nan); r[ri] = .30 - np.linalg.norm(loc - (base + dr * .30).reshape(-1, 3)[ri], axis=1); r = r.reshape(T_.shape); m = np.nanmedian(r, axis=1, keepdims=True); r = np.where(np.isnan(r) | (r > m * 1.9), m, r); r = gaussian_filter(r, smooth, mode=('nearest', 'wrap' if closed else 'nearest')); return base + dr * (r + lift)[..., None], dr
A3 = lambda *v: np.array(v, float)
def cut(M, name, keep, ratio, mat):
    """A piece of the body as its own mesh, with as many triangles as it needs."""
    f = M.q[keep[M.q].all(1)]; u = np.unique(f); i = np.full(len(M.v), -1); i[u] = np.arange(len(u)); o = mesh(name, world(M.v[u]), i[f], mat); bpy.context.view_layer.objects.active = o; d = o.modifiers.new('d', 'DECIMATE'); d.ratio = ratio; bpy.ops.object.modifier_apply(modifier='d'); o.data.polygons.foreach_set('use_smooth', np.ones(len(o.data.polygons), bool)); return o
def shell(name, g, mat, thick=.03, closed=False):
    p = Pile(); grid_mesh(p, g, closed); o = p.make(name, mat, angle=None); m = o.modifiers.new('s', 'SOLIDIFY'); m.thickness = thick; m.offset = 0; return o
def rim(p, pts, r, closed=False, n=8): pts = np.asarray(pts); p.tube(np.r_[pts, pts[:1]] if closed else pts, r, n)
def seams(M, name, mesh_, cuts, every=.135):
    """Where the cast plates meet: a hair-fine joint and a row of small rivets beside it. cuts: [(point, normal)] in the man's own metres."""
    J, R = Pile(), Pile()
    for c, nn in cuts:
        nn = unit(np.asarray(nn, float))
        for k, off in enumerate((0., .011)):
            s_ = mesh_.section(plane_origin=c + nn * off, plane_normal=nn)
            if s_ is None: continue
            p = max(s_.discrete, key=lambda q: np.linalg.norm(np.diff(q, axis=0), axis=1).sum()); p = world(p); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; n = int(l[-1] / (every if k else .05)); p = np.stack([np.interp(np.linspace(0, l[-1], n, endpoint=bool(1 - k)), l, p[:, i]) for i in range(3)], -1)
            if k: [R.ball(x, .0165, 6) for x in p]
            else: J.tube(p, .0085, 5)
    J.make(name + ' joints', stuff('joint', (.16, .065, .025), .45, 1., hollow=0), angle=None); R.make(name + ' rivets', HELIOS(), angle=None)
def gold_key(grid, out, name, mat, band, pitch, lift=.018):
    """A Greek key laid on a cloth: grid (along, across, 3); band = the share of `across` it covers."""
    from scipy.ndimage import map_coordinates; nA, nC = grid.shape[:2]; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(grid[:, nC // 2], axis=0), axis=1))]; n = max(4, round(L[-1] / pitch)); Pl = Pile()
    def at(u, w): a = np.interp(u * L[-1], L, np.arange(nA)); k = [a, w * (nC - 1)]; return np.stack([map_coordinates(grid[..., i] + lift * out[..., i], k, order=1) for i in range(3)], -1)
    def strip(u0, u1, w0, w1): m = max(2, int((u1 - u0) * L[-1] / .05) + 2); j = max(2, int(abs(w1 - w0) * 10) + 2); U, W = np.meshgrid(np.linspace(u0, u1, m), np.linspace(w0, w1, j), indexing='ij'); i = np.arange(m * j).reshape(m, j); Pl.add(at(U.ravel(), W.ravel()), np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4))
    a, z = band; w = lambda x: a + (z - a) * x; strip(0, 1, w(0), w(.10)); strip(0, 1, w(.90), w(1))
    for i in range(n): u = lambda x: (i + x) / n; strip(u(0), u(1), w(.20), w(.29)); strip(u(.05), u(.17), w(.29), w(.80)); strip(u(.17), u(.80), w(.71), w(.80)); strip(u(.68), u(.80), w(.45), w(.71)); strip(u(.36), u(.68), w(.45), w(.54))
    return Pl.make(name, mat, angle=None)
def legs(M):
    gold = GOLD(); kl = (M.P['hips'] + M.G['hips'] @ A3(0, .02, 0)); up_ = M.G['hips'][:, 1]; M.h = (M.v - kl) @ up_; lw = M.w('thighL', 'thighR', 'shinL', 'shinR', 'footL', 'footR', 'hips'); cut(M, 'legs', (M.h < .03) & (lw > .5), .24, HELIOS()); [seams(M, 'legs ' + s, M.part('thigh' + s, 'shin' + s, k=.5), [(M.P['thigh' + s] * .36 + M.P['shin' + s] * .64, M.P['thigh' + s] - M.P['shin' + s])]) for s in 'LR']; G = Pile(); Lp = Pile()
    for s in 'LR':
        ms = M.part('shin' + s, 'foot' + s, k=.35); ts = np.linspace(.07, .86, 24); an = np.linspace(-1.9, 1.9, 33); g, _ = M.sleeve('shin' + s, 'foot' + s, ts, an, ms, .011); g[0, :] = g[0, :]; bend = np.cos(np.clip(an / 1.9, -1, 1) * PI / 2); c, d, L, u, w = M.bone('shin' + s, 'foot' + s); g = g - d * (L * (.085 * bend[None] * (1 - np.linspace(0, 1, 24)[:, None]) ** 2))[..., None]; W = world(g); shell('legs greave ' + s, W, gold, .03)
        edge = np.concatenate([W[0], W[1:, -1], W[-1, ::-1][1:], W[::-1, 0][1:-1]]); rim(G, edge, .034, True); inner = np.concatenate([W[2, 3:-3], W[3:-2, -4], W[-3, ::-1][4:-3], W[::-1, 3][3:-3]]); rim(G, inner, .012, True, 6)
        [G.ball(p, .022, 6) for p in edge[::3]]; c_ = W[5, 16]; f_ = unit(W[5, 16] - world(c + d * .2 * L)); yaw = math.atan2(f_[0], f_[2]); q = Pile()  # a sun on the shin
        for i in range(12): a = i * PI / 6; t = np.linspace(.07, .26 if i % 2 == 0 else .19, 5); q.tube(np.stack([t * np.sin(a), t * np.cos(a), .035 - .16 * t ** 1.5], -1), .024 * (1 - (t - .07) / .21) + .004, 5)
        q.ball((0, 0, .03), (.085, .085, .05), 14); G.moved(q, c_ + f_ * .02, yaw)
        # sandal: a sole along the foot and straps over it
        J = M.P['foot' + s]; R = M.G['foot' + s]; fx = unit(R[:, 2] * [1, 0, 1]); sx = np.cross([0, 1, 0], fx); V = M.v[M.w('foot' + s) > .5]; low = M.v[:, 1].min(); a, b_ = (V - J) @ fx, (V - J) @ sx; foot = V[:, 1] < low + .035; z0, z1 = a[foot].min(), a[foot].max(); zz = np.linspace(z0 - .006, z1 + .010, 22); hw = []
        for z in zz: m = foot & (np.abs(a - z) < .016); m = m if m.any() else foot & (np.abs(a - z) < .05); hw.append((b_[m].min() - .008, b_[m].max() + .008))
        hw = np.array(hw); from scipy.ndimage import gaussian_filter1d as gf; hw = gf(hw, 1.2, axis=0); k = (1 - np.abs(np.linspace(-1, 1, 22)) ** 6)[:, None]; mid = hw.mean(1, keepdims=True); hw = mid + (hw - mid) * (.35 + .65 * k); flat = lambda x, z: world(J * [1, 0, 1] + fx * z + sx * x + [0, low, 0]); out = [flat(x, z) for x, z in zip(hw[:, 1], zz)] + [flat(x, z) for x, z in zip(hw[::-1, 0], zz[::-1])]; out = [(p[0], 0, p[2]) for p in out]; G.sweep([(0, -.02), (.02, .0), (.02, .09), (0, .11)], [(x, YP - .01, z) for x, _, z in out], True); G.add([(x, YP + .075, z) for x, _, z in out], [list(range(len(out)))])
        for z in np.linspace(z0 + .098, z1 - .062, 6):
            near = np.abs(a - z) < .010; h = V[:, 1] - low; cx = b_[near].mean(); an = np.arctan2(h[near], b_[near] - cx); rr = np.hypot(h[near], b_[near] - cx); aa = np.linspace(.12, PI - .12, 18); r = np.array([rr[np.abs(an - x) < .2].max() if (np.abs(an - x) < .2).any() else np.nan for x in aa]); r = np.where(np.isnan(r), np.nanmean(r), r); r = np.minimum(gf(r, 1.), np.interp(z, zz, (hw[:, 1] - hw[:, 0]) / 2) / np.maximum(np.abs(np.cos(aa)), .2) - .004) + .005; rim(G, [flat(cx + q * math.cos(x), z) + [0, q * math.sin(x) * S, 0] for x, q in zip(aa, r)], .024)
    G.make('legs trim', gold, angle=None)
def torso(M):
    gold = GOLD(); tr = M.w('hips', 'spine', 'chest', 'neck', 'head', 'thighL', 'thighR', 'armL', 'armR'); cutarm = np.ones(len(M.v), bool)
    for s in 'LR': c, d, L, u, w = M.bone('arm' + s, 'fore' + s); t = (M.v - c) @ d / L; cutarm &= ~((t > .50) & (M.w('arm' + s, 'fore' + s, 'hand' + s) > .5))
    c = M.P['neck'] * .35 + M.P['head'] * .65; nu = unit(M.P['head'] - M.P['neck']); M.neck = (M.v - c) @ nu; hd = M.w('head', 'neck') > .5; cut(M, 'torso', (M.h > -.06) & cutarm & ~(hd & (M.neck > .004)) & (M.w('handL', 'handR', 'foreL') < .3), .30, HELIOS())
    k = np.load('out/rhodes-kilt.npz'); NL, NP = k['shape']; v = world(k['v']).reshape(NL, NP, 3); q = np.arange(NL * NP).reshape(NL, NP); o = shell('torso kilt', v, gold, .03, True); n = human.vnormals(k['v'], k['q']).reshape(NL, NP, 3); c = world(k['waist']).mean(0); n = n * np.sign((n * (v - c)).sum(-1).mean()); cl = lambda x: np.concatenate([x, x[:, :1]], 1)
    LB = stuff('enamel blue', (.020, .085, .42), .28, .1, bump=.05, hollow=.5, hollowsize=.12, coat=.5); P = Pile(); grid_mesh(P, cl(v + n * .020)[-8:-1]); P.make('torso kilt border', LB, angle=None); gold_key(np.moveaxis(cl(v)[-8:-1], 0, 1), np.moveaxis(cl(n)[-8:-1], 0, 1), 'torso kilt key', gold, (.02, .98), .30, .034)
    w = world(k['waist']); up_ = k['up']; r = unit((w - c) - np.outer((w - c) @ up_, up_)); from scipy.ndimage import gaussian_filter1d as gf; rr = gf(np.linalg.norm(w - c, axis=1), 4, mode='wrap'); w = c + r * rr[:, None]; B, L_ = Pile(), Pile(); w = w[::4]; r = r[::4]; lean = np.minimum(gf(k['high'], 8, mode='wrap')[::4] * S, 0)[:, None] / .13 * .8
    sec = [(-.02, -.13), (.05, -.13), (.06, -.10), (.045, -.085), (.045, .085), (.06, .10), (.05, .13), (-.02, .13)]; grid_mesh(B, np.array([w + r * (a + lean * b) + up_ * b for a, b in sec]), True, True); grid_mesh(L_, np.array([w + r * (.052 + lean * b) + up_ * b for b in (-.075, .075)]), True, True); L_.make('torso belt enamel', LB, angle=None); m = len(w)
    for i in range(0, m, 8):
        if min(i, m - i) > 3: q = Pile(); rosette(q, (0, 0, 0), .070, 0, 8); B.moved(q, w[i] + r[i] * .055, math.atan2(r[i][0], r[i][2]))
    f = w[0] + r[0] * .07; yaw = math.atan2(r[0][0], r[0][2]); q = Pile()  # the buckle: a sun with a face of fire
    for i in range(16): a = i * PI / 8; t = np.linspace(.13, .30 if i % 2 == 0 else .23, 6); q.tube(np.stack([t * np.sin(a), t * np.cos(a), .03 - .10 * t], -1), .030 * (1 - (t - .13) / .19) + .004, 6)
    q.ball((0, 0, .03), (.145, .145, .065), 20); q.tube([(.165 * math.sin(a), .165 * math.cos(a), .035) for a in np.linspace(0, 2 * PI, 33)], .018, 6); B.moved(q, f, yaw); B.make('torso belt', gold, angle=40); Pile().ball(f + r[0] * .085, (.075, .075, .03), 16).make('torso sun stone', stuff('sunstone', (.95, .22, .02), .08, 0., hollow=0, bump=0, coat=1., emit=(1., .22, .012), glow=.9), angle=None)
def arms(M):
    gold = GOLD(); G, L_ = Pile(), Pile(); LB = MATS['enamel blue']
    for s in 'LR':
        c, d, L, u, w = M.bone('arm' + s, 'fore' + s); t = (M.v - c) @ d / L; cut(M, 'arms ' + s, (t > .44) & (M.w('arm' + s, 'fore' + s, 'hand' + s) > .5), .26, HELIOS()); A_ = np.linspace(-PI, PI, 57)[:-1]; up_ = M.part('arm' + s, 'fore' + s, k=.5)
        g, dr = M.sleeve('arm' + s, 'fore' + s, np.linspace(.42, .56, 7), A_, up_, .007, (.6, 2), True); W = world(g); shell('arms band ' + s, W, gold, .03, True); [rim(G, W[j] + dr[j] * .012, .030, True) for j in (0, -1)]; [G.ball(W[3][i] + dr[3][i] * .02, .030, 8) for i in range(0, 56, 4)]
        fm = M.part('fore' + s, 'hand' + s, k=.35); g, dr = M.sleeve('fore' + s, 'hand' + s, np.linspace(.36, .90, 18), A_, fm, .009, (1.2, 2), True); W = world(g); shell('arms bracer ' + s, W, gold, .03, True); [rim(G, W[j] + dr[j] * .012, .032, True) for j in (0, -1)]; [rim(G, W[j] + dr[j] * .010, .016, True, 6) for j in (2, -3)]; grid_mesh(L_, (W + dr * .022)[3:7], True); grid_mesh(L_, (W + dr * .022)[11:15], True)
        for i in range(0, 56, 7): 
            G.tube([W[7][i] + dr[7][i] * .02, W[9][i] + dr[9][i] * .032, W[11][i] + dr[11][i] * .02], [.012, .032, .012], 6)
            for j in (1, -2): G.ball(W[j][i] + dr[j][i] * .018, .020, 6)
            G.ball(W[5][i] + dr[5][i] * .024, .024, 6); G.ball(W[12][i] + dr[12][i] * .024, .022, 6)
    L_.make('arms bracer enamel', LB, angle=None)
    # the cloak
    k = np.load('out/rhodes-cloak.npz'); NL, NA = k['shape']; v = k['v']; v = world(v).reshape(NL, NA, 3)[:, ::1]; o = shell('arms cloak', v, ENAMEL(), .035); n = human.vnormals(v.reshape(-1, 3), k['q']).reshape(NL, NA, 3); n = n * np.sign(n[40:, :, 2].mean())
    for sg, nm in ((1, 'front'), (-1, 'back')): gold_key(np.moveaxis(v[-9:-1], 0, 1), np.moveaxis(n[-9:-1], 0, 1) * sg, 'arms cloak key ' + nm, gold, (.0, 1.), .40, .030)
    for e in (v[:, 0], v[:, -1], v[-1]): rim(G, e[::2], .030)
    # its fold across the breast, from clasp to clasp
    tr = M.part('chest', 'neck', 'armL', 'armR', 'spine', k=.5); xs = np.linspace(-.118, .168, 60); C = Pile(); rng = np.random.default_rng(6); from scipy.ndimage import gaussian_filter1d as gf; ends = None; u = np.linspace(-1, 1, 60)
    nv = 46; V_ = np.linspace(0, 1, nv); rows_ = []; fo = V_ + 0; 
    for q in V_:  # one sheet, gathered at the clasps, falling in crescents between them
        y = .630 - .004 * u - (.022 + .088 * q) * (1 - np.abs(u) ** 2.1) - .030 * (q - .5) * np.abs(u) ** 3; loc, ri, _ = tr.ray.intersects_location(np.stack([xs, y, np.full(60, .8)], -1), np.tile([[0, 0, -1.]], (60, 1)), multiple_hits=False); z = np.interp(np.arange(60), np.sort(ri), loc[np.argsort(ri), 2]); rows_.append(np.stack([xs, y, gf(z, 2.5)], -1))
    g_ = np.array(rows_); ph = V_[:, None] * 4.6 + .16 * np.sin(u * 2.6 + V_[:, None] * 5)[:] + .25 * u ** 2; f_ = ph % 1; fold = np.where(f_ < .72, np.sin(PI / 2 * f_ / .72) ** 1.1, np.cos(PI / 2 * (f_ - .72) / .28)); hi = np.array([.8, 1.15, .85, 1.2, .9, 1.])[ph.astype(int).clip(0, 5)]; g_[..., 2] += .006 + .017 * gf(fold * hi, 1., axis=0) * 1.5 * (.55 + .45 * (1 - np.abs(u) ** 2)) * np.sin(PI * np.clip(V_[:, None] * 1.0 + .0, .06, .94)) ** .35; g_[..., 1] -= .006 * fold; g_[0, :, 2] -= .012; g_[-1, :, 2] -= .006
    W = world(g_); grid_mesh(C, W[::-1]); ends = W[nv // 2, 0], W[nv // 2, -1]
    gold_key(W[::-1][1:6].transpose(1, 0, 2), np.tile([[[0, 0, 1.]]], (60, 5, 1)), 'arms cloak fold key', gold, (0., 1.), .2, .016) if 0 else rim(G, W[-1], .020)
    C.make('arms cloak fold', ENAMEL(), angle=None)
    for p, yaw in zip(ends, (-.35, .35)):
        q = Pile()
        for i in range(12): a = i * PI / 6; t = np.linspace(.08, .215, 5); q.tube(np.stack([t * np.sin(a), t * np.cos(a), .05 - .10 * t], -1), .032 * np.sin(PI * (np.linspace(.3, .97, 5))) + .003, 6)
        q.ball((0, 0, .03), (.10, .10, .06), 16); G.moved(q, p + [0, .02, .06], yaw)
    G.make('arms trim', gold, angle=None)
    # the bow
    c, d, out = M.b.handle('L'); c = world(c); d = unit(d); x = unit(A3(1, 0, .35) - d * (A3(1, 0, .35) @ d)); H = 2.75; B, W_ = Pile(), Pile(); t = np.linspace(-1, 1, 81); a = np.abs(t); y = H * np.sin(a * 1.35) / math.sin(1.35) * np.sign(t); bend = .10 * (1 - np.exp(-(a / .10) ** 2)) + .16 * np.sin(np.clip(a * 1.6, 0, 1) * PI) - .95 * np.clip(a - .16, 0, 1) ** 1.25 * 1.25 + 1.45 * np.clip(a - .80, 0, 1) ** 1.35 * 2.0; P = c + np.outer(y, d) + np.outer(bend, x); B.tube(P, .085 * (1 - .62 * a ** 1.4), 12, flat=.75, side=x)
    for s in (-1, 1):
        for q in (.10, .17, .55, .74): i = int((1 + s * q) * 40); B.tube([P[i] - d * .035, P[i] + d * .035], .105 * (1 - .45 * q), 12)
        volute(B, P[0 if s < 0 else -1] + x * .05, .10, math.atan2(-x[2], x[0]), .07, hand=1, turns=1.6, n=30)
        i = int((1 + s * .36) * 40); leaf = P[i - 3:i + 4]; W_.tube(P[int(40 + s * 8) if s > 0 else 40 - 26:int(40 + 26) if s > 0 else 40 - 8 + 1], .077 - .0 * a[:19] if 0 else .078, 12, flat=.75, side=x)
    i0, i1 = P[3], P[-4]; B.tube([i0, i1], .011, 6); W_.make('arms bow enamel', LB, angle=None); W2 = Pile(); W2.tube(P[36:45], .098, 12); W2.make('arms bow grip', ENAMEL(), angle=None); B.make('arms bow', gold, angle=40)
def head(M):
    gold = GOLD(); h = np.load('out/rhodes-head.npz'); hd = M.w('head', 'neck') > .5; cut(M, 'head', hd & (M.neck > -.004), .50, HELIOS()); o = mesh('head curls', world(h['hair_v']), h['hair_f'], gold); bpy.context.view_layer.objects.active = o; d = o.modifiers.new('d', 'DECIMATE'); d.ratio = .36; bpy.ops.object.modifier_apply(modifier='d'); pass
    E = warm('eye', (1., .50, .09), 3.4); [Pile().ball(world(e), .0150 * 1.06 * S, 24).make('head eye', E, angle=None) for e in h['eyes']]; [lamp(world(e) + h['look'] @ A3(0, 0, .30), 2.5, (1., .6, .2), .04) for e in h['eyes']]
    # crown
    R = h['look']; c = world(h['centre'][0]); b = world(h['band']); u = R[:, 1]; n = len(b); out = unit((b - c) - np.outer((b - c) @ u, u)); G, L_ = Pile(), Pile(); sec = [(-.03, -.095), (.035, -.095), (.05, -.07), (.032, -.055), (.032, .055), (.05, .07), (.035, .095), (-.03, .095)]; grid_mesh(G, np.array([b + out * a + u * y for a, y in sec]), True, True); grid_mesh(L_, np.array([b + out * .037 + u * y for y in (-.048, .048)]), True, True); L_.make('head band enamel', MATS['enamel blue'], angle=None); stones = Pile(); rays = Pile()
    for i, a in enumerate(np.linspace(-118, 118, 21)):
        q = (a / 360 * n) % n; j = int(q) % n; f = q - int(q); p = b[j] * (1 - f) + b[(j + 1) % n] * f; o_ = unit(out[j] * (1 - f) + out[(j + 1) % n] * f); long = i % 2 == 0; L = 1.50 if long else .88; d = unit(o_ * .74 + u * .80); side = unit(np.cross(d, o_)); nn = np.cross(side, d); foot = p + o_ * .02 + u * .06; w = .088 if long else .064; pts = []  # a four-sided blade
        for t, k in ((0, .55), (.10, 1.), (.45, .62), (1., .012)): e = foot + d * L * t; pts += [e + side * w * k, e + nn * w * k * .55, e - side * w * k, e - nn * w * k * .55]
        rays.add(pts, [[4 * m + z, 4 * m + (z + 1) % 4, 4 * m + 4 + (z + 1) % 4, 4 * m + 4 + z] for m in range(3) for z in range(4)] + [[3, 2, 1, 0], [12, 13, 14, 15]])
        (stones if long else G).ball(p + o_ * .05, .050 if long else .034, 12)
    G.make('head crown', gold, angle=40); m = stuff('raygold', (1., .62, .18), .17, 1., bump=.03, hollow=0, tone=.06, emit=(1., .46, .09), glow=RAYS); rays.make('head rays', m, smooth=False); stones.make('head crown stones', stuff('sunstone', (.95, .22, .02), .08, 0., hollow=0, bump=0, coat=1., emit=(1., .22, .012), glow=.9), angle=None); cc = c + u * .9
    lamp(cc + R[:, 2] * .9, 26 * NIGHT ** .5, (1., .62, .26), .35)
    torch(M)
RAYS = .10
def torch(M):
    gold = GOLD(); c, d, _ = M.b.handle('R'); c = world(c); d = unit(d); R = human.rotation(A3(0, 1., 0), d); g, lp = Pile(), Pile(); q = Pile(); y0 = -.78
    q.lathe([(.02, y0 - .10), (.07, y0 - .06), (.11, y0), (.07, y0 + .06), (.085, y0 + .10), (.085, .42), (.14, .47), (.16, .50), (.14, .53), (.09, .56), (.09, .62)], n=36, flute=lambda a, h: 1 - .08 * np.abs(np.sin(a * 6)) * (y0 + .08 < h < .44)); 
    for i in range(10): leaf_curl(q, (.07 * math.sin(i * PI / 5), .56, .07 * math.cos(i * PI / 5)), i * PI / 5, .13, .42, .26)
    gad = lambda a, h: 1 + .045 * np.abs(np.sin(a * 8)) * np.clip((h - .62) / .2, 0, 1) * (h < .98); q.lathe([(.10, .60), (.30, .70), (.46, .82), (.56, .97)], n=96, flute=gad, cap=False); q.lathe([(.55, .96), (.62, .985), (.63, 1.02), (.585, 1.04), (.585, 1.14), (.64, 1.16), (.68, 1.20), (.66, 1.235), (.58, 1.22), (.50, 1.10), (.02, 1.02)], n=72, cap=False); lp_ = Pile().lathe([(.592, 1.045), (.592, 1.135)], n=72, cap=False)
    for i in range(18): a = i * PI / 9; q.ball((.60 * math.sin(a), 1.09, .60 * math.cos(a)), (.032, .032, .032), 8)
    for i in range(12): a = i * PI / 6; palmette(q, (.655 * math.sin(a), 1.20, .655 * math.cos(a)), .20, a, 5)
    g.moved(q, c, R); lp.moved(lp_, c, R); g.make('head torch', gold, angle=40); lp.make('head torch enamel', MATS['enamel blue'], angle=None); f = c + d * 1.14; fire(f, 1.50, .64, 3, 'head torch fire'); Pile().ball(f, (.50, .10, .50), 20).make('head torch embers', warm('embers', (1., .26, .03), 4.), angle=None)
    lamp(f + [.15, .75, .25], 260 * NIGHT, (1., .47, .15), .35); print('top of the fire', round(f[1] + 1.4, 2))
# ---------------------------------------------------------------- the harbour
def ship(name, sail):
    q, s, m = Pile(), Pile(), Pile(); x = np.linspace(-1, 1, 22); R = []
    for t in x: w = .30 * (1 - abs(t) ** 2.6) ** .7 + .01; top = .30 + .34 * abs(t) ** 2.8; low = .0 + .25 * abs(t) ** 3.5; R.append([(t * 1.5, low + (top - low) * k, sg * w * math.sin(min(1, .1 + 1.2 * k) * PI / 2)) for sg, ks in ((-1, np.linspace(0, 1, 6)), (1, np.linspace(1, 0, 6))) for k in ks])
    grid_mesh(q, np.array(R), True); k = np.linspace(0, 1, 10); q.tube(np.stack([-1.5 - .12 * np.sin(k * 3) + .25 * k ** 3, .62 + .55 * k, 0 * k], -1), .06 * (1.1 - .7 * k), 6); q.tube(np.stack([1.5 + .10 * np.sin(k * 2.5), .62 + .30 * k, 0 * k], -1), .05 * (1.1 - .6 * k), 6); m.tube([(.05, .2, 0), (.05, 2.5, 0)], .035, 6); m.tube([(.05, 2.25, -.95), (.05, 2.3, 0), (.05, 2.25, .95)], .025, 6); [m.tube([(a, .58, 0), (.05, 2.45, 0)], .008, 4) for a in (-1.4, 1.4)]
    U, T_ = np.meshgrid(np.linspace(-1, 1, 13), np.linspace(0, 1, 9)); grid_mesh(s, np.stack([.10 + .42 * np.sin(PI * (T_ * .85 + .10)) * (1 - .45 * U ** 2), 2.27 - 1.35 * T_, U * (.92 - .08 * np.sin(PI * T_))], -1)); return [q.make('land ' + name, stuff('hull', (.20, .075, .035), .55), angle=40), m.make('land rig', stuff('rig', (.25, .15, .08), .7), angle=None), s.make('land sail', stuff(sail[0], sail[1], .8, sheen=.2, hollow=0), angle=None)]
def setting(kind='gold'):
    SEA = dict(night=.01, dusk=.1).get(kind, .42)
    # the sea: turquoise near, deep blue far
    m = bpy.data.materials.new('sea'); m.use_nodes = True; n = N(m); b = n.n['Principled BSDF']; g = n('NewGeometry').outputs['Position']; sp = n('SeparateXYZ', {0: g}); r = n('VectorMath', {0: g, 1: (1, 1, 0)}, operation='MULTIPLY').outputs[0]; r = n('VectorMath', {0: r}, operation='LENGTH').outputs['Value']; far = n.ramp(n.math('DIVIDE', r, 110.), (.06, (.02, .50, .47)), (.22, (.010, .36, .42)), (.60, (.008, .17, .30)), (1., (.02, .12, .22))); pat = n.noise(3.2, 3, .5, g); c = n.mix(n.ramp(pat, (.42, 0.), (.66, .55)), far, n.mix(.5, far, (.05, .62, .55)))
    foam = n.noise(.45, 6, .65, g); lp = n('LightPath'); c = n.mix(lp.outputs['Is Camera Ray'], (.16, .12, .08), c); n.to(b.inputs['Base Color'], c); b.inputs['Roughness'].default_value = .16; n.to(b.inputs['Emission Color'], c); n.to(b.inputs['Emission Strength'], n.math('MULTIPLY', lp.outputs['Is Camera Ray'], SEA));  b.inputs['IOR'].default_value = 1.33; b.inputs['Specular IOR Level'].default_value = .22; mp = n('Mapping', {'Vector': g, 'Scale': (.55, 1.25, 1)}).outputs[0]; h = n.math('ADD', n.noise(1.5, 5, .55, mp, .6), n.math('MULTIPLY', n.noise(.35, 4, .6, mp, .4), .30)); n.to(b.inputs['Normal'], n('Bump', {'Height': h, 'Strength': .55, 'Distance': .22}).outputs[0]); Pile().add([(-260, .06, 40), (260, .06, 40), (260, .06, -420), (-260, .06, -420)], [[0, 1, 2, 3]]).make('land sea', m, smooth=False)
    # a line of foam round the mole
    f = Pile(); rng = np.random.default_rng(3); pts = []; W, D = 4.98, 4.33
    for a, b_ in (((-W, D), (W, D)), ((W, D), (W, -D)), ((-W, -D), (-W, D))): t = np.linspace(0, 1, 60); pts.append(np.array(a) + t[:, None] * (np.array(b_) - a))
    for p in pts:
        nn = np.array([-(p[-1] - p[0])[1], (p[-1] - p[0])[0]]); nn = nn / np.linalg.norm(nn); nn = nn * np.sign(nn @ p[30]); w = .05 + .09 * fbm(p[:, 0] * 3 + 40, p[:, 1] * 3 + 40, 1.2, 4); grid_mesh(f, np.array([[(q[0] + nn[0] * k, .068, q[1] + nn[1] * k) for q, k in zip(p, w * e)] for e in (-.3, 1.)]))
    f.make('land foam', stuff('foam', (.85, .93, .92), .9, hollow=0), smooth=False)
    # soft hills beyond the water, their feet white with houses
    def hgt(x, z): d = np.clip((np.abs(x + 8) - 16) / 50, 0, 1) ; far_ = np.clip((-z - 62) / 30, 0, 1) * np.clip((150 + z) / 40, 0, 1); return -1.5 + far_ * (2 + 15 * d ** .8 * fbm(x + 140, z + 190, 38., 5, 5) ** 1.3 * 1.5)
    HZ = dict(night=.004, dusk=.10).get(kind, .22); ground(hgt, stuff('hills', (.17, .21, .15), .95, 0., None, bump=0, hollow=0, tone=.3, emit=(.66, .47, .40), glow=HZ * 1.1), 150, 220, -150, -60, 'land hills'); HOUSES = []; h = Pile(); rf = Pile(); r = np.random.default_rng(9); k = 0
    while k < 110:
        x = r.choice([-1, 1]) * r.uniform(24, 62) - 8; z = -r.uniform(67, 80); y = float(hgt(np.array([x]), np.array([z]))[0])
        if y < .3 or y > 5: continue
        w, t, d = r.uniform(.7, 1.5), r.uniform(.6, 1.3), 1.0; h.box((x, y + t / 2 - .3, z), (w, t + .6, d)); rf.lathe([(w * .78, y + t), (.05, y + t + .35)], (x, 0, z), 4); k += 1; HOUSES.append((x, y, z))
    h.make('land houses', stuff('house', (.86, .78, .66), .8, hollow=0), smooth=False); rf.make('land roofs', stuff('roof', (.55, .17, .07), .8, hollow=0), smooth=False)
    if kind == 'night':
        r = np.random.default_rng(5); w = Pile(); [w.box((x + r.uniform(-.3, .3), y + .35, z + .56), (.26, .34, .06)) for x, y, z in HOUSES]; w.make('land windows', warm('window', (1., .5, .12), 4.), smooth=False); st = Pile()
        for _ in range(330): a, e = r.uniform(-1.1, 1.1), r.uniform(.03, 1.0) ** 1.2; st.box((380 * math.sin(a) * math.cos(e), 380 * math.sin(e), -380 * math.cos(a) * math.cos(e)), (r.uniform(.3, 1.) ** 3 * .95,) * 3)
        st.make('land stars', warm('star', (.75, .85, 1.), 2.2), smooth=False)
    a, b_ = ship('ship', ('sail white', (.88, .80, .66))), ship('ship', ('sail red', (.55, .06, .04)))
    for o in a: copies(o, [(p, t, s) for p, t, s in (((-9.6, -.02, -15), .5, 1.0), ((15.5, 0, -44), 2.7, 1.15), ((-24, 0, -48), .3, 1.3))])
    for o in b_: copies(o, [(p, t, s) for p, t, s in (((11.5, -.02, -24), 2.55, 1.0), ((-15.5, 0, -36), .5, 1.05))])
def build(kind='gold', land=True):
    global NIGHT, RAYS; NIGHT = dict(night=3.6, dusk=1.6).get(kind, .35); RAYS = dict(night=.42, dusk=.3).get(kind, .07)
    mole(); drum(); beacons(); M = Man(); legs(M); torso(M); arms(M); head(M)
    if kind == 'night': lamp((-2.2, 9.6, 2.6), 160, (1., .50, .18), .5); lamp((4.6, 8.6, -3.2), 420, (.35, .55, 1.), .8); lamp((3.4, 3.4, 4.2), 150, (1., .48, .16), .6); lamp((-4.2, 2.6, 5.6), 130, (1., .48, .16), .6)
    lighter()
    if land: setting(kind)
def lighter():
    """As few triangles as the eye allows."""
    for o in list({o.data.name: o for o in bpy.data.objects if o.type == 'MESH'}.values()):
        n = sum(len(p.vertices) - 2 for p in o.data.polygons); k = {'head curls': .60, 'head': .55, 'arms cloak': .42, 'torso kilt': .55, 'legs': .8, 'torso': .8}.get(o.name, .62 if n > 3500 else 1.)
        if k == 1. or o.data.users > 1 or 'fire' in o.name: continue
        bpy.context.view_layer.objects.active = o; d = o.modifiers.new('d', 'DECIMATE'); d.ratio = k; bpy.ops.object.modifier_move_to_index(modifier='d', index=0); bpy.ops.object.modifier_apply(modifier='d')
VIEWS = dict(front=((-3.2, 3.3, 27.), (.15, 6.35, 0), 29.5), hero=((-5.2, 1.55, 14.4), (-.30, 6.62, 0), 45.5), bust=((-1.75, 8.6, 6.4), (.05, 9.15, 0), 33), back=((9., 4., -15.), (.3, 6.4, 0), 45), base=((-3.6, 2.5, 9.6), (-.2, 1.9, 1.5), 24))
def count():
    a, b = {}, 0
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.name.startswith('land'): continue
        k = sum(len(p.vertices) - 2 for p in o.data.polygons) * (2 if any(m.type == 'SOLIDIFY' for m in o.modifiers) else 1); b += k; a[o.data.name] = k
    print('triangles: different meshes', sum(a.values()), ' with all copies', b); print(sorted(a.items(), key=lambda x: -x[1])[:14])
if __name__ == '__main__':
    import argparse; a = argparse.ArgumentParser(); a.add_argument('--view', default='hero'); a.add_argument('--light', default='gold'); a.add_argument('--w', type=int, default=640); a.add_argument('--h', type=int, default=800); a.add_argument('--s', type=int, default=16); a.add_argument('--turn', type=float, default=222); a.add_argument('--bare', action='store_true'); a.add_argument('--out', default=''); o = a.parse_args()
    start(); light(o.light, **(dict(turn=o.turn) if o.light == 'gold' else {})); t = time.time(); build(o.light, not o.bare); print('built', round(time.time() - t, 1), 's'); count()
    for v in o.view.split(','): camera(*VIEWS[v]); f = o.out or f'out/rhodes-{v}-{o.light}.png'; picture(f, o.w, o.h, o.s); bloom(f, over=.62, gain=.95) if o.light == 'night' else bloom(f)
