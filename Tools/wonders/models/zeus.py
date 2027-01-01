"""Zeus: the muscular body for the statue, out of the free MakeHuman model and our own muscle map."""
import people, muscle
T = {}
def t(k, x): T[k] = x
t('torso/torso-vshape-incr', .50); t('torso/torso-muscle-pectoral-incr', .85); t('torso/torso-muscle-dorsi-incr', .60)
t('torso/measure-shoulder-dist-incr', .36); t('torso/measure-bust-circ-incr', .35); t('torso/torso-scale-depth-incr', .25)
t('arms/*-upperarm-muscle-incr', .85); t('arms/*-upperarm-shoulder-muscle-incr', .9); t('arms/*-lowerarm-muscle-incr', .8)
t('neck/neck-scale-horiz-incr', .6); t('neck/neck-scale-depth-incr', .4); t('neck/neck-back-scale-depth-incr', .4)
t('stomach/stomach-tone-incr', 1.0)
t('arms/*-upperarm-scale-horiz-incr', .40); t('arms/*-upperarm-scale-depth-incr', .42); t('arms/*-lowerarm-scale-horiz-incr', .35); t('arms/*-lowerarm-scale-depth-incr', .35)
t('hands/*-hand-fingers-distance-decr', .6); t('hands/*-hand-fingers-length-decr', .15)
t('torso/measure-waist-circ-incr', .35); t('legs/*-upperleg-muscle-incr', .8); t('legs/*-lowerleg-muscle-incr', 1.0)
# the face: a stern man of sixty, strong brow, straight Greek nose
FACE = {'head/head-square': .35, 'head/head-age-incr': .35, 'chin/chin-width-incr': .35, 'chin/chin-bones-incr': .4, 'chin/chin-prominent-incr': .2, 'cheek/*-cheek-bones-incr': .7,
  'nose/nose-greek-incr': .55, 'nose/nose-scale-vert-incr': .15, 'nose/nose-scale-depth-incr': .15, 'nose/nose-width1-incr': .2, 'forehead/forehead-scale-vert-incr': .1,
  'eyebrows/eyebrows-trans-up': .15, 'eyebrows/eyebrows-trans-forward': .6, 'browDownLeft': .38, 'browDownRight': .38, 'eyes/*-eye-scale-incr': .5, 'eyes/*-eye-height2-incr': .35, 'mouthClose': .1, 'mouth/mouth-angles-down': .25}
import os, human
ok = lambda k: all(os.path.exists(human.D + 'targets/' + q + '.target.gz') or os.path.exists(human.FU + q + '.target') for q in ([k.replace('*', 'l'), k.replace('*', 'r')] if '*' in k else [k]))
for k in list(FACE):
    if not ok(k): print('no such control:', k); FACE.pop(k)
people.PEOPLE['zeus'] = dict(age=48, muscle=1., weight=.62, race=dict(caucasian=1.), ideal=1., head=1.0, girth=1.06, shape={**T, **FACE})
muscle.MEN['zeus'] = (2.6, 11., 1., 0., .7); muscle.FLANK['zeus'] = 9.
def form(v, n, h, pad=.0225, belly_=.0165, cap=.015):
    """The sculptor's own forms, as on the Colossus, only heavier: broad round volumes in place of the single strands of the muscle map. v, n: the skin at rest."""
    import numpy as np
    S = muscle.sst; x, y, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]; f = S(.0, .55, n[:, 2]); wear = muscle.skin()[3]; of = lambda *k: sum(wear[:, human.BONES.index(a + s)] for a in k for s in 'LR')
    u = (x - .088) / .082; low = 1.208 + .016 * S(.05, .15, x) + .020 * S(.045, .0, x); pec = S(low - .006, low + .034, y) * S(1.425, 1.270, y) * S(-1.10, -.60, u) * S(1.25, .45, u) * f
    w = .092 + .014 * S(1.02, 1.14, y); c = x / w; col = (S(0., .34, c) * .75 + .25) * S(1.14, .70, c); yy = y - .012 * c ** 2; rows = np.ones(len(v))
    for at, deep in ((1.154, .52), (1.100, .58), (1.046, .50)): rows = rows * (1 - deep * np.exp(-((yy - at) / .0145) ** 2))
    ab = col * rows * S(.90, .985, y) * S(1.214, 1.186, yy) * (.5 + .5 * S(1.00, 1.05, y)) * S(.05, .45, n[:, 2])
    chest = np.clip(S(1.19, 1.215, y) * S(1.46, 1.41, y) * S(.20, .15, x) * f, 0, 1); belly = S(.93, .99, y) * S(1.225, 1.20, y) * S(.105, .080, x) * f; o = h * (1 - .88 * chest) * (1 - .92 * belly); o = muscle.soften(o, 8.)
    J = np.array([.185, 1.375, -.005]); d = np.linalg.norm((np.stack([x, y, z], 1) - J) / [.078, .088, .088], axis=1); out = n[:, 0] * np.sign(v[:, 0]) + .5 * n[:, 1]; delt = np.exp(-d ** 4) * S(-.1, .6, out)
    way = np.array([.68, -.735, .0]); R_ = np.stack([x, y, z], 1) - J; s_ = R_ @ way; off = np.abs(R_[:, 2]); tip = np.clip(s_ / .155, 0, 1); delt = np.maximum(delt, S(-.06, .02, s_) * S(1.0, .55, tip) * np.exp(-(off / (.070 * (1 - .70 * tip) + .006)) ** 4) * S(-.1, .5, out) * .9)   # it narrows to a point half way down the arm; o = o * (1 + .25 * np.clip(of('thigh', 'shin'), 0, 1))
    # the slope from the neck to the shoulder, and the furrow in which shoulder and breast meet
    X = np.stack([x, y, z], 1); g = lambda c, r: np.exp(-(np.linalg.norm((X - c) / r, axis=1)) ** 2); trap = g([.080, 1.452, -.030], [.045, .030, .045]); a, b = np.array([.120, 1.425]), np.array([.170, 1.290]); t = np.clip(((x - a[0]) * (b - a)[0] + (y - a[1]) * (b - a)[1]) / ((b - a) @ (b - a)), 0, 1); cleft = np.exp(-(np.hypot(x - a[0] - t * (b - a)[0], y - a[1] - t * (b - a)[1]) / .010) ** 2) * f * np.sin(np.pi * np.clip(t * .8 + .15, 0, 1))
    o = o + muscle.soften(.012 * trap, 10.) - muscle.soften(.0085 * cleft, 5.)
    return o + muscle.soften(cap * delt, 14.) + muscle.soften(pad * pec, 10.) + muscle.soften(belly_ * ab, 8.)
def melted(v, q, spots, steps=26):
    """Where an arm is lifted the strands crowd together: there they become one round shoulder."""
    import numpy as np; from scipy.sparse import csr_matrix, diags
    m = len(v); e = np.r_[q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 3]], q[:, [3, 0]]]; M = csr_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (m, m)); M.data[:] = 1; M = diags(1 / np.maximum(np.asarray(M.sum(1)).ravel(), 1)) @ M; w = np.zeros(m)
    for c, r, a in spots: w = np.maximum(w, a * np.exp(-(np.linalg.norm(v - c, axis=1) / r) ** 4))
    for k in range(steps): a = v + w[:, None] * .6 * (M @ v - v); v = a - w[:, None] * .605 * (M @ a - a) if k % 2 else a
    return v
if __name__ == '__main__':
    import sys, numpy as np
    o = human.person('zeus'); S, q = human._whole(2); v = S @ (o.v - o.lift); n = human.vnormals(v, q); import muscle as m
    v = v + n * m.height('zeus')[:, None]; np.savez('out/zeus-rest.npz', v=v, q=q)
    m.clay(v, human.vnormals(v, q), q, sys.argv[1], views=(0, 40, 90, 180), size=(450, 900))
