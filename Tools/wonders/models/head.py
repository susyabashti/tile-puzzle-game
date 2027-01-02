import os, sys, numpy as np, pose, human, locks, zeus_body; from seated import SIT, FIST, GRIP
b = zeus_body.Zeus(dict(l=FIST, r=GRIP)); v = b.pose(SIT); k = np.load('out/sash.npz'); H = locks.Head(b, v, (k['v'], human.vnormals(k['v'], k['q']))); import carve; v = carve.carve(b, H, v, b.q2); H = locks.Head(b, v, (k['v'], human.vnormals(k['v'], k['q'])))
def under(v):   # wherever the body would show through the cloth over his shoulder, it steps back behind it
    from scipy.spatial import cKDTree
    P = k['v'].reshape(260, 150, 3); N = human.vnormals(k['v'], k['q']).reshape(P.shape); n = human.vnormals(v, b.q2); W = b.S2 @ b.W0; arm = W[:, [human.BONES.index(x) for x in ('armL', 'foreL', 'handL')]].sum(1); d, i = cKDTree(k['v']).query(v); s_, t_ = i % 150, i // 150; c = N.reshape(-1, 3)[i]; c = c * np.sign((c * n).sum(1))[:, None]; out = ((v - k['v'][i]) * c).sum(1)
    on = (d < .035) & (arm < .5) & (s_ > 1) & (s_ < 148) & (t_ > 1) & (t_ < 258) & (out > -.007); print('behind the cloth:', on.sum(), 'points, at most', (out[on] + .007).max().round(3)); v = v.copy(); v[on] -= c[on] * ((out[on] + .007) * np.clip((s_[on] - 75) / 25, 0, 1))[:, None]; return v
v = under(v)
p = locks.build(H); w, wf, stem = locks.wreath(H); print({a: len(x[0]) for a, x in p.items()})
np.savez(os.environ.get('HEAD', 'out/head.npz'), wreath=w, wreathf=wf, stem=np.array(stem), **{f'{a}_{n}': x for a, t in p.items() for n, x in zip('vfc', t)}, eyes=np.array([H.out(H.eye[s]) for s in 'lr']), look=b.G['head'], big=b.big['head']); np.savez('out/body.npz', v=v, q=b.q2)
