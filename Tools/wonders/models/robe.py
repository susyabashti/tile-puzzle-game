"""The robe: a pleated skirt that really falls while he sits down (Blender's cloth), and the cloth over his left shoulder, pulled tight over the body like a skin and pleated."""
import os, sys, time, numpy as np, bpy, human, pose, trimesh
from seated import SIT, FIST, GRIP; from human import unit
from scipy.ndimage import gaussian_filter1d
A = lambda *v: np.array(v, float)
b = __import__('zeus_body').Zeus(dict(l=FIST, r=GRIP)); B = human.base(); bq = B.q[B.part('body')]
STAND = {k: v for k, v in SIT.items()}; d = pose.frames(b.J, {})[1]
def blend(k):  # only the legs move
    h = dict(SIT)
    for s, sg in (('L', 1), ('R', -1)):
        a = unit(A(sg * .16, -1, .05)); t = unit(np.array(SIT['thigh' + s][0])); h['thigh' + s] = (human.rotation(a, t, k) @ a, 0); a2 = unit(A(sg * .05, -1, -.02)); t2 = unit(np.array(SIT['shin' + s][0])); h['shin' + s] = (human.rotation(a2, t2, k) @ a2, 0)
    return h
BELT = .232; NF = 24
def coarse(k): v = b.pose(blend(k), fine=False); return v
S = coarse(1.); used = np.unique(bq); im = np.full(len(S), -1); im[used] = np.arange(len(used)); F = im[bq]
v2 = b.pose(SIT); body = trimesh.Trimesh(v2, np.r_[b.q2[:, :3], b.q2[:, [0, 2, 3]]], process=False)
trunk_w = b.S2 @ b.W0[:, [human.BONES.index(x) for x in ('hips', 'spine', 'chest', 'neck')]].sum(1)
tf = body.faces[(trunk_w[body.faces] > .5).all(1)]; trunk = trimesh.Trimesh(v2, tf, process=False)
def radial(mesh, phi, y, c=(0, 0)):
    d = np.stack([np.sin(phi), 0 * phi, np.cos(phi)], -1); o = np.stack([c[0] + d[..., 0] * 1.5, y, c[1] + d[..., 2] * 1.5], -1); o, d = o.reshape(-1, 3), -d.reshape(-1, 3)
    loc, ri, _ = mesh.ray.intersects_location(o, d, multiple_hits=False); r = np.full(len(o), np.nan); r[ri] = 1.5 - np.linalg.norm(loc - o[ri], axis=1); return r.reshape(phi.shape)
# ---- the skirt
def skirt():
    NP, NL, L = 260, 84, float(os.environ.get('LONG', .98)); phi = np.linspace(0, 2 * np.pi, NP, endpoint=False); r0 = radial(trunk, phi, np.full(NP, BELT)); r0 = np.where(np.isnan(r0), np.nanmean(r0), r0); r0 = gaussian_filter1d(r0, 4, mode='wrap') + .012
    hip = radial(trunk, phi, np.full(NP, .13)); hip = gaussian_filter1d(np.where(np.isnan(hip), .17, hip), 6, mode='wrap')
    n = int(os.environ.get('PLEATS', 20)); rng = np.random.default_rng(3); w = np.cumsum(.7 + .6 * rng.random(n + 1)); w = (w - w[0]) / (w[-1] - w[0]) * 2 * np.pi; ph = np.interp(phi, w, np.arange(n + 1) * 2 * np.pi); wave = np.sin(ph) + .25 * np.sin(2 * ph + .6)
    P = []
    for j in range(NL):
        t = j / (NL - 1); d = t * L; r = r0 + np.maximum(hip + .02 - r0, 0) * np.clip(d / .10, 0, 1) + .13 * d * np.clip(d / .1, 0, 1); amp = .005 + .034 * np.clip(d / .5, 0, 1); rr = r + amp * wave; P.append(np.stack([rr * np.sin(phi), np.full(NP, BELT - d), rr * np.cos(phi)], -1))
    P = np.array(P); idx = np.arange(NP * NL).reshape(NL, NP); q = np.stack([idx[:-1], idx[1:], np.roll(idx, -1, 1)[1:], np.roll(idx, -1, 1)[:-1]], -1).reshape(-1, 4); uv = np.stack(np.meshgrid(np.arange(NP) / NP, np.arange(NL) / (NL - 1)), -1); return P.reshape(-1, 3), q, uv.reshape(-1, 2), NP
def simulate():
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    def mesh(name, v, q):
        m = bpy.data.meshes.new(name); m.from_pydata(v.tolist(), [], q.tolist()); o = bpy.data.objects.new(name, m); sc.collection.objects.link(o); return o
    z = lambda v: np.stack([v[..., 0], -v[..., 2], v[..., 1]], -1)  # blender: z up, he looks along -y
    SC = 3.0  # cloth behaves better at a larger size
    K = np.linspace(0, 1, NF); sh = [z(coarse(k)[used]) * SC for k in K]; o = mesh('body', sh[0], F); o.shape_key_add(name='b')
    for i, s in enumerate(sh[1:]): kb = o.shape_key_add(name=str(i)); kb.data.foreach_set('co', s.ravel())
    ks = o.data.shape_keys; ks.use_relative = False; ks.eval_time = ks.key_blocks[0].frame; ks.keyframe_insert('eval_time', frame=8); ks.eval_time = ks.key_blocks[-1].frame; ks.keyframe_insert('eval_time', frame=60)
    c = o.modifiers.new('c', 'COLLISION'); o.collision.thickness_outer = .012 * SC; o.collision.cloth_friction = 12
    bpy.ops.mesh.primitive_cube_add(size=1); seat = bpy.context.object; seat.scale = (.80 * SC, .62 * SC, .10 * SC); s1 = A(0, 0.0 * SC, -.045 * SC)
    bpy.ops.object.modifier_add(type='BEVEL'); seat.modifiers[-1].width = .04; seat.modifiers[-1].segments = 4; seat.modifiers.new('c', 'COLLISION'); seat.collision.thickness_outer = .012 * SC
    seat.location = (0, .9 * SC, -.045 * SC); seat.keyframe_insert('location', frame=20); seat.location = (0, -.03 * SC, -.045 * SC); seat.keyframe_insert('location', frame=62)
    v, q, uv, NP = skirt(); k = mesh('skirt', z(v) * SC, q); g = k.vertex_groups.new(name='pin'); g.add(list(range(NP * 2)), 1., 'REPLACE')
    m = k.modifiers.new('cloth', 'CLOTH'); s = m.settings; s.quality = 5; s.mass = .6; s.tension_stiffness = s.compression_stiffness = 40; s.shear_stiffness = 12; s.bending_stiffness = float(os.environ.get('BEND', 3.)); s.air_damping = 1.2; s.vertex_group_mass = 'pin'; s.pin_stiffness = 1
    m.collision_settings.collision_quality = 2; m.collision_settings.distance_min = .006 * SC; m.collision_settings.use_self_collision = False; m.collision_settings.self_distance_min = .004 * SC; m.point_cache.frame_end = 110; sc.frame_end = 110
    t = time.time()
    for f in range(1, 111):
        sc.frame_set(f)
        if f % 5 == 0: print(f, round(time.time() - t, 1), flush=True)
    ev = k.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); co = np.empty(len(ev.vertices) * 3); ev.vertices.foreach_get('co', co); co = co.reshape(-1, 3) / SC; print('cloth', round(time.time() - t, 1), 's'); return np.stack([co[:, 0], co[:, 2], -co[:, 1]], -1), q, uv
# ---- over the shoulder
def sash():
    """A sheet from the belt in front over the left shoulder to the belt behind, pulled tight, kept a finger's breadth off the body."""
    from scipy.ndimage import gaussian_filter; from scipy.spatial import cKDTree
    NS, NT = 150, 260; s = np.linspace(0, 1, NS); ui = np.unique(tf); armw = b.S2 @ b.W0[:, human.BONES.index('armL')]; ui = ui[(armw[ui] < .30) & (v2[ui, 0] < .235)]; tv = v2[ui]; tn = human.vnormals(v2, b.q2)[ui]; tree = cKDTree(tv)
    def belt(ph, off=.014): r = radial(trunk, ph, np.full(len(ph), BELT)); r = gaussian_filter1d(np.where(np.isnan(r), np.nanmean(r), r), 5); return np.stack([(r + off) * np.sin(ph), np.full(len(ph), BELT - .004), (r + off) * np.cos(ph)], -1)
    a = belt(np.radians(-26 + 126 * s)); c = belt(np.radians(215 - 112 * s))
    sx = .088 + .135 * s; top = []; 
    for x in sx: loc, _, _ = trunk.ray.intersects_location([[x, 2, -.02 - .01 * (x - .1) / .1]], [[0, -1, 0]], multiple_hits=False); top.append(loc[0] + A(0, .014, 0))
    top = gaussian_filter1d(np.array(top), 8, axis=0); t = np.linspace(0, 1, NT)[:, None, None]; P = np.where(t < .5, a[None] + (top - a)[None] * (t * 2), top[None] + (c - top)[None] * (t * 2 - 1)); mid = NT // 2
    for it in range(260):
        Q = P.copy(); Q[1:-1] = .5 * P[1:-1] + .25 * (P[2:] + P[:-2]); Q[:, 1:-1] = .9 * Q[:, 1:-1] + .05 * (Q[:, 2:] + Q[:, :-2]); Q[0], Q[-1] = a, c; Q[mid] = .5 * Q[mid] + .5 * top; P = Q
        if it % 4 == 3 or it > 250:
            di, ii = tree.query(P.reshape(-1, 3)); n = tn[ii]; sd = ((P.reshape(-1, 3) - tv[ii]) * n).sum(1); bad = sd < .016; X = P.reshape(-1, 3); X[bad] = X[bad] + n[bad] * np.clip(.016 - sd[bad], 0, .02)[:, None]; P = X.reshape(NT, NS, 3); P[0], P[-1] = a, c
    P = gaussian_filter(P, (4.5, 4.5, 0), mode='nearest'); T = np.gradient(P, axis=0); U = np.gradient(P, axis=1); N = unit(np.cross(U, T)); t = np.linspace(0, 1, NT)[:, None]; N = np.where((N * (P - A(0, .4, 0))).sum(-1, keepdims=True) < 0, -N, N); N = unit(gaussian_filter(N, (3, 3, 0)))
    for it in range(6):   # no breast through the cloth
        di, ii = tree.query(P.reshape(-1, 3)); sd = ((P.reshape(-1, 3) - tv[ii]) * tn[ii]).sum(1).reshape(NT, NS); P = P + N * gaussian_filter(np.clip(.0125 - sd, 0, .03), (2.5, 2.5))[..., None] * (np.clip(np.minimum(t, 1 - t) / .06, 0, 1))[..., None]
    lim = (.088 + .135 * s)[None] + .022; over = np.clip(P[..., 0] - lim, 0, None); P[..., 0] -= over * .92   # the bare shoulder stays bare
    rng = np.random.default_rng(5); n = 15; w = np.cumsum(.6 + .8 * rng.random(n + 1)); w = (w - w[0]) / (w[-1] - w[0]); warp = s[None] + .018 * np.sin(5 * t + 9 * s[None]) * np.sin(np.pi * s[None]); ph = np.interp(warp, w, np.arange(n + 1)); f = ph - np.floor(ph)
    prof = np.where(f < .62, np.clip(np.sin(np.pi * f / .62), 0, 1) ** .8, -.35 * np.sin(np.pi * (f - .62) / .38)); hgt = (.55 + .45 * rng.random(n + 1))[np.floor(ph).astype(int).clip(0, n)]; amp = .0135 * (.55 + .45 * np.abs(np.sin(np.pi * t * 2)) ** .7)
    edge = np.clip((s[None] - .045) / .05, 0, 1); D = gaussian_filter(prof * hgt * edge, (2, .9)) * amp + .004 + .004 * (1 - edge); P = P + N * D[..., None]
    idx = np.arange(NS * NT).reshape(NT, NS); q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4); uv = np.stack(np.meshgrid(s, np.linspace(0, 1, NT)), -1); return P.reshape(-1, 3), q, uv.reshape(-1, 2)
if __name__ == '__main__':
    t0 = time.time()
    if sys.argv[1] == 'sash': a = sash(); print('sash', round(time.time() - t0, 1)); np.savez('out/sash.npz', v=a[0], q=a[1], uv=a[2])
    else: k = simulate(); np.savez(sys.argv[2], v=k[0], q=k[1], uv=k[2])
