"""Plainer bodies for people who are small on the screen: fewer triangles over the points that People.pack already has, so shapes and paint fit.

python3 plainer.py People.pack PeoplePlain.idx [share]     needs numpy and meshoptimizer

The file: "PLAIN001", then for each person where their corners begin and how many there are (uint32 each), then all corners (uint16, counted from the
person's first point, as in the pack)."""
import ctypes, json, struct, sys
import numpy as np
from meshoptimizer._loader import lib

F, U, B, N = ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_uint), ctypes.POINTER(ctypes.c_ubyte), ctypes.c_size_t
_simplify = lib.meshopt_simplifyWithAttributes
_simplify.argtypes, _simplify.restype = [U, U, N, F, N, N, F, N, F, N, B, N, ctypes.c_float, ctypes.c_uint, F], N
_order = lib.meshopt_optimizeVertexCache
_order.argtypes, _order.restype = [U, U, N, N], None
METRES = 4
VERTEX = np.dtype([('p', '<i2', 3), ('part', 'u1'), ('section', 'u1'), ('n', 'i1', 3), ('occ', 'i1'), ('j', 'u1', 4), ('w', 'u1', 4), ('uv', '<u2', 2), ('b', 'u1', 4)])


def to(a, t): return a.ctypes.data_as(t)


def simplify(f, v, carry, count, most, lock):
    """f with about `count` triangles; carry = [(values for each point, metres that a step of 1 is worth)]. `most`: how many metres anything may move; `lock`: points that stay. Both sides of a seam move together."""
    f, v = np.ascontiguousarray(f, np.uint32), np.ascontiguousarray(v, np.float32)
    if len(f) <= count: return f, 0.
    a = np.ascontiguousarray(np.concatenate([x for x, _ in carry], 1), np.float32)
    w = np.concatenate([np.full(x.shape[1], k, np.float32) for x, k in carry])
    out, e = np.zeros(f.size, np.uint32), np.zeros(1, np.float32)
    k = _simplify(to(out, U), to(f, U), f.size, to(v, F), len(v), 12, to(a, F), a.shape[1] * 4, to(w, F), len(w), to(lock, B), int(count) * 3, most, METRES, to(e, F))
    return out[:k].reshape(-1, 3), float(e[0])


def ordered(f):
    out = np.zeros(f.size, np.uint32)
    f = np.ascontiguousarray(f, np.uint32)
    _order(to(out, U), to(f, U), f.size, int(f.max()) + 1)
    return out


def main(pack, target, share):
    d = open(pack, 'rb').read()
    n = struct.unpack_from('<I', d, 8)[0]
    c, start = json.loads(d[16:16 + n]), 16 + n
    b = c['blocks']
    V = np.frombuffer(d, VERTEX, b['vertices']['count'], start + b['vertices']['at'])
    I = np.frombuffer(d, '<u2', b['indices']['count'], start + b['indices']['at'])
    places, corners, at = [], [], 0
    for i, p in enumerate(c['people']):
        v = V[p['vertices'][0]:sum(p['vertices'])]
        first, count = p['levels'][2]
        f = I[first:first + count].reshape(-1, 3).astype(int)
        place = v['p'] / 16000.
        strand, level = v['b'][:, 0] / 120 * 2 * np.pi, v['b'][:, 1] / 80
        sways = np.where((v['part'] == 5) & (v['b'][:, 2] > 0), v['b'][:, 2] / 255, 0)[:, None]
        hangs = np.c_[np.cos(4 * strand), np.sin(4 * strand), np.cos(np.pi * level), np.sin(np.pi * level)] * sways  # cloth keeps points to bend at
        carry = [(v['n'] / 127, .006), (v['occ'][:, None] / 127, .01), (hangs, .006)]
        part, out, says = v['part'][f[:, 0]], [f[np.isin(v['part'][f[:, 0]], (0, 2, 3, 4))]], []  # faces stay: without their small triangles eyes close and mouths gape
        # and so does the edge where they meet the neck, on both sides of it
        _, spot = np.unique(v['p'], axis=0, return_inverse=True)
        lock = np.ascontiguousarray(np.isin(spot.ravel(), spot.ravel()[out[0]]), np.uint8)
        for name, on in (('body', part == 1), ('clothes', part == 5)):
            g, e = simplify(f[on], place, carry, on.sum() * share, .014, lock) if on.any() else (f[on], 0.)
            out.append(g)
            says.append(f'{name} {on.sum()} to {len(g)} ({e * 1000:.1f} mm)')
        # a man of 120 pixels shows 14 mm as one pixel
        g = ordered(np.concatenate(out))
        print(i, p.get('name', ''), count // 3, 'to', g.size // 3, 'head', len(out[0]), *says)
        places += [at, g.size]
        corners.append(g.astype('<u2'))
        at += g.size
    open(target, 'wb').write(b'PLAIN001' + np.array(places, '<u4').tobytes() + np.concatenate(corners).tobytes())
    print(at // 3, 'triangles')


main(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else .4)
