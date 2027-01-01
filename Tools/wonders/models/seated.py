import sys, numpy as np, human, pose, muscle; from pose import rx, ry, rz, A
FIST = {0: (18, 33, 23), 1: (0, 4, 8), 2: (72, 92, 50), 3: (74, 94, 50), 4: (76, 94, 50), 5: (78, 92, 48)}
GRIP = {0: (18, 33, 23), 1: (0, -6, -4), 2: (45, 55, 35), 3: (47, 55, 35), 4: (49, 55, 35), 5: (51, 55, 35)}   # his right hand, open enough for the bar of the thunderbolt
SIT = dict(drop=(.014, .030, .004), hips=rx(-7), spine=rx(5), chest=rx(3) @ ry(-4), neck=rx(4) @ ry(-3), head=rx(5) @ ry(-5),
  armR=((-.68, -.69, .25), 0), foreR=((-.42, .38, .82), 0), gripR=(-.28, .95, .04),          # his right arm: raised, with the lightning
  armL=((.60, -.74, .34), 0), foreL=((.34, .52, .78), 0), gripL=(.0, 1., -.04), size=dict(head=1.12, handL=1.14, handR=1.14, footL=1.16, footR=1.16), wide=dict(arm=1.18, fore=1.20, shin=1.0),           # his left hand rests on the sceptre
  thighL=((.26, -.018, 1.), 0), shinL=((.06, -1., .07), 0), thighR=((-.34, -.02, 1.), 0), shinR=((-.05, -1., -.14), 0), footL=rx(0), footR=rx(0))
if __name__ == '__main__':
    b = __import__('zeus_body').Zeus(dict(l=FIST, r=GRIP)); v = b.pose(SIT); np.savez('out/zeus-sit.npz', v=v, q=b.q2); print(b.handle('L'), b.handle('R')); print({k: np.round(p, 3).tolist() for k, p in b.P.items()})
    muscle.clay(v, human.vnormals(v, b.q2), b.q2, sys.argv[1], views=(0, -40, 40, 90), size=(500, 620), box=(1.35, .33))
