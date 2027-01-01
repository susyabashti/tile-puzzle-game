"""What all seven wonders share: stuff (materials), building blocks, light, camera, pictures and the live model.
Coordinates while modelling: x right, y up, z towards the viewer, in the game's units (a wonder is about 9 wide and 9 to 12 high). up() turns them for Blender."""
import os, sys, math, time, numpy as np, bpy
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); TEX = HERE + '/tex/'; PI = math.pi
def up(v): v = np.asarray(v, float); return np.stack([v[..., 0], -v[..., 2], v[..., 1]], -1)
def start():
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.engine = 'CYCLES'; MATS.clear(); return bpy.context.scene
# ---------------------------------------------------------------- stuff
MATS = {}
class N:
    """A small hand for node trees: n('ShaderNodeMix', a=.., b=..)."""
    def __init__(o, m): o.t = m.node_tree; o.n = o.t.nodes; o.l = o.t.links
    def __call__(o, kind, inp=None, **kw):
        x = o.n.new('ShaderNode' + kind)
        for k, v in kw.items(): setattr(x, k, v)
        for k, v in (inp or {}).items(): o.to(x.inputs[k], v)
        return x
    def to(o, s, v):
        if isinstance(v, bpy.types.NodeSocket): o.l.new(v, s)
        else: s.default_value = (*v, 1.) if isinstance(v, (tuple, list)) and len(v) == 3 and s.type == 'RGBA' else v
    def math(o, op, a, b=0., c=0., clamp=False): return o('Math', {0: a, 1: b, 2: c}, operation=op, use_clamp=clamp).outputs[0]
    def mix(o, f, a, b, how='MIX'): x = o('Mix', data_type='RGBA', blend_type=how); o.to(x.inputs[0], f); o.to(x.inputs[6], a); o.to(x.inputs[7], b); return x.outputs[2]
    def ramp(o, f, *stops):
        x = o('ValToRGB'); e = x.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for q, (p, c) in zip(e, stops): q.position = p; q.color = (*c, 1) if isinstance(c, (tuple, list)) else (c, c, c, 1)
        o.to(x.inputs[0], f); return x.outputs[0]
    def noise(o, size, detail=6, rough=.55, v=None, dist=0.): x = o('TexNoise', {'Scale': 1 / size, 'Detail': detail, 'Roughness': rough, 'Distortion': dist}); o.to(x.inputs['Vector'], v if v else o.place()); return x.outputs['Fac']
    def place(o): return o('TexCoord').outputs['Object']
    def box(o, name, size, colour=True):
        v = o('Mapping', {'Vector': o.place(), 'Scale': (1 / size,) * 3}).outputs[0]; x = o('TexImage', {'Vector': v}, projection='BOX', projection_blend=.25); p = TEX + name + '.jpg'; x.image = bpy.data.images.load(p, check_existing=True); x.image.colorspace_settings.name = 'sRGB' if colour else 'Non-Color'; return x.outputs[0]
    def hollow(o, size=.25, samples=6): return o('AmbientOcclusion', {'Distance': size}, samples=samples).outputs['AO']
    def edge(o, size=.02):
        """1 on worn edges: where the rounded normal leaves the real one."""
        b = o('Bevel', {'Radius': size}, samples=4); g = o('NewGeometry'); d = o('VectorMath', {0: b.outputs[0], 1: g.outputs['Normal']}, operation='DOT_PRODUCT').outputs['Value']; return o.ramp(o.math('SUBTRACT', 1., d), (.01, 0.), (.16, 1.))
def stuff(name, colour=(.8, .8, .8), rough=.5, metal=0., tex=None, size=1.6, texmix=.6, bump=.15, fine=.02, hollow=.55, hollowsize=.3, worn=None, sss=0., coat=0., sheen=0., glow=0., attr=None, tone=.12, rounded=0., emit=None, grimy=None, dirt=(.25, .16, .09)):
    """One material. colour: base; tex: a picture from tex/ whose light and dark is laid over it; worn: colour of rubbed edges; attr: name of a colour per point that multiplies; hollow: how dark (and dirty) hollows get."""
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; n = N(m); b = n.n['Principled BSDF']; c = None
    if attr: c = n('VertexColor', layer_name=attr).outputs[0]
    c = c or (*colour, 1.)
    if attr and colour != (1, 1, 1): c = n.mix(1., c, (*colour, 1.), 'MULTIPLY')
    big = n.noise(1.1, 4); c = n.mix(1., c, n.ramp(big, (.3, 1 - tone), (.7, 1 + tone * .5)), 'MULTIPLY')
    r = n.math('ADD', rough, n.math('MULTIPLY', n.math('SUBTRACT', n.noise(.12, 5), .5), .30 * rough + .06)); normal = None; h = n.noise(fine, 4)
    if tex:
        t = n.box(tex + '_diff', size); g = n('RGBToBW', {0: t}).outputs[0]; c = n.mix(texmix, c, n.mix(1., c, n.ramp(g, (.15, .45), (.5, 1.), (.85, 1.35)), 'MULTIPLY')); h = n.math('ADD', h, n.math('MULTIPLY', g, 2.))
    if hollow:
        a = n.hollow(hollowsize); k = n.ramp(a, (.25, 1.), (.85, 0.)); c = n.mix(n.math('MULTIPLY', k, hollow), c, n.mix(1., c, (*dirt, 1.), 'MULTIPLY'))
    if worn: e = n.edge(.03); c = n.mix(n.math('MULTIPLY', e, .8), c, (*worn, 1.))
    nb = n('Bump', {'Height': h, 'Strength': bump, 'Distance': fine * .6})
    if rounded: n.to(nb.inputs['Normal'], n('Bevel', {'Radius': rounded}, samples=4).outputs[0])
    n.to(b.inputs['Base Color'], c); n.to(b.inputs['Roughness'], r); n.to(b.inputs['Metallic'], metal); n.to(b.inputs['Normal'], nb.outputs[0])
    if sss: n.to(b.inputs['Subsurface Weight'], sss); b.inputs['Subsurface Radius'].default_value = (.12, .05, .025); b.inputs['Subsurface Scale'].default_value = .5
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .12
    if sheen: b.inputs['Sheen Weight'].default_value = sheen; b.inputs['Sheen Roughness'].default_value = .4
    if emit: n.to(b.inputs['Emission Color'], (*emit, 1.)); b.inputs['Emission Strength'].default_value = glow
    MATS[name] = m; return m
GOLD = lambda: stuff('gold', (1., .60, .17), .21, 1., bump=.10, fine=.05, hollow=.75, hollowsize=.16, dirt=(.34, .13, .03), tone=.10)
OLDGOLD = lambda: stuff('oldgold', (.93, .52, .14), .30, 1., bump=.22, fine=.03, hollow=.85, hollowsize=.16, dirt=(.22, .09, .03), tone=.18)
BRONZE = lambda: stuff('bronze', (.80, .40, .15), .27, 1., bump=.14, fine=.05, hollow=.8, hollowsize=.3, dirt=(.20, .12, .05), tone=.2)
MARBLE = lambda: stuff('marble', (.90, .84, .74), .34, 0., 'marble_01', 2.4, .75, .10, .02, .75, .35, worn=(.97, .94, .88), sss=.06, coat=.15, rounded=.012, dirt=(.50, .33, .18))
LAPIS = lambda: stuff('lapis', (.018, .075, .36), .22, 0., bump=.12, fine=.015, hollow=.5, tone=.35, coat=.5)
CRIMSON = lambda: stuff('crimson', (.44, .026, .020), .36, 0., bump=.15, fine=.012, hollow=.6, tone=.2, coat=.25)
CEDAR = lambda: stuff('cedar', (.19, .075, .030), .34, 0., 'black_walnut_veneer_01', .9, .9, .15, .01, .7, .2, worn=(.38, .17, .07), coat=.4, rounded=.01)
EBONY = lambda: stuff('ebony', (.020, .012, .010), .22, 0., bump=.05, hollow=.3, coat=.6)
IVORY = lambda: stuff('ivory', (.88, .74, .54), .30, 0., bump=.06, fine=.01, hollow=.8, hollowsize=.12, sss=.15, coat=.3, dirt=(.45, .22, .09))
# ---------------------------------------------------------------- bodies
def mesh(name, v, f, mat=None, smooth=True, angle=None, uv=None, colours=None, parent=None):
    """v: points in our coordinates; f: triangles/quads as an array or a list of lists."""
    m = bpy.data.meshes.new(name); v = up(v)
    if isinstance(f, np.ndarray):
        k = f.shape[1]; m.vertices.add(len(v)); m.vertices.foreach_set('co', v.ravel()); m.loops.add(f.size); m.loops.foreach_set('vertex_index', f.ravel().astype(np.int32)); m.polygons.add(len(f)); m.polygons.foreach_set('loop_start', np.arange(0, f.size, k, dtype=np.int32)); m.update(calc_edges=True); m.validate()
    else: m.from_pydata(v.tolist(), [], [list(map(int, x)) for x in f]); m.update()
    if uv is not None: l = m.uv_layers.new(name='uv'); i = np.empty(len(m.loops), np.int32); m.loops.foreach_get('vertex_index', i); l.data.foreach_set('uv', np.asarray(uv, np.float32)[i].ravel())
    if colours is not None:
        for k, c in colours.items(): a = m.color_attributes.new(k, 'FLOAT_COLOR', 'POINT'); c = np.asarray(c, np.float32); a.data.foreach_set('color', np.c_[c, np.ones(len(c), np.float32)].ravel())
    o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o)
    if mat: m.materials.append(mat)
    if smooth:
        m.polygons.foreach_set('use_smooth', np.ones(len(m.polygons), bool))
        if angle: m.set_sharp_from_angle(angle=math.radians(angle))
    return o
def copies(o, places):
    """The same mesh again and again: places = [(at, turn about y, size)]; the first one is the object itself. size: number or three."""
    out = []
    for i, (at, turn, size) in enumerate(places):
        x = o if i == 0 else o.copy()
        if i: bpy.context.scene.collection.objects.link(x)
        place(x, at, turn, size); out.append(x)
    return out
def place(o, at=(0, 0, 0), turn=0., size=1.):
    """turn: radians about the upright axis, or a 3x3 matrix in our coordinates."""
    s = (size,) * 3 if np.isscalar(size) else size; T = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float); R = np.array([[math.cos(turn), 0, math.sin(turn)], [0, 1, 0], [-math.sin(turn), 0, math.cos(turn)]]) if np.isscalar(turn) else np.asarray(turn)
    M = np.eye(4); M[:3, :3] = T @ R @ np.diag(s) @ T.T; M[:3, 3] = T @ np.array(at, float); o.matrix_world = Matrix(M.tolist()); return o
class Pile:
    """Many pieces gathered into one mesh."""
    def __init__(o): o.v, o.f, o.n = [], [], 0
    def add(o, v, f): v = np.asarray(v, float).reshape(-1, 3); f = [[int(i) + o.n for i in x] for x in f] ; o.v.append(v); o.f += f; o.n += len(v); return o
    def box(o, c, s, bev=.0, turn=0.):
        """A block with slightly broken edges."""
        x, y, z = np.array(s) / 2; b = min(bev, x * .45, y * .45, z * .45)
        if b <= 0: P = np.array([[i, j, k] for i in (-x, x) for j in (-y, y) for k in (-z, z)]); F = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]
        else:
            P, F = [], []; g = {}
            for i in (0, 1):
                for j in (0, 1):
                    for k in (0, 1):
                        sx, sy, sz = (1 if a else -1 for a in (i, j, k)); q = len(P); P += [[sx * x, sy * (y - b), sz * (z - b)], [sx * (x - b), sy * y, sz * (z - b)], [sx * (x - b), sy * (y - b), sz * z]]; g[i, j, k] = q; F.append([q, q + 1, q + 2] if sx * sy * sz > 0 else [q, q + 2, q + 1])
            for a in (0, 1):
                F.append([g[a, 0, 0], g[a, 1, 0], g[a, 1, 1], g[a, 0, 1]][::1 if a else -1]); F.append([g[0, a, 0] + 1, g[0, a, 1] + 1, g[1, a, 1] + 1, g[1, a, 0] + 1][::1 if a else -1]); F.append([g[0, 0, a] + 2, g[1, 0, a] + 2, g[1, 1, a] + 2, g[0, 1, a] + 2][::1 if a else -1])
                for c_ in (0, 1):
                    s_ = 1 if (a == c_) else -1
                    F.append([g[a, c_, 0], g[a, c_, 1], g[a, c_, 1] + 1, g[a, c_, 0] + 1][::-s_ or 1]); F.append([g[a, 0, c_], g[a, 1, c_], g[a, 1, c_] + 2, g[a, 0, c_] + 2][::s_]); F.append([g[0, a, c_] + 1, g[1, a, c_] + 1, g[1, a, c_] + 2, g[0, a, c_] + 2][::-s_])
            P = np.array(P)
        co, si = math.cos(turn), math.sin(turn); P = np.stack([P[:, 0] * co + P[:, 2] * si, P[:, 1], -P[:, 0] * si + P[:, 2] * co], -1); return o.add(P + np.array(c, float), F)
    def lathe(o, prof, c=(0, 0, 0), n=48, flute=None, cap=True):
        """prof: [(radius, height)] from below; flute(angle array, height) -> factor on the radius."""
        a = np.linspace(0, 2 * PI, n, endpoint=False); P = []
        for r, h in prof: k = r * (flute(a, h) if flute else 1.); P.append(np.stack([k * np.sin(a) if flute else r * np.sin(a), np.full(n, h), k * np.cos(a) if flute else r * np.cos(a)], -1))
        m = len(prof); F = [[j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i] for j in range(m - 1) for i in range(n)]
        if cap: F += [list(range(n))[::-1], [(m - 1) * n + i for i in range(n)]]
        return o.add(np.concatenate(P) + np.array(c, float), F)
    def sweep(o, prof, path, closed=False, up_=(0, 1, 0)):
        """A moulding: prof = [(out, height)] carried along a level path of (x, z) or 3-vectors; corners are mitred. out points to the right of the way (away from the middle for a path that runs anticlockwise seen from above)."""
        p = np.array([(q[0], 0, q[1]) if len(q) == 2 else q for q in path], float); n = len(p); d = np.roll(p, -1, 0) - p; d = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9); P = []
        for i in range(n):
            a = d[i - 1] if (closed or i) else d[i]; b = d[i] if (closed or i < n - 1) else d[i - 1]; na, nb = np.array([-a[2], 0, a[0]]), np.array([-b[2], 0, b[0]]); m = na + nb; m = m / max(np.linalg.norm(m), 1e-9); m = m / max(m @ na, .25); P.append([p[i] + m * u + np.array([0, h, 0]) for u, h in prof])
        k = len(prof); m = n if closed else n - 1; F = [[i * k + j, i * k + j + 1, ((i + 1) % n) * k + j + 1, ((i + 1) % n) * k + j] for i in range(m) for j in range(k - 1)]
        if not closed: F += [list(range(k))[::-1], [(n - 1) * k + j for j in range(k)]]
        return o.add(np.array(P).reshape(-1, 3), F)
    def tube(o, pts, r, n=10, flat=1., side=None):
        """Round stuff along points; r: a radius or one per point; flat: how thick across the second direction."""
        p = np.array(pts, float); m = len(p); r = np.broadcast_to(r, m); t = np.gradient(p, axis=0); t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9); u = np.array(side if side is not None else ([0, 1, 0] if abs(t[0][1]) < .9 else [1, 0, 0]), float); a = np.linspace(0, 2 * PI, n, endpoint=False); P = []
        for i in range(m): u = u - t[i] * (u @ t[i]); u /= max(np.linalg.norm(u), 1e-9); w = np.cross(t[i], u); P.append(p[i] + r[i] * (np.cos(a)[:, None] * u * flat + np.sin(a)[:, None] * w))
        F = [[j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i] for j in range(m - 1) for i in range(n)] + [list(range(n))[::-1], [(m - 1) * n + i for i in range(n)]]; return o.add(np.concatenate(P), F)
    def ball(o, c, r, n=20): a = np.linspace(-PI / 2, PI / 2, n // 2 + 1)[1:-1]; rr = (r,) * 3 if np.isscalar(r) else r; k = len(o.v); o.lathe([(.02, -.999)] + [(math.cos(x), math.sin(x)) for x in a] + [(.02, .999)], n=n); o.v[k] = o.v[k] * np.array(rr) + np.array(c, float); return o
    def plate(o, outline, depth, c=(0, 0, 0), bev=0.):
        """A flat shape (x, y) pushed out towards the viewer, with a slope of `bev` round its front edge. Outline runs anticlockwise."""
        q = np.array(outline, float); n = len(q); L = [np.c_[q, np.zeros(n)], np.c_[q, np.full(n, depth - bev)]]
        if bev: e0 = q - np.roll(q, 1, 0); e1 = np.roll(q, -1, 0) - q; n0, n1 = (np.stack([-e[:, 1], e[:, 0]], 1) / np.maximum(np.linalg.norm(e, axis=1, keepdims=True), 1e-9) for e in (e0, e1)); m = n0 + n1; m /= np.maximum((m * n0).sum(1, keepdims=True), .4); L.append(np.c_[q + m * bev, np.full(n, depth)])
        F = [[j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i] for j in range(len(L) - 1) for i in range(n)] + [[(len(L) - 1) * n + i for i in range(n)], list(range(n))[::-1]]; return o.add(np.concatenate(L) + np.array(c, float), F)
    def moved(o, other, at=(0, 0, 0), turn=0., size=1.):
        """Another pile, set down here."""
        R = np.array([[math.cos(turn), 0, math.sin(turn)], [0, 1, 0], [-math.sin(turn), 0, math.cos(turn)]]) if np.isscalar(turn) else np.asarray(turn); return o.add(np.concatenate(other.v) * size @ R.T + np.array(at, float), other.f)
    def make(o, name, mat, smooth=True, angle=35): return mesh(name, np.concatenate(o.v), o.f, mat, smooth, angle)
def text_mark(): pass
# ---------------------------------------------------------------- light and pictures
LIGHT = dict(  # sun: (from where: degrees round from the front to the right, height), strength, colour; sky: picture, strength, turn
    day=dict(sun=(-38, 34), power=4.6, tint=(1., .86, .66), sky='kloofendal_48d_partly_cloudy_puresky', strength=.55, turn=120, exposure=0., soft=.9),
    gold=dict(sun=(-40, 24), power=5.6, tint=(1., .60, .30), sky='qwantani_sunset_puresky', strength=.50, turn=200, exposure=.15, soft=1.2),
    dusk=dict(sun=(-70, 8), power=1.2, tint=(1., .45, .25), sky='belfast_sunset_puresky', strength=.35, turn=90, exposure=.1, soft=2.),
    night=dict(sun=(50, 42), power=.55, tint=(.50, .66, 1.), sky='qwantani_dusk_2_puresky', strength=.10, turn=40, exposure=.35, soft=1.5))
def light(kind='gold', **kw):
    L = {**LIGHT[kind], **kw}; sc = bpy.context.scene; w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; n = N(w); bg = n.n['Background']
    m = n('Mapping', {'Vector': n('TexCoord').outputs['Generated'], 'Rotation': (0, 0, math.radians(L['turn']))}); e = n('TexEnvironment', {'Vector': m.outputs[0]}); e.image = bpy.data.images.load(TEX + L['sky'] + '.hdr', check_existing=True); n.to(bg.inputs[0], e.outputs[0]); bg.inputs[1].default_value = L['strength']
    a, h = (math.radians(x) for x in L['sun']); d = up((math.sin(a) * math.cos(h), math.sin(h), math.cos(a) * math.cos(h))); s = bpy.data.lights.new('sun', 'SUN'); s.energy = L['power']; s.color = L['tint']; s.angle = math.radians(L['soft']); o = bpy.data.objects.new('sun', s); sc.collection.objects.link(o); o.rotation_euler = Vector(d).to_track_quat('Z', 'Y').to_euler(); sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'; sc.view_settings.exposure = L['exposure']; return o
def lamp(at, power, colour, size=.3): l = bpy.data.lights.new('l', 'POINT'); l.energy = power; l.color = colour; l.shadow_soft_size = size; o = bpy.data.objects.new('l', l); bpy.context.scene.collection.objects.link(o); o.location = up(at); return o
def camera(at, to, fov=24, focus=None, fstop=0.):
    c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); sc = bpy.context.scene; sc.collection.objects.link(o); sc.camera = o; c.sensor_fit = 'VERTICAL'; c.angle = math.radians(fov); o.location = up(at); d = Vector(up(to)) - Vector(up(at)); o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    if fstop: c.dof.use_dof = True; c.dof.focus_distance = np.linalg.norm(np.array(focus or to) - np.array(at)); c.dof.aperture_fstop = fstop
    return o
def picture(path, w=900, h=1000, samples=48, bounces=5):
    sc = bpy.context.scene; r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100; r.filepath = path; r.image_settings.file_format = 'PNG' if path.endswith('png') else 'JPEG'; r.image_settings.quality = 93; c = sc.cycles; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .03; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = bounces; c.diffuse_bounces = 3; c.glossy_bounces = 3; c.transmission_bounces = 3; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 6; r.use_persistent_data = True; t = time.time(); bpy.ops.render.render(write_still=True); print('picture', path, round(time.time() - t, 1), 's', flush=True)
# ---------------------------------------------------------------- borrowed things (Poly Haven, CC0) and the setting
def borrow(name, mat=None, high=None, tris=None):
    """A Poly Haven model as one object standing on the origin, `high` units high. mat: cast in another stuff. tris: fewer triangles."""
    bpy.ops.object.select_all(action='DESELECT'); old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{HERE}/models/{name}/{name}.gltf'); new = [o for o in bpy.data.objects if o not in old]; ms = [o for o in new if o.type == 'MESH']
    for o in ms: o.select_set(True)
    bpy.context.view_layer.objects.active = ms[0]
    if len(ms) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM'); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for x in new:
        try:
            if x.type != 'MESH': bpy.data.objects.remove(x)
        except ReferenceError: pass
    co = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3); lo, hi = co.min(0), co.max(0); k = (high or hi[2] - lo[2]) / (hi[2] - lo[2]); co = (co - [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]]) * k; o.data.vertices.foreach_set('co', co.ravel()); o.data.update()
    if tris and len(o.data.polygons) > tris: d = o.modifiers.new('d', 'DECIMATE'); d.ratio = tris / len(o.data.polygons); bpy.ops.object.modifier_apply(modifier='d')
    if mat: o.data.materials.clear(); o.data.materials.append(mat)
    o.name = name; return o
def fbm(x, z, size, seed=0, n=5):
    from scipy.ndimage import map_coordinates
    o = 0; r = np.random.default_rng(seed); g = r.random((64, 64))
    for i in range(n): k = 2 ** i / size; o = o + map_coordinates(g, [np.ravel(z * k + 7 * i), np.ravel(x * k + 13 * i)], order=3, mode='grid-wrap').reshape(np.shape(x)) * .5 ** i
    return o / (2 - .5 ** (n - 1)) * 1.
def ground(height, mat, half=60, n=300, z0=-90, z1=45, name='ground'):
    """Land from a function height(x, z)."""
    x, z = np.meshgrid(np.linspace(-half, half, n), np.linspace(z0, z1, n)); y = height(x, z); i = np.arange(n * n).reshape(n, n); q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); return mesh(name, np.stack([x, y, z], -1).reshape(-1, 3), q, mat)
def cypress(high=5., seed=0, mat=None):
    """A slim dark tree out of many small upright tufts."""
    r = np.random.default_rng(seed); n = 2600; t = r.random(n) ** .8; a = r.random(n) * 6.283; R = high * .115 * np.sin(PI * np.clip(t * .88 + .10, 0, 1)) ** .7 * (1 - .25 * t) * r.uniform(.75, 1.08, n); c = np.stack([R * np.sin(a), high * (.05 + .93 * t), R * np.cos(a)], -1); s = high * r.uniform(.020, .038, n); out = np.stack([np.sin(a), np.full(n, 2.2), np.cos(a)], -1); out /= np.linalg.norm(out, axis=1)[:, None]; side = np.stack([np.cos(a + r.normal(0, .6, n)), np.zeros(n), -np.sin(a)], -1); P = np.stack([c - side * s[:, None] * .35, c + side * s[:, None] * .35, c + out * s[:, None] * 2.1], 1).reshape(-1, 3); return mesh('cypress', P, np.arange(n * 3).reshape(-1, 3), mat or stuff('cypress', (.030, .075, .022), .7, hollow=.7, hollowsize=.4, dirt=(.25, .3, .15), tone=.4), smooth=False)
def sward(name='grass', colour=(.16, .22, .05), other=(.30, .27, .10), tex='coast_sand_rocks_02', size=5.):
    m = stuff(name, colour, .9, 0., tex, size, .5, .5, .05, .4, .6, tone=.5); return m
def bloom(path, out=None, over=.86, gain=.5, sizes=(6, 22, 70)):
    from PIL import Image; from scipy.ndimage import gaussian_filter
    a = np.asarray(Image.open(path).convert('RGB')).astype(np.float32) / 255; k = a.shape[0] / 1000; hot = np.clip(a - over, 0, 1) / (1 - over); m = a.max(2, keepdims=True); hot = a * np.clip((m - over) / (1 - over), 0, 1) ** 1.5; b = sum(gaussian_filter(hot, (s * k, s * k, 0)) * w for s, w in zip(sizes, (.5, .35, .35))); o = 1 - (1 - a) * (1 - np.clip(b * gain, 0, 1)); Image.fromarray((np.clip(o, 0, 1) * 255).astype(np.uint8)).save(out or path, quality=93)
