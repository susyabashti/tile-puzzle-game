"""Helios' cloth: a short pleated kilt and a long cloak in the sea wind, both really falling (Blender's cloth).
python3 rhodes_cloth.py kilt|cloak  ->  out/rhodes-kilt.npz, out/rhodes-cloak.npz"""
import sys, time, numpy as np, bpy, human, trimesh, rhodes_body as RB
from human import unit; from scipy.ndimage import gaussian_filter1d
A = lambda *v: np.array(v, float); SC = 3.0; B = RB.body(); V = B.pose(RB.STANCE); Q = B.q2; F3 = np.r_[Q[:, :3], Q[:, [0, 2, 3]]]; G, P0 = B.G['hips'], B.P['hips']
z_ = lambda v: np.stack([v[..., 0], -v[..., 2], v[..., 1]], -1)
local = lambda v: (v - P0) @ G; world = lambda v: v @ G.T + P0
BELT = .185
def part(*names, k=.5): w = B.S2 @ B.W0[:, [human.BONES.index(x) for x in names]].sum(1); return trimesh.Trimesh(V, F3[(w[F3] > k).all(1)], process=False)
def rows(phi, y, mesh, spread=5):
    """How far out the body reaches at each angle and height in the hips' own frame."""
    d = np.stack([np.sin(phi), 0 * phi, np.cos(phi)], -1); o = np.stack([d[:, 0] * 1.2, np.full(len(phi), y), d[:, 2] * 1.2], -1); O, D = world(o), -d @ G.T; loc, ri, _ = mesh.ray.intersects_location(O, D, multiple_hits=False); r = np.full(len(phi), np.nan); r[ri] = 1.2 - np.linalg.norm(loc - O[ri], axis=1); m = np.nanmean(r); return gaussian_filter1d(np.where(np.isnan(r), m, r), spread, mode='wrap')
def scene(frames):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.frame_end = frames
    m = bpy.data.meshes.new('b'); m.from_pydata((z_(V) * SC).tolist(), [], Q.tolist()); o = bpy.data.objects.new('b', m); sc.collection.objects.link(o); bpy.context.view_layer.objects.active = o; d = o.modifiers.new('d', 'DECIMATE'); d.ratio = .16; bpy.ops.object.modifier_apply(modifier='d')
    o.modifiers.new('c', 'COLLISION'); o.collision.thickness_outer = .010 * SC; o.collision.cloth_friction = 8; return sc
def wind(way, strength, noise=1.):
    e = bpy.data.objects.new('wind', None); bpy.context.scene.collection.objects.link(e); bpy.context.view_layer.objects.active = e; e.select_set(True); bpy.ops.object.forcefield_toggle(); e.field.type = 'WIND'; e.field.strength = strength; e.field.noise = noise; e.field.flow = .6; from mathutils import Vector; e.rotation_euler = Vector(z_(A(*way))).to_track_quat('Z', 'Y').to_euler()
def run(v, q, pins, frames, take, **kw):
    sc = bpy.context.scene; m = bpy.data.meshes.new('k'); m.from_pydata((z_(v) * SC).tolist(), [], q.tolist()); k = bpy.data.objects.new('k', m); sc.collection.objects.link(k); g = k.vertex_groups.new(name='pin'); g.add([int(i) for i in pins], 1., 'REPLACE')
    c = k.modifiers.new('cloth', 'CLOTH'); s = c.settings; s.quality = 4; s.mass = .3; s.tension_stiffness = s.compression_stiffness = 20; s.shear_stiffness = 6; s.bending_stiffness = .3; s.air_damping = 1.; s.vertex_group_mass = 'pin'; s.pin_stiffness = 1
    for a, b in kw.items(): setattr(s, a, b)
    c.collision_settings.collision_quality = 2; c.collision_settings.distance_min = .006 * SC; c.collision_settings.use_self_collision = False; c.collision_settings.self_distance_min = .004 * SC; c.point_cache.frame_end = frames; t = time.time(); out = []
    for f in range(1, frames + 1):
        sc.frame_set(f)
        if f in take:
            ev = k.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); co = np.empty(len(ev.vertices) * 3); ev.vertices.foreach_get('co', co); co = co.reshape(-1, 3) / SC; out.append(np.stack([co[:, 0], co[:, 2], -co[:, 1]], -1))
        if time.time() - t > 550: break
    print('cloth', round(time.time() - t, 1), 's', f); return out
def net(nl, na, closed):
    i = np.arange(nl * na).reshape(nl, na); j = np.roll(i, -1, 1) if closed else None
    return (np.stack([i[:-1], i[1:], j[1:], j[:-1]], -1) if closed else np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1)).reshape(-1, 4)
def kilt():
    """Cut by hand, not fallen: knife pleats as a bronze caster lays them, swung a little by the same wind."""
    NP, NL, L = 416, 30, .30; phi = np.linspace(0, 2 * np.pi, NP, endpoint=False); body = part('hips', 'spine', 'thighL', 'thighR', 'chest', k=.4); ys = np.linspace(BELT, BELT - L, NL); R = np.array([rows(phi, y, body, 9) for y in ys[::3]]); R = np.array([np.interp(ys, ys[::3][::-1], R[::-1, i]) for i in range(NP)]).T; R = np.maximum.accumulate(R, 0); R = gaussian_filter1d(R, 12, axis=1, mode='wrap')
    raw = rows(phi, BELT, body, 3); raw2 = rows(phi, BELT + .03, body, 3); k0 = np.clip(1 - np.linspace(0, 1, NL) / .16, 0, 1)[:, None]; R = R * (1 - k0) + (raw - .006) * k0; 
    n = 32; rng = np.random.default_rng(5); w = np.cumsum(.8 + .4 * rng.random(n + 1)); w = (w - w[0]) / (w[-1] - w[0]) * 2 * np.pi; t = np.linspace(0, 1, NL)[:, None]; ph = np.interp((phi[None] + .05 * np.sin(phi * 3 + 1) * t ** 1.5 - .05 * t ** 2 * np.cos(phi)) % (2 * np.pi), w, np.arange(n + 1)); f = ph % 1; hi = (.75 + .5 * rng.random(n + 1))[ph.astype(int).clip(0, n - 1)]
    fold = np.where(f < .80, np.sin(np.pi * .5 * np.clip(f / .80, 0, 1)) ** .8, np.cos(np.pi * .5 * (f - .80) / .20) ** 1.)  # rises slowly, drops sharply
    big = .016 * np.sin(phi * 5 + .6) + .012 * np.sin(phi * 8 + 2.); r = R + .013 + .030 * t ** 1.4 + big[None] * t ** 1.3 + fold * hi * (.006 + .024 * np.clip(t * 1.3, 0, 1)); hem = .010 * np.sin(phi * 5 + .4) + .008 * np.sin(phi * 3 + 2)
    v = np.stack([r * np.sin(phi) + .035 * t ** 1.6, ys[:, None] + hem[None] * t ** 2 + .012 * fold * t ** 2, r * np.cos(phi) + .012 * t ** 1.6], -1).reshape(-1, 3); q = net(NL, NP, True); uv = np.stack(np.meshgrid(np.arange(NP) / NP, np.linspace(0, 1, NL)), -1).reshape(-1, 2); np.savez('out/rhodes-kilt.npz', v=world(v), q=q, uv=uv, shape=(NL, NP), waist=world(np.stack([(raw + .008) * np.sin(phi), np.full(NP, BELT), (raw + .008) * np.cos(phi)], -1)), high=(raw2 - raw), up=G[:, 1])
def top(n):
    """Where the cloak hangs: over the right shoulder near the neck, low behind the neck, over the left shoulder."""
    import scipy.interpolate as I
    tr = part('chest', 'neck', 'armL', 'armR', k=.5); aR, aL, nk = B.P['armR'], B.P['armL'], B.P['neck']; k = []
    for x, z in ((-.118, .045), (-.125, .00), (-.105, -.055), (-.05, -.10), (0.02, -.11), (.08, -.095), (.14, -.055), (.172, .0), (.165, .045)):
        loc, _, _ = tr.ray.intersects_location([[x, 2., z]], [[0, -1., 0]], multiple_hits=False); k.append(loc[0] + A(0, .012, 0) if len(loc) else A(x, nk[1] - .02, z))
    k = np.array(k); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(k, axis=0), axis=1))]; print(k.round(3).tolist()); return I.CubicSpline(l, k)(np.linspace(0, l[-1], n))
def cloak(only=False):
    """It starts as a sail already lifted to his left, and the wind and its own weight then work on it."""
    NA, NL, L = 210, 120, 1.34; T_ = top(NA); s = np.linspace(0, 1, NA); n = 9; rng = np.random.default_rng(3); w = np.cumsum(.7 + .6 * rng.random(n + 1)); w = (w - w[0]) / (w[-1] - w[0]); ph = np.interp(s, w, np.arange(n + 1)) * 2 * np.pi; dt = L / (NL - 1); X = T_.copy(); P = [X.copy()]; back = T_[:, 2].min()
    for j in range(1, NL):
        t = j / (NL - 1); d = t * L; a = np.radians((2 + 50 * s ** .85) * np.clip(d / .35, .15, 1) + (10 + 12 * s) * np.sin(2 * np.pi * (t * 1.05 - .12))); lean = np.radians(16 + 14 * np.sin(2 * np.pi * t * .9 + 1. + s)); over = np.clip(1 - d / .17, 0, 1); z_goal = np.clip((X[:, 2] - back + .05) / .05, 0, 1) * np.clip(1 - d / .3, 0, 1)
        D = np.stack([np.sin(a), -np.cos(a) * np.cos(lean), -np.cos(a) * np.sin(lean)], -1); D = unit(D * (1 - .85 * z_goal[:, None]) + A(0, .15, -1.) * z_goal[:, None]); X = X + D * dt; P.append(X.copy())
    P = np.array(P); d = np.linspace(0, L, NL)[:, None]; N = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)); N = unit(gaussian_filter1d(gaussian_filter1d(unit(N), 5, axis=0), 7, axis=1)); N = N * -np.sign(N[40:, :, 2].mean()); amp = (.004 + .060 * np.clip((d - .08) / .5, 0, 1) ** 1.2) * (.6 + .6 * s[None]); P = P + N * ((np.sin(ph)[None] + .35 * np.sin(2 * ph + 1)[None]) * amp)[..., None]
    v = P.reshape(-1, 3); q = net(NL, NA, False); uv = np.stack(np.meshgrid(s, np.linspace(0, 1, NL)), -1).reshape(-1, 2); save = lambda o: np.savez('out/rhodes-cloak.npz', v=o[-1], q=q, uv=uv, shape=(NL, NA), all=np.array(o))
    if only: save([v]); return
    scene(9); wind((1., .42, -.22), 900, 2.); o = run(v, q, np.arange(NA * 1), 9, (3, 6, 9), bending_stiffness=1.); save([v] + o)
def see(f, k=-1):
    import muscle
    vs, qs, n = [V], [Q], len(V)
    for a in ('kilt', 'cloak'):
        try: d = np.load(f'out/rhodes-{a}.npz')
        except OSError: continue
        v = d['all'][k] if a == 'cloak' else d['v']; vs += [v]; qs += [d['q'] + n]; n += len(v)
    nn = []
    for v, q, o in zip(vs, qs, np.r_[0, np.cumsum([len(x) for x in vs])]): m = human.vnormals(v, q - o); nn.append(m if o == 0 else m)
    v, q, m = np.concatenate(vs), np.concatenate(qs), np.concatenate(nn); muscle.clay(v, m, q, f, views=(-10, 40, 180), size=(620, 760), box=(1.9, V[:, 1].min() + 1.05))
if __name__ == '__main__':
    if sys.argv[1] == 'see': see(sys.argv[2], int((sys.argv + [-1])[3]))
    elif sys.argv[-1] == 'only': cloak(True)
    else: dict(kilt=kilt, cloak=cloak)[sys.argv[1]]()
