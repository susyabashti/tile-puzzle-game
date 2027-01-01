"""Zeus' body in a pose, with the forms of zeus.form. python3 zeus_body.py OUT.png"""
import sys, numpy as np, human, pose, muscle, zeus, grasp
BAR = dict(L=.0160, R=.0180)   # the sceptre and the thunderbolt, in his own measure at rest
class Zeus(pose.Body):
    def __init__(o, hands=None, log=False):
        """The hands are not bent by fixed angles: each takes hold of its own bar (grasp.py). hands: kept for the older calls, unused."""
        super().__init__('zeus', None); v = o.v0; o.bar = {}
        for s in 'lr': v = grasp.heavier(v, s)
        for s in 'lr': v, o.bar[s.upper()] = grasp.hold(v, s, BAR[s.upper()], log=log)
        o.v0 = v; o.J = pose.joints(v)
        v, n = muscle.skin()[:2]; h = muscle.height('zeus'); wear = muscle.skin()[3]; arm = np.clip(sum(wear[:, human.BONES.index(a + s)] for a in ('arm', 'fore') for s in 'LR'), 0, 1); o.h = zeus.form(v, n, h + (.15 + .9 * arm) * (h - muscle.soften(h, 26.)))
    def hold(o, s): return o.bar[s]
    def pose(o, how, k=1., flex=None, fine=True):
        G = pose.frames(o.J, dict(how, **{'_hand' + s: o.hold(s)[1:] for s in 'LR'}))[0]   # both soles lie flat, the toes turned out a little
        how = dict(how, **{'foot' + s: G['shin' + s].T @ pose.ry(t) for s, t in (('L', 9), ('R', -9))}); v = super().pose(how, k, flex, fine)
        if not fine: return v
        spots = [(o.P['arm' + s] + .42 * (o.P['fore' + s] - o.P['arm' + s]), .075, .25) for s in 'LR']
        return zeus.melted(v, o.q2, spots + [(o.P['arm' + s] + np.array([x * (1 if s == 'L' else -1), y, 0]), r, a) for s in 'LR' for x, y, r, a in ((0, .02, .120, 1.), (-.06, -.03, .11, .8))])
if __name__ == '__main__':
    from seated import SIT, FIST, GRIP
    b = Zeus(dict(l=FIST, r=GRIP)); v = b.pose(SIT); np.savez('out/zeus-sit.npz', v=v, q=b.q2); muscle.clay(v, human.vnormals(v, b.q2), b.q2, sys.argv[1], views=(0, -38, 35), size=(700, 760), box=(1.05, .48))
