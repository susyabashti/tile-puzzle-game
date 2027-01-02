"""One wonder as one file: colours and the shade in its hollows baked into the points, every repeated mesh stored once. python3 export.py NAME -> out/NAME.glb"""
import sys, os, json, struct, time, numpy as np, warnings; warnings.filterwarnings('ignore')
import kit; REC = {}; real = kit.stuff; import inspect; SIG = inspect.signature(real)
def rec(*a, **k): b = SIG.bind(*a, **k); b.apply_defaults(); REC.setdefault(b.arguments['name'], dict(b.arguments)); return real(*a, **k)
kit.stuff = rec; import bpy, trimesh, importlib, human
from trimesh.ray.ray_pyembree import RayMeshIntersector
name = sys.argv[1]; M = importlib.import_module(name); kit.start(); kit.light('gold'); t0 = time.time()
M.build(*(['gold'] if name == 'rhodes' else ['statue'] if name == 'olympia' else ['living'] if name != 'halicarnassus' else ['']), land=False)
dg = bpy.context.evaluated_depsgraph_get(); T = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float); objs = [o for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render]; by = {}
for o in objs: by.setdefault(o.data.name + ('' if not o.modifiers else o.name), []).append(o)
U, W_v, W_f, nv = [], [], [], 0
for key, L in by.items():
    e = L[0].evaluated_get(dg); m = e.to_mesh(); m.calc_loop_triangles(); k = len(m.loop_triangles)
    if not k: continue
    lv = np.empty(len(m.loops), np.int32); m.loops.foreach_get('vertex_index', lv); tl = np.empty(k * 3, np.int32); m.loop_triangles.foreach_get('loops', tl); tm = np.empty(k, np.int32); m.loop_triangles.foreach_get('material_index', tm); co = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', co); co = co.reshape(-1, 3); cn = np.empty(len(m.loops) * 3, np.float32); m.corner_normals.foreach_get('vector', cn); cn = cn.reshape(-1, 3)
    mats = [x.name if x else 'none' for x in e.data.materials] or ['none']; attrs = {a.name: (a.domain, np.array([0.])) for a in m.color_attributes}; cols = {}
    for a in m.color_attributes:
        c = np.empty(len(a.data) * 4, np.float32); a.data.foreach_get('color', c); c = c.reshape(-1, 4)[:, :3]; cols[a.name] = c[lv] if a.domain == 'POINT' else c
    Ms = [np.array(o.matrix_world) for o in L]; P = co @ T.T; N = cn @ T.T; G = np.eye(4); G[:3, :3] = T; X = [G @ q @ np.linalg.inv(G) for q in Ms]; tri = lv[tl].reshape(-1, 3)
    for q in X: W_v.append(P @ q[:3, :3].T + q[:3, 3]); f = tri + nv; W_f.append(f[:, ::-1] if np.linalg.det(q[:3, :3]) < 0 else f); nv += len(P)
    U.append(dict(name=L[0].name, P=P, N=N, lv=lv, tl=tl.reshape(-1, 3), tm=tm, mats=mats, cols=cols, X=X)); e.to_mesh_clear()
HAND = {'lapis brick': dict(colour=(.012, .062, .38), rough=.2, coat=.6, tex='brick'), 'night brick': dict(colour=(.008, .036, .21), rough=.2, coat=.6, tex='brick'), 'sand brick': dict(colour=(.66, .42, .19), rough=.55, tex='brick', dirt=(.5, .3, .2)),
        'pool': dict(colour=(.008, .32, .34), rough=.05, hollow=0), 'fall': dict(colour=(.62, .88, .92), rough=.12, hollow=0), 'mist': dict(hollow=0), 'leaf': dict(attr='c', rough=.5, hollow=.45, hollowsize=.12, dirt=(.25, .3, .25)), 'fire': dict(hollow=0)}
trans = lambda n: n in bpy.data.materials and any(x.type == 'BSDF_TRANSPARENT' for x in bpy.data.materials[n].node_tree.nodes)
V, F = np.concatenate(W_v), np.concatenate(W_f); R = RayMeshIntersector(trimesh.Trimesh(V, F, process=False)); rng = np.random.default_rng(1); D = rng.normal(size=(20, 3)); D /= np.linalg.norm(D, axis=1)[:, None]
def shade(P, N, far=.55):
    o = np.zeros(len(P))
    for d in D: q = d + N * 1.02; q = q / np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-6); i = R.intersects_first(P + N * .006 + q * .004, q); h = np.nonzero(i >= 0)[0]; c = V[F[i[h], 0]]; n = np.cross(V[F[i[h], 1]] - c, V[F[i[h], 2]] - c); dn = (n * q[h]).sum(1); dist = ((c - P[h]) * n).sum(1) / np.where(np.abs(dn) < 1e-9, 1e-9, dn); o[h] += np.clip(1 - dist / far, 0, 1)
    return 1 - o / len(D)
buf, acc, views, meshes, nodes, mats, midx = bytearray(), [], [], [], [], [], {}
def put(a, target, kind, comp, mm=False):
    while len(buf) % 4: buf.append(0)
    views.append(dict(buffer=0, byteOffset=len(buf), byteLength=a.nbytes, target=target)); buf.extend(a.tobytes()); d = dict(bufferView=len(views) - 1, componentType=comp, count=len(a) if kind != 'SCALAR' else a.size, type=kind)
    if mm: d |= dict(min=a.min(0).tolist(), max=a.max(0).tolist())
    acc.append(d); return len(acc) - 1
uniq = allt = 0; names = []
for u in U:
    pr = []; q = u['X'][0]; uniq += len(u['tl']); allt += len(u['tl']) * len(u['X'])
    for mi in np.unique(u['tm']):
        mn = u['mats'][min(mi, len(u['mats']) - 1)]; r = REC.get(mn); l = u['tl'][u['tm'] == mi]; ul, inv = np.unique(l, return_inverse=True); K = np.c_[u['lv'][ul], np.round(u['N'][ul] * 200).astype(int)]; _, first, back = np.unique(K, axis=0, return_index=True, return_inverse=True); s = ul[first]; idx = back.ravel()[inv.ravel()].astype(np.uint32); p, n = u['P'][u['lv'][s]], u['N'][s]
        if r is None and mn in HAND: r = dict(dict(rough=.8, metal=0, hollow=.5, hollowsize=.3, dirt=(.3, .28, .35), attr=None, emit=None, glow=0, coat=0, sss=0, colour=(1, 1, 1)), **HAND[mn])
        if r is None: print('UNKNOWN', mn); base = dict(colour=(.10, .15, .05), rough=.8, metal=0, hollow=.4, hollowsize=.3, dirt=(.3, .3, .2), attr=None, emit=None, glow=0, coat=0, sss=0); r = base
        c = np.tile(np.array(r['colour'][:3], np.float32), (len(p), 1)); 
        if r['attr'] in u['cols']: c = c * u['cols'][r['attr']][s]
        em = r['emit']
        if mn == 'fire' and 'heat' in u['cols'] and name == 'alexandria': h = u['cols']['heat'][s][:, :1]; c = np.array([1., .42, .04]) * (1 - h) + np.array([.9, .09, .002]) * h; c = c * (1.1 - .7 * h); r = dict(r, fire=True)
        elif 'heat' in u['cols'] and (em or mn == 'fire'): c = u['cols']['heat'][s] * 1.0; em = None; r = dict(r, fire=True)
        elif em and not r.get('fire') and r['glow'] > .8: c[:] = 1
        if r['hollow'] and len(p):
            wp, wn = p @ q[:3, :3].T + q[:3, 3], n @ np.linalg.inv(q[:3, :3]); wn /= np.maximum(np.linalg.norm(wn, axis=1, keepdims=True), 1e-6); fine = mn in ('hair', 'beard', 'brow', 'ivoryhair') or mn.startswith('enamel') or u['name'].startswith('key'); a = shade(wp, wn, .05 if fine else max(.25, min(1.2, r['hollowsize'] * 2.2))); k = np.clip((.92 - a) / .62, 0, 1)[:, None] * (.25 if fine else min(1, r['hollow'] + .25)); c = c * (1 - k) + c * np.array(r['dirt']) * k
        if mn == 'ivoryhair': c = np.minimum(c * 1.28, 1)
        g = human.np.sin(p @ [3.1, 2.3, 2.9]) * .5 + np.sin(p @ [-1.7, 4.1, 1.3] + 2) * .5; c = np.clip(c * (1 + r.get('tone', .1) * .35 * g[:, None]), 0, 1)
        if mn not in midx:
            midx[mn] = len(mats); tr = trans(mn); x = dict(name=mn, pbrMetallicRoughness=dict(metallicFactor=float(r['metal']), roughnessFactor=float(np.clip(r['rough'], .08, 1))), doubleSided=True, extras=dict(coat=r['coat'], fire=bool(r.get('fire')), trans=tr, tex=r.get('tex') or '', glow=float(r['glow'] if em else 0)))
            if em and r['glow']: k = float(r['glow']); x['emissiveFactor'] = [float(min(1, e)) for e in em]
            if tr: x['alphaMode'] = 'BLEND'; x['pbrMetallicRoughness']['baseColorFactor'] = [1, 1, 1, .35]
            mats.append(x)
        col = np.c_[np.round(np.sqrt(c) * 255), np.full(len(c), 255)].astype(np.uint8); j = put(col, 34962, 'VEC4', 5121); acc[j]['normalized'] = True  # square roots: the page squares them again
        pr.append(dict(attributes=dict(POSITION=put(p.astype(np.float32), 34962, 'VEC3', 5126, True), NORMAL=put(n.astype(np.float32), 34962, 'VEC3', 5126), COLOR_0=j), indices=put(idx, 34963, 'SCALAR', 5125), material=midx[mn]))
    meshes.append(dict(name=u['name'], primitives=pr))
    for x in u['X']: nodes.append(dict(mesh=len(meshes) - 1, matrix=x.T.ravel().tolist(), name=u['name']))
J = json.dumps(dict(asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes, meshes=meshes, materials=mats, accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(buf))])).encode(); J += b' ' * (-len(J) % 4); buf += b'\0' * (-len(buf) % 4); os.makedirs('live', exist_ok=True); raw = f'/tmp/{name}-raw.glb'
raw = f'out/{name}.glb'; open(raw, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(J) + len(buf)) + struct.pack('<II', len(J), 0x4E4F534A) + J + struct.pack('<II', len(buf), 0x004E4942) + bytes(buf))
print(name, 'different', uniq, 'all', allt, 'MB', round(os.path.getsize(raw) / 1e6, 2), 'time', round(time.time() - t0, 1), 'see-through:', [n for n in midx if trans(n)], 'glowing:', [m['name'] for m in mats if 'emissiveFactor' in m])
