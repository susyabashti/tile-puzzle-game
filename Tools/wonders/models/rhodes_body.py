"""Helios, the Colossus: a young athlete, leaner than Zeus, beardless, in a strong contrapposto; his right hand lifts the torch, his left holds the bow.
python3 rhodes_body.py OUT.png [VIEW..]   the bare form in clay"""
import sys, os, numpy as np, people, muscle, human
NAME = 'helios'; T = {
  'torso/torso-vshape-incr': .55, 'torso/torso-muscle-pectoral-incr': .75, 'torso/torso-muscle-dorsi-incr': .55, 'torso/measure-shoulder-dist-incr': .55, 'torso/measure-bust-circ-incr': .15, 'torso/torso-scale-depth-incr': .12,
  'arms/*-upperarm-muscle-incr': .75, 'arms/*-upperarm-shoulder-muscle-incr': .85, 'arms/*-lowerarm-muscle-incr': .75, 'arms/*-upperarm-scale-horiz-incr': .25, 'arms/*-upperarm-scale-depth-incr': .25, 'arms/*-lowerarm-scale-horiz-incr': .2, 'arms/*-lowerarm-scale-depth-incr': .2,
  'neck/neck-scale-horiz-incr': .75, 'neck/neck-scale-depth-incr': .5, 'neck/neck-back-scale-depth-incr': .5, 'neck/neck-scale-vert-decr': .15, 'stomach/stomach-tone-incr': 1., 'torso/measure-waist-circ-incr': .12,
  'legs/*-upperleg-muscle-incr': .75, 'legs/*-lowerleg-muscle-incr': .85, 'legs/upperlegs-height-incr': .15, 'legs/lowerlegs-height-incr': .15}
FACE = {  # a calm young god: straight Greek nose, full lips, clean jaw, large eyes
  'head/head-oval': .30, 'head/head-age-decr': .15, 'head/head-fat-decr': .10, 'chin/chin-bones-incr': .45, 'chin/chin-prominent-incr': .30, 'chin/chin-width-incr': .10, 'chin/chin-height-incr': .05, 'cheek/*-cheek-bones-incr': .55, 'cheek/*-cheek-volume-decr': .25,
  'nose/nose-greek-incr': .75, 'nose/nose-hump-decr': .25, 'nose/nose-scale-horiz-decr': .25, 'nose/nose-width2-decr': .15, 'nose/nose-point-width-decr': .25, 'nose/nose-scale-vert-incr': .08, 'eyebrows/eyebrows-trans-forward': .45, 'eyebrows/eyebrows-trans-down': .15, 'browDownLeft': .16, 'browDownRight': .16,
  'eyes/*-eye-scale-incr': .45, 'eyes/*-eye-height2-incr': .25, 'mouthClose': .1, 'mouth/mouth-cupidsbow-incr': .4, 'mouth/mouth-lowerlip-volume-incr': .25, 'mouth/mouth-upperlip-volume-incr': .15, 'mouth/mouth-scale-horiz-decr': .15, 'mouth/mouth-angles-up': .06}
ok = lambda k: all(os.path.exists(human.D + 'targets/' + q + '.target.gz') or os.path.exists(human.FU + q + '.target') for q in ([k.replace('*', 'l'), k.replace('*', 'r')] if '*' in k else [k]))
for D_ in (T, FACE):
    for k in list(D_):
        if not ok(k): print('no such control:', k); D_.pop(k)
people.PEOPLE[NAME] = dict(age=25, muscle=1., weight=.46, race=dict(caucasian=1.), ideal=1., head=.96, girth=1.02, shape={**T, **FACE})
muscle.MEN[NAME] = (2.6, 11., 1., 0., .7); muscle.FLANK[NAME] = 9.
import pose; from pose import rx, ry, rz
GRIP = {0: (18, 30, 20), 1: (34, 40, 36), 2: (62, 82, 46), 3: (64, 84, 46), 4: (66, 86, 46), 5: (70, 86, 46)}
BOW = {0: (18, 30, 20), 1: (30, 34, 40), 2: (72, 92, 50), 3: (74, 94, 50), 4: (76, 94, 50), 5: (78, 92, 48)}
STANCE = dict(  # weight on his left leg, the hip out over it; the right side stretched up to the torch
  hips=rz(8) @ ry(-8), spine=rz(-6) @ ry(3), chest=rz(-9) @ ry(8) @ rx(-3), neck=rz(3) @ ry(-8) @ rx(4), head=rz(3) @ ry(-12) @ rx(4),
  armR=((-.84, .50, .20), 0), foreR=((-.26, .95, .14), 0), gripR=(-.05, 1., .10),
  armL=((.66, -.74, -.02), 0), foreL=((.44, -.52, .74), 0), gripL=(.16, .98, -.06),
  thighL=((.06, -1., .03), 0), shinL=((.035, -1., -.05), 0), footL=ry(14), thighR=((-.27, -.93, .26), 0), shinR=((-.16, -1., -.22), 0), footR=ry(-26) @ rx(3),
  size=dict(head=1.06, handL=1.10, handR=1.10), wide=dict(arm=1.20, fore=1.14, shin=1.10, thigh=1.10))
def form(v, n, h):
    """His own sculpture on the average skin: broad round volumes instead of strands. v, n: the skin at rest; h: the muscle map's height."""
    S = muscle.sst; x, y, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]; f = S(.0, .55, n[:, 2]); wear = muscle.skin()[3]; arm = sum(wear[:, human.BONES.index('arm' + s)] for s in 'LR')
    # the breast: one broad pad each side, full below, running out softly to the collarbone and the arm
    u = (x - .088) / .080; low = 1.212 + .016 * S(.05, .15, x) + .020 * S(.045, .0, x); pec = S(low - .006, low + .030, y) * S(1.415, 1.275, y) * S(-1.12, -.66, u) * S(1.20, .45, u) * f
    # the belly: three rows of pillows and the long lower pair, wide and soft
    w = .082 + .014 * S(1.02, 1.14, y); c = x / w; col = S(0., .34, c) * .8 + .2; col = col * S(1.12, .74, c); yy = y - .012 * c ** 2; rows = np.ones(len(v))
    for at, deep in ((1.156, .62), (1.100, .70), (1.046, .62)): rows = rows * (1 - deep * np.exp(-((yy - at) /   .0135) ** 2))
    ab = col * rows * S(.90, .985, y) * S(1.214, 1.186, yy) * (.5 + .5 * S(1.00, 1.05, y)) * S(.05, .45, n[:, 2])
    chest = np.clip(S(1.19, 1.215, y) * S(1.44, 1.40, y) * S(.19, .15, x) * f, 0, 1); belly = S(.93, .99, y) * S(1.225, 1.20, y) * S(.100, .080, x) * f
    o = h * (1 - .80 * chest) * (1 - .9 * belly); o = muscle.soften(o, 7.); leg = sum(wear[:, human.BONES.index(k + s)] for s in 'LR' for k in ('thigh', 'shin')); J = np.array([.185, 1.375, -.005]); d = np.linalg.norm((np.stack([x, y, z], 1) - J) / [.075, .085, .085], axis=1); delt = np.exp(-d ** 4) * S(-.1, .6, n[:, 0] * np.sign(v[:, 0]) + .5 * n[:, 1])
    o = o * (1 + .35 * np.clip(leg, 0, 1)); return o + muscle.soften(.012 * delt, 14.) + muscle.soften(.0185 * pec, 9.) + muscle.soften(.0120 * ab, 7.)
class Helios(pose.Body):
    def __init__(o):
        super().__init__(NAME, dict(l=BOW, r=GRIP)); v, n = muscle.skin()[:2]; h = muscle.height(NAME); o.h = form(v, n, h + .25 * (h - muscle.soften(h, 26.)))
    def pose(o, how, k=1., flex=None, fine=True):
        v = super().pose(how, k, flex, fine)
        if not fine: return v
        # where the arm is lifted the strands crowd together: melt them into one round shoulder
        from scipy.sparse import csr_matrix, diags
        q = o.q2; m = len(v); e = np.r_[q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 3]], q[:, [3, 0]]]; M = csr_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (m, m)); M.data[:] = 1; M = diags(1 / np.maximum(np.asarray(M.sum(1)).ravel(), 1)) @ M; w = np.zeros(m)
        for c, r, a in ((o.P['armR'] + [0, .02, 0], .125, 1.), (o.P['armR'] + [.06, -.03, 0], .11, .8), (o.P['armL'], .09, .5)): w = np.maximum(w, a * np.exp(-(np.linalg.norm(v - c, axis=1) / r) ** 4))
        for _ in range(26): a = v + w[:, None] * .6 * (M @ v - v); v = a - w[:, None] * .605 * (M @ a - a) if _ % 2 else a
        return v
def body(): return Helios()
if __name__ == '__main__':
    b = body(); v = b.pose(STANCE); q = b.q2; np.savez('out/rhodes-body.npz', v=v, q=q); n = human.vnormals(v, q); print('low', v[:, 1].min(), 'high', v[:, 1].max(), 'feet', b.P['footL'], b.P['footR'], 'shoulder', b.P['armR'], 'hand', b.P['handR'], b.P['handL'])
    a = [int(x) for x in sys.argv[2:]] or [-10, 35, -50, 180]; lo = v[:, 1].min(); muscle.clay(v, n, q, sys.argv[1], views=a, size=(460, 820), box=(1.30, lo + 1.10))
    hd = b.P['head']; muscle.clay(v - hd, n, q, sys.argv[1].replace('.png', '-face.png'), views=(-15, 20, -60), size=(440, 520), box=(.36, .07))
