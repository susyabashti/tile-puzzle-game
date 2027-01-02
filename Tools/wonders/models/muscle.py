"""Muscles, tendons and bones under the skin: how far every point of the skin stands out because of what lies under it. Laid once over the average
body (hair.average(), the map that everything else is drawn on) and worn by every man, stronger or weaker, sharp or softened by the fat above it.

  height(name)            metres per point of the whole skin at level 2
  lift(name)              the part of it that the model's own few points can follow: (n,3) offsets in the rest pose, added to the body by human.person()
  python muscle.py [NAME] OUT.png      clay from four sides, to look at while sculpting

A muscle is a few bundles of fibres. A bundle runs through places on the skin, [(place, half width in mm, height in mm)], and is round across. Bundles
of one muscle melt together, and where two muscles meet a groove is left, as in life. Places are given as an anatomist would:
  arm(t, a), fore, thigh, shin   t = 0..1 along the bone, a = degrees round it: 0 front, 90 outside, 180 back, 270 inside
  front(x, y), back(x, y)        on the trunk, metres
  side(y, a)                     on the trunk, a = degrees from the front round to the side (90) and the back (180)"""
import sys, os, functools, hashlib, numpy as np
import human; from human import RIG, unit
HERE = os.path.dirname(os.path.abspath(__file__)); A = lambda *v: np.array(v, float)
def sst(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
# how much muscle shows, how many millimetres of fat and skin soften it, how much of the round forms (not only what parts them) is kept, how far the belly
# muscle shows, and how much of the bones. Living skin is never thinner than a finger's breadth of softness: below 9 mm muscles turn into cords and scars
MEN = dict(pharaoh=(1.25, 12., .65, 1.35, .35), hauler=(1.50, 13., .85, .20, .30), mason=(1.05, 10., .30, .75, .85), joker=(1.45, 10., .50, 2.0, .60), nubian=(1.70, 10.5, .65, 2.6, .50))

@functools.lru_cache(None)
def skin():
    """The average man's whole skin at level 2: points, normals, quads, and rays to find places on it."""
    import hair, trimesh; from trimesh.ray.ray_pyembree import RayMeshIntersector
    S, q = human._whole(2); v = S @ hair.average(); n = human.vnormals(v, q); f = np.r_[q[:, :3], q[:, [0, 2, 3]]]; w = S @ human.gameweights(); B = human.BONES.index
    trunk = w[:, [B('hips'), B('spine'), B('chest'), B('neck'), B('head')]].sum(1); t = f[(trunk[f] > .35).all(1)]; limbs = f[(trunk[f] < .9).any(1)]
    return v, n, q, w, RayMeshIntersector(trimesh.Trimesh(v, f, process=False)), RayMeshIntersector(trimesh.Trimesh(v, t, process=False))
def hit(o, d, ray):
    loc, _, _ = ray.intersects_location([o], [d], multiple_hits=False); assert len(loc), ('no skin there', o, d); return loc[0]
def along(a, b):
    def place(t, deg):
        a_, b_ = RIG[a], RIG[b]; u = unit(b_ - a_); f = unit(A(0, 0, 1) - u * u[2]); s = np.cross(u, f); s = s if s[0] > 0 else -s; g = np.radians(deg); return hit(a_ + (b_ - a_) * t, f * np.cos(g) + s * np.sin(g), skin()[4])
    return place
arm, fore, thigh, shin = along('shoulder', 'elbow'), along('elbow', 'wrist'), along('hip', 'knee'), along('knee', 'ankle')
front = lambda x, y: hit(A(x, y, .6), A(0, 0, -1.), skin()[5])
back = lambda x, y: hit(A(x, y, -.6), A(0, 0, 1.), skin()[5])
side = lambda y, a: hit(A(.03, y, -.005), A(np.sin(np.radians(a)), 0, np.cos(np.radians(a))), skin()[5])
top = lambda x, z: hit(A(x, 1.7, z), A(0, -1., 0), skin()[4])

def muscles():
    """{name: [bundles]} of the left half."""
    M = {}
    # shoulder: three heads that end together half way down the arm
    M['deltoid'] = [[(front(.128, 1.392), 11, 1.6), (arm(.10, 28), 17, 4.6), (arm(.27, 48), 13, 3.8), (arm(.47, 72), 5, 1.2)]]
    M['deltoid'] += [[(arm(-.10, 92), 12, 1.6), (arm(.08, 82), 17, 4.4), (arm(.26, 82), 13, 4.0), (arm(.49, 80), 5, 1.4)], [(arm(-.08, 125), 12, 1.6), (arm(.10, 112), 16, 4.2), (arm(.27, 98), 12, 3.8), (arm(.49, 84), 5, 1.2)]]
    M['deltoid'] += [[(back(.128, 1.385), 11, 1.5), (arm(.08, 158), 17, 4.2), (arm(.26, 128), 13, 3.8), (arm(.47, 92), 5, 1.2)]]
    # upper arm
    M['biceps'] = [[(arm(.24, 14), 9, .8), (arm(.42, 8), 16, 4.2), (arm(.62, 6), 18, 6.0), (arm(.78, 4), 14, 4.0), (arm(.94, 0), 5, 1.4)], [(arm(.26, -22), 9, .6), (arm(.44, -24), 14, 3.8), (arm(.62, -22), 16, 5.2), (arm(.78, -16), 12, 3.4), (arm(.94, -4), 5, 1.2)]]
    M['brachialis'] = [[(arm(.50, 58), 6, .6), (arm(.68, 54), 10, 3.0), (arm(.84, 46), 9, 2.6), (arm(.97, 28), 5, .6)]]
    M['triceps outer'] = [[(arm(.16, 142), 8, .8), (arm(.34, 128), 14, 4.4), (arm(.50, 126), 14, 4.8), (arm(.66, 138), 9, 2.0), (arm(.76, 150), 5, .4)]]
    M['triceps long'] = [[(arm(.14, 202), 9, .8), (arm(.34, 204), 15, 4.4), (arm(.52, 204), 15, 4.6), (arm(.70, 200), 9, 1.8), (arm(.80, 194), 5, .4)]]
    M['triceps inner'] = [[(arm(.60, 232), 6, .5), (arm(.76, 226), 9, 2.6), (arm(.92, 212), 6, .8)], [(arm(.66, 118), 6, .4), (arm(.80, 122), 8, 2.0), (arm(.92, 138), 5, .6)]]
    # forearm: the long outer muscle comes from above the elbow
    M['brachioradialis'] = [[(arm(.74, 60), 6, .6), (arm(.90, 48), 11, 3.4), (fore(.10, 34), 14, 5.0), (fore(.28, 20), 12, 3.8), (fore(.48, 10), 7, 1.6), (fore(.85, 6), 3.2, .7)]]
    M['wrist extensors'] = [[(arm(.88, 78), 6, .5), (fore(.08, 62), 11, 3.4), (fore(.28, 50), 11, 3.6), (fore(.48, 42), 7, 1.6), (fore(.80, 40), 3, .5)]]
    M['finger extensors'] = [[(fore(.02, 98), 6, .8), (fore(.18, 90), 10, 3.2), (fore(.40, 82), 9, 2.6), (fore(.65, 78), 5, 1.2), (fore(.95, 76), 3.5, .7)]]
    M['outer edge'] = [[(fore(.05, 122), 6, .8), (fore(.24, 118), 9, 2.6), (fore(.48, 114), 7, 1.8), (fore(.78, 116), 3.5, .8)]]
    M['thumb cords'] = [[(fore(.56, 66), 4, .3), (fore(.72, 42), 7, 1.8), (fore(.90, 16), 4.5, 1.1)]]
    M['wrist flexors'] = [[(fore(.00, 262), 6, .8), (fore(.16, 268), 11, 3.4), (fore(.36, 280), 10, 2.8), (fore(.58, 292), 5, 1.2), (fore(.95, 296), 2.6, .8)], [(fore(.00, 250), 6, .8), (fore(.18, 250), 10, 3.0), (fore(.40, 262), 9, 2.4), (fore(.66, 276), 4, 1.0), (fore(.96, 280), 2.4, .8)]]
    M['inner edge'] = [[(fore(.02, 226), 6, .8), (fore(.20, 216), 12, 3.4), (fore(.44, 210), 10, 2.6), (fore(.72, 214), 5, 1.0), (fore(.96, 222), 3, .8)]]
    M['pronator'] = [[(fore(-.05, 272), 6, 1.0), (fore(.08, 300), 9, 2.4), (fore(.26, 338), 6, .8)]]
    # chest: fibres fan out from collarbone and breastbone to the arm
    fold = arm(.17, 8)
    M['chest'] = [[(front(.030, 1.366), 11, 1.4), (front(.075, 1.345), 16, 2.8), (front(.125, 1.330), 14, 2.8), (fold, 8, 1.2)], [(front(.018, 1.325), 13, 2.0), (front(.070, 1.308), 18, 3.6), (front(.125, 1.308), 16, 3.8), (fold, 8, 1.2)],
        [(front(.018, 1.280), 13, 2.2), (front(.070, 1.268), 18, 4.0), (front(.125, 1.280), 16, 4.4), (fold, 8, 1.2)], [(front(.022, 1.238), 12, 2.0), (front(.070, 1.234), 16, 4.0), (front(.118, 1.252), 15, 4.4), (front(.158, 1.292), 10, 2.2)]]
    # the saw teeth on the ribs, and the outer belly muscle that grips between them
    for i, (y, a, b) in enumerate(((1.222, 98, 66), (1.190, 96, 60), (1.158, 93, 55), (1.126, 90, 52))): M[f'saw {i}'] = [[(side(y + .018, a), 5, .8), (side(y + .004, (a + b) / 2), 8.5, 2.6), (side(y - .012, b), 5, .9)]]
    M['outer belly'] = [[(side(1.170 - .032 * i, 70 - 6 * i), 5, .5), (side(1.120 - .026 * i, 76 - 5 * i), 9, 1.5), (side(1.030 - .012 * i, 84 - 9 * i), 11, 1.7), (side(.985, 78 - 11 * i), 8, .8)] for i in range(4)]
    M['flank'] = [[(side(1.004, 56), 8, .5), (side(.994, 82), 17, 2.2), (side(.998, 116), 17, 1.8), (side(1.006, 140), 9, .4)]]
    for i, (y, w, h) in enumerate(((1.169, 16, 2.0), (1.134, 18, 2.9), (1.095, 19.5, 2.9), (1.050, 20, 1.7))):  # four pads each side, held apart by tendons that run a little uphill
        o = (.003, -.002, .001, 0)[i]; M[f'pad {i}'] = [[(front(.013, y + o - .002), w * .80, h * .65), (front(.032, y + o), w, h), (front(.052, y + o + .003), w * .92, h * .85), (front(.064, y + o + .004), w * .7, h * .35)]]
    M['pad low'] = [[(front(.030, 1.030), 17, 1.2), (front(.030, .985), 19, 1.8), (front(.024, .930), 15, 1.0)]]
    # back
    M['trapezius'] = [[(back(.020, 1.440), 12, 1.6), (top(.080, -.030), 13, 2.6), (top(.135, -.030), 9, 1.0)], [(back(.020, 1.400), 13, 1.8), (back(.070, 1.390), 14, 2.8), (back(.130, 1.388), 9, 1.0)], [(back(.018, 1.350), 13, 2.0), (back(.055, 1.350), 13, 2.4), (back(.098, 1.368), 8, .8)],
        [(back(.014, 1.160), 6, .6), (back(.024, 1.230), 11, 1.6), (back(.048, 1.300), 12, 1.8), (back(.078, 1.350), 8, .8)]]
    M['shoulder blade'] = [[(back(.070, 1.300), 9, .8), (back(.105, 1.315), 14, 3.6), (back(.145, 1.335), 10, 1.6)], [(back(.080, 1.268), 9, .8), (back(.112, 1.285), 12, 3.2), (back(.148, 1.312), 9, 1.4)]]
    M['under the blade'] = [[(back(.088, 1.232), 8, .8), (back(.118, 1.250), 12, 3.4), (back(.150, 1.282), 9, 1.6)]]
    M['broad back'] = [[(back(.040, 1.030), 9, .6), (back(.080, 1.110), 16, 2.0), (back(.118, 1.185), 18, 3.4), (back(.150, 1.255), 12, 2.2)], [(side(1.050, 138), 8, .4), (side(1.120, 122), 15, 2.4), (side(1.190, 112), 16, 4.0), (side(1.255, 110), 12, 2.6)], [(back(.030, 1.110), 9, .6), (back(.070, 1.170), 15, 1.8), (back(.108, 1.215), 14, 2.4), (back(.142, 1.262), 9, 1.2)]]
    M['spine cords'] = [[(back(.026, .965), 10, 1.0), (back(.030, 1.020), 12, 3.6), (back(.031, 1.090), 12.5, 3.6), (back(.028, 1.170), 12, 1.8), (back(.024, 1.230), 8, .5)]]
    # legs
    M['thigh middle'] = [[(thigh(.10, 22), 10, .8), (thigh(.32, 14), 20, 3.8), (thigh(.55, 8), 21, 4.4), (thigh(.74, 4), 14, 2.4), (thigh(.88, 2), 9, .8)]]
    M['thigh outer'] = [[(thigh(.16, 66), 12, .8), (thigh(.38, 56), 21, 4.0), (thigh(.60, 50), 22, 4.8), (thigh(.78, 44), 16, 4.4), (thigh(.92, 38), 8, .8)]]
    M['thigh inner'] = [[(thigh(.44, -38), 12, .8), (thigh(.62, -40), 18, 3.8), (thigh(.80, -42), 18, 6.0), (thigh(.92, -40), 11, 2.4), (thigh(1.0, -34), 6, .4)]]
    M['adductors'] = [[(thigh(.06, -72), 12, .8), (thigh(.24, -84), 22, 3.0), (thigh(.48, -96), 16, 2.0), (thigh(.70, -100), 8, .6)]]
    M['hamstring outer'] = [[(thigh(.12, 166), 12, .8), (thigh(.38, 154), 19, 4.0), (thigh(.62, 148), 16, 3.8), (thigh(.84, 138), 8, 2.4), (thigh(1.03, 122), 4.5, 1.8)]]
    M['hamstring inner'] = [[(thigh(.12, 190), 12, .8), (thigh(.38, 200), 19, 4.0), (thigh(.62, 208), 15, 3.6), (thigh(.84, 222), 7, 2.4), (thigh(1.04, 240), 4.5, 1.8)]]
    M['calf inner'] = [[(shin(-.02, 208), 9, .8), (shin(.10, 212), 18, 4.0), (shin(.24, 216), 20, 6.0), (shin(.37, 212), 13, 3.6), (shin(.44, 204), 7, .4)]]
    M['calf outer'] = [[(shin(-.02, 152), 9, .8), (shin(.10, 148), 17, 4.0), (shin(.21, 146), 18, 5.4), (shin(.32, 148), 12, 3.2), (shin(.39, 154), 7, .4)]]
    M['calf deep'] = [[(shin(.28, 112), 7, .6), (shin(.42, 122), 9, 2.4), (shin(.58, 142), 7, 1.0)], [(shin(.34, 252), 8, .6), (shin(.48, 240), 10, 2.6), (shin(.62, 220), 7, 1.0)]]
    M['shin outer'] = [[(shin(.05, 36), 7, .8), (shin(.18, 34), 13, 3.8), (shin(.38, 28), 12, 3.4), (shin(.60, 14), 6, 1.6), (shin(.86, -4), 4, 1.2)]]
    M['toe lifter'] = [[(shin(.12, 62), 6, .6), (shin(.30, 58), 8, 1.8), (shin(.55, 48), 6, 1.4), (shin(.84, 26), 3.5, .8)]]
    M['ankle bender'] = [[(shin(.05, 92), 7, .8), (shin(.22, 90), 10, 2.8), (shin(.46, 92), 7, 1.6), (shin(.78, 118), 4, 1.0)]]
    return M

def bones():
    """What stands out hard: (place, half width, height) lines like muscles, but not softened as much; and hollows, with heights below nothing."""
    e, k = RIG['elbow'], RIG['knee']
    B = [[(front(.022, 1.385), 11, 3.4), (front(.055, 1.392), 10, 3.8), (front(.095, 1.402), 10, 3.6), (top(.140, -.006), 11, 2.8), (top(.165, -.020), 11, 1.8)],  # collarbone
        [(back(.062, 1.352), 5, .8), (back(.100, 1.372), 5.5, 1.8), (back(.140, 1.394), 6, 1.8), (top(.168, -.040), 7, 1.4)],  # ridge of the shoulder blade
        [(back(.062, 1.350), 5, .8), (back(.060, 1.300), 5, 1.6), (back(.070, 1.252), 6, 1.4), (back(.086, 1.232), 5, .5)],  # its inner edge
        [(side(1.135, 40), 5, .6), (side(1.105, 56), 6, 1.6), (side(1.085, 78), 6, 1.4), (side(1.078, 96), 5, .5)],  # lowest ribs
        [(front(.018, 1.196), 4, .5), (front(.040, 1.176), 5, 1.4), (front(.068, 1.146), 5.5, 1.6), (front(.088, 1.118), 5, .7)],  # arch of the ribs
        [(shin(.04, -4), 7, 1.2), (shin(.30, -14), 4.5, 1.8), (shin(.60, -20), 4, 1.4), (shin(.88, -34), 5, .6)],  # edge of the shin
        [(fore(-.01, 178), 6, 2.0), (fore(.06, 168), 5, 1.6), (fore(.40, 150), 3.6, .8), (fore(.80, 142), 3.6, .8)]]  # edge of the forearm
    H = [[(arm(.34, 170), 6, -.8), (arm(.60, 168), 11, -2.6), (arm(.80, 174), 10, -1.8), (arm(.94, 178), 6, -.4)],  # flat tendon of the triceps
        [(thigh(.10, 40), 5, -.6), (thigh(.34, -30), 6, -1.6), (thigh(.56, -62), 6, -1.4), (thigh(.78, -84), 5, -.6)],  # the long tailor's muscle
        [(thigh(.24, 96), 7, -.8), (thigh(.55, 92), 9, -2.4), (thigh(.85, 86), 8, -2.0), (thigh(1.0, 82), 6, -.6)],  # flat band outside
        [(thigh(.95, 178), 12, -1.0), (thigh(1.03, 180), 16, -3.0), (shin(.05, 180), 8, -1.0)],  # hollow of the knee
        [(shin(.14, -34), 7, -.4), (shin(.40, -42), 10, -1.4), (shin(.72, -50), 7, -.8)],  # flat of the shin bone
        [(front(.0725, 1.168), 5, -.4), (front(.0735, 1.12), 6.5, -2.4), (front(.0715, 1.05), 7, -2.4), (front(.056, .965), 6, -.8)],  # beside the straight belly muscle
        [(front(.028, 1.206), 5, -.8), (front(.075, 1.203), 6, -2.0), (front(.120, 1.222), 6, -2.0), (front(.150, 1.258), 5, -.8)],  # under the chest
        [(front(.104, 1.372), 7, -1.0), (front(.118, 1.352), 8, -1.8), (arm(.10, 6), 5, -1.2)]]  # between chest and shoulder
    L = [(A(.116, .492, .064), 17, 5.0), (A(.116, .446, .058), 9, 3.0), (A(.090, .488, .020), 11, 2.2), (A(.146, .488, .018), 11, 1.8), (A(.143, .442, -.005), 7, 2.0), (fore(.965, 128), 8.5, 3.0), (e + A(.004, .004, -.044), 9, 3.4), (arm(.985, 262), 8, 2.6), (arm(.99, 100), 6, 1.2), (A(.098, .092, -.018), 10, 2.0), (A(.156, .082, -.034), 9, 2.4)]  # knee cap, under it, condyles, head of the outer shin bone, wrist, elbow, ankles
    D = [(A(.094, .452, .046), 8, -2.4), (A(.140, .452, .044), 8, -2.4), (A(.088, .508, .046), 8, -1.4), (A(.146, .512, .042), 8, -1.4), (fore(.03, 142), 7, -1.8), (front(.052, 1.412), 13, -2.6), (front(0, 1.388), 8, -2.6), (thigh(-.02, 88), 26, -2.2)]  # beside the knee, elbow, over the collarbone, pit of the throat, hip
    return B, H, L, D

WIDER, MELT = 1.5, dict(deltoid=2.6)  # bundles side by side reach into each other; the higher the number, the more the parts of a muscle show
def ribbon(pts, v, n, tree, wider=1.):
    """Height and nearness of one bundle on every point of the left side. Round across; ends run out."""
    from scipy.interpolate import PchipInterpolator, CubicSpline; from scipy.spatial import cKDTree
    half, ids = tree; P = np.array([p for p, _, _ in pts]); W = np.array([w for _, w, _ in pts]) * .001 * wider; H = np.array([h for _, _, h in pts]) * .001; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; k = np.linspace(0, l[-1], max(int(l[-1] / .002), 6))
    q = CubicSpline(l, P)(k) if len(P) > 2 else P[0] + (P[1] - P[0]) * (k / l[-1])[:, None]; w, h = PchipInterpolator(l, W)(k), PchipInterpolator(l, H)(k); d, i = half.query(q, k=4); a = 1 / (d + 1e-4) ** 2; a /= a.sum(1, keepdims=True); idx = ids[i]; m = unit((n[idx] * a[..., None]).sum(1)); q = q + m * (((v[idx] * a[..., None]).sum(1) - q) * m).sum(1, keepdims=True)
    t = unit(np.gradient(q, axis=0)); R = w.max() * 1.3; near = np.unique(np.concatenate(half.query_ball_point(q, R)).astype(int)); near = ids[near]; d, i = cKDTree(q).query(v[near]); r = v[near] - q[i]; s = (r * t[i]).sum(1); r = r - s[:, None] * t[i]; over = np.where((i == 0) | (i == len(q) - 1), np.abs(s), 0); dist = np.hypot(np.linalg.norm(r, axis=1), over)
    x = dist / w[i]; o = h[i] * np.clip(1 - x * x, 0, 1) ** .9 * sst(-.1, .45, (n[near] * m[i]).sum(1)); return near, o
@functools.lru_cache(None)
def smoother():
    """One step of evening out over the skin's own net."""
    from scipy.sparse import csr_matrix, diags
    v, _, q, *_ = skin(); m = len(v); e = np.r_[q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 3]], q[:, [3, 0]]]; W = csr_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (m, m)); W.data[:] = 1; return diags(1 / np.maximum(np.asarray(W.sum(1)).ravel(), 1)) @ W
def soften(h, mm):
    """Evened out as by a layer of fat: a bell of about this many millimetres. The net's edges are 4.5 mm."""
    for _ in range(int(round((mm / 4.5) ** 2 * 2))): h = .5 * h + .5 * (smoother() @ h)
    return h
def mirror(h):
    """The right side: the left one's heights, looked up across the middle, a touch different here and there so that nobody is a mirror image."""
    from scipy.spatial import cKDTree
    v = skin()[0]; l = np.nonzero(v[:, 0] > -.004)[0]; r = np.nonzero(v[:, 0] < 0)[0]; import faces; shift = np.stack([faces.fbm(v[r], .09, 2, 70 + i) for i in range(3)], 1) * .006; d, i = cKDTree(v[l]).query(v[r] * [-1, 1, 1] + shift, k=3); w = 1 / (d + 1e-5) ** 2; w /= w.sum(1, keepdims=True); k = 1 + .10 * faces.fbm(v[r], .12, 2, 77); o = h.copy(); o[r] = (h[l][i] * w).sum(1) * k; return o

@functools.lru_cache(None)
def under():
    """The average man without fat: (muscles, bones and tendons, hollows), metres on every point, kept in cache/."""
    key = hashlib.md5(open(os.path.abspath(__file__), 'rb').read()).hexdigest()[:10]; f = f'{HERE}/cache/muscle-{key}.npz'
    if os.path.exists(f): d = np.load(f); return d['m'], d['b'], d['h']
    from scipy.spatial import cKDTree
    v, n, q, w, *_ = skin(); use = np.zeros(len(v), bool); use[np.unique(q)] = True; ids = np.nonzero(use & (v[:, 0] > -.03))[0]; T = (cKDTree(v[ids]), ids)
    def pile(lists, p, wider=1.):
        s = np.zeros(len(v))
        for b in lists: i, o = ribbon(b, v, n, T, wider); s[i] += np.maximum(o * 1000, 0) ** p
        return s ** (1 / p)
    whole = np.zeros(len(v)); LEGS = ('thigh', 'hamstring', 'calf', 'shin', 'toe', 'ankle', 'adductors')
    for name, L in muscles().items():
        if name.startswith('pad'): continue  # the belly has its own soft forms: pads()
        if name.startswith(LEGS): L = [[(p, w, h * 1.35) for p, w, h in l] for l in L]
        one = len(L) == 1; p = MELT.get(name, 1.7); whole += (pile(L, 4) if one else pile(L, p, WIDER if name not in MELT else 1.25) * (.72 if name not in MELT else .9)) ** 9
    m = whole ** (1 / 9) * .001; B, H, L, D = bones(); b = pile(B, 5); h = pile([[(p, x, -y) for p, x, y in l] for l in H], 5)
    dot = lambda c, r: np.exp(-(np.linalg.norm(v - c, axis=1) / (r * .001)) ** 2 * 1.3) * (v[:, 0] > -.02)
    for c, r, y in L: b = np.maximum(b, dot(c, r) * y)
    for c, r, y in D: h = np.maximum(h, dot(c, r) * -y)
    m, b, h = (mirror(x) for x in (m, b * .001, h * .001)); np.savez(f, m=m, b=b, h=h); return m, b, h

def pads(v, n):
    """The straight belly muscle as light shows it on a lean man: a shallow dip down the middle and soft pillows, no lines. Metres, up to 5 mm."""
    x, y = np.abs(v[:, 0]), v[:, 1]; wide = .056 + .016 * sst(1.00, 1.12, y); u = x / wide; o = (.40 + .60 * sst(.0, .50, u)) * sst(1.30, .62, u); y = y - .006 * sst(0, 1., u)
    for k, (at, deep) in enumerate(((1.160, .42), (1.106, .56), (1.050, .48))): o = o * (1 - deep * np.exp(-((y - at + .003 * np.sign(v[:, 0]) * (k - 1)) / .0140) ** 2))
    return .0050 * o * sst(.905, .990, y) * sst(1.212, 1.180, y) * (.45 + .55 * sst(1.02, 1.06, y)) * sst(.1, .5, n[:, 2])
FLANK = dict(pharaoh=8., hauler=0., mason=8., joker=9., nubian=11.)  # mm
def flanks(v, n):
    """The slanting belly muscles over the hip bones: from the ribs a real man's sides run nearly straight down to them, he has no wasp waist. 0..1."""
    return np.exp(-((v[:, 1] - 1.078) / .052) ** 2) * sst(.982, 1.030, v[:, 1]) * sst(.20, .80, np.abs(n[:, 0]))
@functools.lru_cache(None)
def height(name):
    import faces; from scipy.spatial import cKDTree
    much, fat, keep, belly, bones_ = MEN[name]; m, b, h = under(); v, n = skin()[:2]; wear = skin()[3]; of = lambda *k: sum(wear[:, human.BONES.index(x + s)] for x in k for s in 'LR'); limbs = np.clip(of('fore', 'shin') + .6 * of('arm', 'thigh'), 0, 1)
    a = soften(m, fat); a = a + (soften(m, max(fat * .8, 9.)) - a) * limbs; a = a - soften(m, 34) * (1 - keep)  # without the round forms the model has them already, and only what parts them is added
    low = sst(1.13, 1.04, v[:, 1]) * sst(.88, .97, v[:, 1]); a = a * (1 - .6 * low * dict(hauler=1., pharaoh=.4).get(name, 0.))
    o = much * a + belly * soften(pads(v, n), 6.) + .001 * FLANK[name] * soften(flanks(v, n) * (1 - limbs), 12.) + bones_ * soften(b, 8.) - .30 * soften(h, 12.)
    z = (v + n * o[:, None])[:, 2]; wide = 1. if name == 'hauler' else 1.8; back = sst(.036 * wide, .012 * wide, np.abs(v[:, 0])) * sst(.95, 1.00, v[:, 1]) * sst(1.46, 1.38, v[:, 1]) * sst(-.2, -.7, n[:, 2]); o = o + back * (soften(z, 16. * wide) - z) / np.minimum(n[:, 2], -.5)  # the furrow of the spine is a wide, round valley: any edge in it looks like a line drawn down his back
    edge = cKDTree(faces.collar()).query(v)[0]; o = o * sst(.004, .045, edge) * (v[:, 1] < 1.50); return o * (1 - of('hand', 'foot'))
@functools.lru_cache(None)
def lift(name):
    """Level 0 keeps its numbers in all finer levels, so its points can be read off directly."""
    import hair; n0 = skin()[1][:human.base().n]; h = height(name)[:human.base().n]; return n0 * h[:, None]

def clay(v, n, q, out, views=(35, 90, 145, 180, -35), size=(520, 1100), box=(.72, 1.02), light=(-.55, .75, .5)):
    """The bare form in one colour, seen from some sides."""
    import trimesh; from trimesh.ray.ray_pyembree import RayMeshIntersector; from PIL import Image
    f = np.r_[q[:, :3], q[:, [0, 2, 3]]]; R = RayMeshIntersector(trimesh.Trimesh(v, f, process=False)); W, H = size; ims = []; cy = box[1]; h = box[0] * 2 * H / W / 2
    for g in views:
        g = np.radians(g); d = A(np.sin(g), 0, np.cos(g)); r = A(np.cos(g), 0, -np.sin(g)); y, x = np.mgrid[0:H, 0:W]; o = d * 2 + (x.ravel()[:, None] / W - .5) * box[0] * r + A(0, 1, 0) * (cy + (.5 - y.ravel()[:, None] / H) * box[0] * H / W); loc, i, t = R.intersects_location(o, np.tile(-d, (len(o), 1)), multiple_hits=False); b = trimesh.triangles.points_to_barycentric(v[f[t]], loc); m = unit((n[f[t]] * b[..., None]).sum(1)); L = unit(r * light[0] + A(0, 1, 0) * light[1] + d * light[2]); a = np.clip(m @ L, 0, 1); hv = unit(L + d); c = .10 + .12 * (m[:, 1:2] * .5 + .5) + (a[:, None] * .75 + .22 * np.clip(m @ hv, 0, 1)[:, None] ** 24) * A(1, .94, .86); im = np.full((H * W, 3), .16); im[i] = c; ims.append((np.clip(im, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8).reshape(H, W, 3))
    Image.fromarray(np.concatenate(ims, 1)).save(out)
if __name__ == '__main__':
    a = sys.argv[1:]; name = a[0] if a and a[0] in MEN else 'nubian'; out = [x for x in a if x.endswith('.png')][0]; S, q = human._whole(2); o = human.person(name); v0 = S @ (o.v - getattr(o, 'lift', 0)); n = human.vnormals(v0, q); v = v0 + n * height(name)[:, None]; print('height mm', height(name).min() * 1000, height(name).max() * 1000)
    kw = dict(box=(.44, 1.23), size=(560, 700)) if 'top' in a else dict(box=(.40, .47), size=(480, 1000)) if 'legs' in a else {}
    clay(v, human.vnormals(v, q), q, out, **kw)
    if 'plain' in a: clay(v0, n, q, out.replace('.png', '-plain.png'), **kw)
