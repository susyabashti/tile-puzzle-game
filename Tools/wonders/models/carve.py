"""What the chisel adds to the god's face and chest: the marks of age and will, as soft forms and not as scratches. Coordinates: the head's own, metres, from the middle between the eyes."""
import numpy as np, human
g = lambda x, s: np.exp(-(x / s) ** 2)
def line(x, y, pts, w):
    """Nearness (0..1) to a polyline, fading at its ends."""
    p = np.array(pts, float); d = np.full(len(x), 9.); e = np.zeros(len(x)); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    for a, b, l0, l1 in zip(p[:-1], p[1:], L[:-1], L[1:]): u = b - a; t = np.clip(((x - a[0]) * u[0] + (y - a[1]) * u[1]) / (u @ u), 0, 1); q = np.hypot(x - a[0] - t * u[0], y - a[1] - t * u[1]); s = q < d; d = np.where(s, q, d); e = np.where(s, (l0 + t * (l1 - l0)) / L[-1], e)
    return g(d, w) * np.clip(np.sin(np.pi * np.clip(e, .04, .96)) * 2.2, 0, 1)
def carve(b, H, v, q):
    e = np.r_[q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 3]], q[:, [3, 0]]]; e = np.r_[e, e[:, ::-1]]; front_ = human.vnormals(v, q)[:, 2] > -.2
    for sx in (1, -1):   # the model's own nipples lie in the fold: smoothed away, and carved anew above it
        d = np.hypot(v[:, 0] - sx * .109, v[:, 1] - .440); w = np.exp(-(d / .019) ** 4) * (front_ & (d < .05) & (v[:, 2] < .30) & (v[:, 2] > .06)); k = e[w[e[:, 0]] > .002]; c = np.bincount(k[:, 0], minlength=len(v)).clip(1)[:, None]
        for it in range(400): m = np.stack([np.bincount(k[:, 0], v[k[:, 1], a], len(v)) for a in range(3)], 1) / c; v = v + (w * .7)[:, None] * np.where(c > 1, m - v, 0)
    n = human.vnormals(v, q); L = H.into(v); ey = (H.eye['l'] + H.eye['r']) / 2; x, y, z = (L - ey).T; ax = np.abs(x); front = np.clip((z + .035) / .02, 0, 1) * (np.abs(y) < .13); h = np.zeros(len(v)); arc = lambda c, a0, a1, rx, ry: [(c[0] + rx * np.sin(t), c[1] + ry * np.cos(t)) for t in np.linspace(a0, a1, 9)]
    h += .0042 * g(ax - .030, .020) * g(y - .020 - .10 * (ax - .03), .0075)                                       # the ridge of the brows, heavy towards the nose
    h += .0026 * g(ax - .0125, .0065) * g(y - .020, .008) - .0026 * line(x, y, [(-.0062, .012), (-.0072, .024), (-.0058, .036)], .0022) - .0022 * line(x, y, [(.0060, .012), (.0068, .024), (.0050, .034)], .0022)   # the frown
    for yy, d in ((.041, .0009), (.0515, .0010), (.061, .0007)): h += d * (-1.1 * line(x, y - .0020 * np.sin(ax * 62) , [(-.046, yy - .003), (-.02, yy), (0, yy - .002), (.02, yy), (.046, yy - .003)], .0019) + .55 * line(x, y - .0020 * np.sin(ax * 62), [(-.046, yy + .0015), (0, yy + .003), (.046, yy + .0015)], .0030))
    h += .0017 * line(ax, y, arc((.031, -.006), 1.9, 4.5, .0185, .0115), .0032) - .0017 * line(ax, y, arc((.031, -.007), 1.9, 4.6, .0215, .0175), .0020)   # bags under the eyes
    h += -.0012 * line(ax, y, arc((.031, .002), -1.2, 1.25, .0175, .0095), .0015)                                         # the crease above the lid
    for a in (.32, -.05, -.42): h += -.0012 * line(ax, y, [(.0520, -.001 + a * .004), (.0600, -.001 + a * .013), (.0670, -.003 + a * .022)], .0015)   # crow's feet
    h += .0040 * g(np.hypot((ax - .046) / 1.25, y + .030), .0125) - .0028 * g(np.hypot(ax - .052, (y + .050) / 1.3), .010)     # cheekbone, and the hollow under it
    h += -.0024 * line(ax, y, [(.0185, -.030), (.027, -.042), (.034, -.056)], .0026) + .0014 * line(ax, y, [(.026, -.030), (.035, -.042), (.041, -.056)], .0042)                                                 # from the nostril down
    h += .0012 * g(ax - .0, .0042) * g(y + .012, .020)                                                                   # the straight back of the nose
    o = v + n * (h * front)[:, None]
    # chest and belly: nipple, navel
    w = (b.S2 @ b.W0[:, [human.BONES.index(k) for k in ('hips', 'spine', 'chest')]]).sum(1) > .6; f = (n[:, 2] > .2) & w
    for px, py in ((-.128, .478),): d = np.hypot(v[:, 0] - px, v[:, 1] - py); o += n * ((.0016 * np.clip((.0135 - d) / .003, 0, 1) + .0042 * g(d, .0046) - .0012 * g(d - .0145, .0022)) * f)[:, None]
    return o
