// Meshes: plain lists of places, normals, colours and finishes, and the ways to make them.
import { MeshoptSimplifier as MS } from 'meshoptimizer';
import { abs, add, clamp, cos, cross, euler, hypot, max, min, mix, PI, sin, sub, TAU, unit } from './math.mjs';
await MS.ready;

export class Shape {
  constructor() { this.p = []; this.n = []; this.c = []; this.f = []; this.i = []; }
  get count() { return this.p.length / 3; }
  /// `paint` is a colour or a function of the place (in the part's own space) and its normal; it may return [r, g, b, rough, metal].
  add(g, { at = [0, 0, 0], turn = [0, 0, 0], size = 1 } = {}, paint = [1, 1, 1], rough = .8, metal = 0) {
    const s = Array.isArray(size) ? size : [size, size, size], [X, Y, Z] = euler(...turn), first = this.count, flip = s[0] * s[1] * s[2] < 0;
    for (let k = 0; k < g.p.length; k += 3) {
      const q = [g.p[k], g.p[k + 1], g.p[k + 2]], m = [g.n[k], g.n[k + 1], g.n[k + 2]], v = [q[0] * s[0], q[1] * s[1], q[2] * s[2]], w = unit([m[0] / s[0], m[1] / s[1], m[2] / s[2]]);
      this.p.push(at[0] + X[0] * v[0] + Y[0] * v[1] + Z[0] * v[2], at[1] + X[1] * v[0] + Y[1] * v[1] + Z[1] * v[2], at[2] + X[2] * v[0] + Y[2] * v[1] + Z[2] * v[2]);
      this.n.push(X[0] * w[0] + Y[0] * w[1] + Z[0] * w[2], X[1] * w[0] + Y[1] * w[1] + Z[1] * w[2], X[2] * w[0] + Y[2] * w[1] + Z[2] * w[2]);
      const c = g.c && paint === null ? [g.c[k], g.c[k + 1], g.c[k + 2], g.f[k / 3 * 2], g.f[k / 3 * 2 + 1]] : typeof paint === 'function' ? paint(q, m) : paint;
      this.c.push(c[0], c[1], c[2]); this.f.push(c[3] ?? rough, c[4] ?? metal);
    }
    for (let k = 0; k < g.i.length; k += 3) this.i.push(first + g.i[k], first + g.i[k + (flip ? 2 : 1)], first + g.i[k + (flip ? 1 : 2)]);
    return this;
  }
}

const G = () => ({ p: [], n: [], i: [] });
/// A grid over a surface given by u and v in 0...1, with normals from its neighbours. `round`: the first and last column are the same line.
export function sheet(nu, nv, at, round = false) {
  const g = G(), w = nu + 1, P = [];
  for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) { const q = at(i / nu, j / nv); P.push(q); g.p.push(...q); }
  for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) {
    const l = round && i === 0 ? nu - 1 : max(i - 1, 0), r = round && i === nu ? 1 : min(i + 1, nu), a = sub(P[j * w + r], P[j * w + l]);
    let b = sub(P[min(j + 1, nv) * w + i], P[max(j - 1, 0) * w + i]), n = cross(a, b);
    if (hypot(...n) < 1e-9) n = cross(sub(P[(j ? j - 1 : 1) * w + r], P[(j ? j - 1 : 1) * w + l]), b);
    g.n.push(...unit(n));
  }
  for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const a = j * w + i; g.i.push(a, a + 1, a + w, a + 1, a + w + 1, a + w); }
  return g;
}
/// Turned on a wheel: the outline goes from the foot up as [radius, height]; `wave(a, y)` scales the radius.
export function lathe(outline, sides = 32, wave = null) {
  const at = (u, j) => { const a = u * TAU, [r, y] = outline[j], k = wave ? wave(a, y, r) : 1; return [cos(a) * r * k, y, -sin(a) * r * k]; };
  return sheet(sides, outline.length - 1, (u, v) => at(u, Math.round(v * (outline.length - 1))), true);
}
/// Sharp corners in an outline: a corner is a point that is given twice with a hair between, so that light breaks on it.
export const crisp = l => { const o = []; l.forEach((q, i) => { const a = l[i - 1], b = l[i + 1]; if (!a || !b || q[2] === 0) return o.push([q[0], q[1]]); const e = .004, s = (c) => { const d = hypot(c[0] - q[0], c[1] - q[1]) || 1, k = min(e / d, .3); return [q[0] + (c[0] - q[0]) * k, q[1] + (c[1] - q[1]) * k]; }; o.push(s(a), s(b)); }); return o; };
/// A box with softly worn edges of a true width, standing on y = 0 when `foot`.
export function box(w = 1, h = 1, d = 1, r = .02, foot = false) {
  const g = G(), half = [w / 2, h / 2, d / 2], R = half.map(q => min(r, q * .9));
  for (let axis = 0; axis < 3; axis++) for (const s of [-1, 1]) {
    const u = (axis + 1) % 3, v = (axis + 2) % 3, first = g.p.length / 3, steps = q => [-half[q], -half[q] + R[q] * .7, -half[q] + R[q], half[q] - R[q], half[q] - R[q] * .7, half[q]], A = steps(u), B = steps(v);
    for (const a of A) for (const b of B) {
      const p = [0, 0, 0]; p[axis] = half[axis] * s; p[u] = a; p[v] = b;
      const c = p.map((q, k) => clamp(q, -half[k] + R[k], half[k] - R[k])), e = unit(p.map((q, k) => (q - c[k]) / R[k])), o = c.map((q, k) => q + e[k] * R[k]);
      g.p.push(o[0], o[1] + (foot ? half[1] : 0), o[2]); g.n.push(...e);
    }
    for (let i = 0; i < 5; i++) for (let j = 0; j < 5; j++) { const q = first + i * 6 + j; g.i.push(...(s > 0 ? [q, q + 6, q + 7, q, q + 7, q + 1] : [q, q + 7, q + 6, q, q + 1, q + 7])); }
  }
  return g;
}
/// A flat outline (counter-clockwise, [x, y]) pushed back by `d` along z, its front at z = 0. Works for shapes that can be fanned from `from`.
export function plate(ring, d, { r = 0, from = null } = {}) {
  const g = G(), n = ring.length, c = from || ring.reduce((a, q) => [a[0] + q[0] / n, a[1] + q[1] / n], [0, 0]);
  const flat = (z, s) => { const f = g.p.length / 3; g.p.push(c[0], c[1], z); g.n.push(0, 0, s); for (const q of ring) { g.p.push(q[0], q[1], z); g.n.push(0, 0, s); } for (let i = 0; i < n; i++) { const a = f + 1 + i, b = f + 1 + (i + 1) % n; g.i.push(f, ...(s > 0 ? [a, b] : [b, a])); } };
  flat(0, 1); flat(-d, -1);
  for (let i = 0; i < n; i++) { const a = ring[i], b = ring[(i + 1) % n], m = unit([b[1] - a[1], a[0] - b[0], 0]), f = g.p.length / 3; for (const [q, z] of [[a, 0], [b, 0], [a, -d], [b, -d]]) { g.p.push(q[0], q[1], z); g.n.push(...m); } g.i.push(f, f + 2, f + 1, f + 1, f + 2, f + 3); }
  return g;
}
/// Four-sided strips between two outlines of the same number of points: used for arches and frames. `a` outer, `b` inner, front at z = 0.
export function ribbon(a, b, d) {
  const g = G(), n = a.length, quad = (P, m) => { const f = g.p.length / 3; for (const q of P) { g.p.push(...q); g.n.push(...m); } g.i.push(f, f + 1, f + 2, f, f + 2, f + 3); };
  for (let i = 0; i < n - 1; i++) {
    const A = a[i], B = a[i + 1], C = b[i + 1], D = b[i], z = q => [...q, 0], y = q => [...q, -d], nrm = (P, Q, s) => scaleN([Q[1] - P[1], P[0] - Q[0], 0], s);
    const ccw = (B[0] - A[0]) * (D[1] - A[1]) - (B[1] - A[1]) * (D[0] - A[0]) > 0;
    quad(ccw ? [z(A), z(B), z(C), z(D)] : [z(D), z(C), z(B), z(A)], [0, 0, 1]); quad(ccw ? [y(D), y(C), y(B), y(A)] : [y(A), y(B), y(C), y(D)], [0, 0, -1]);
    const m = nrm(A, B, ccw ? 1 : -1), k = nrm(C, D, ccw ? 1 : -1);
    quad(ccw ? [z(B), z(A), y(A), y(B)] : [z(A), z(B), y(B), y(A)], m); quad(ccw ? [z(D), z(C), y(C), y(D)] : [z(C), z(D), y(D), y(C)], k);
  }
  return g;
}
const scaleN = (v, s) => unit([v[0] * s, v[1] * s, v[2] * s]);
export const rod = (r1, r2, h, sides = 12) => lathe(crisp([[0, 0, 0], [r1, 0], [r2, h], [0, h, 0]]), sides);
/// A rod from one point to another.
export function bar(a, b, r1, r2 = r1, sides = 10) {
  const d = sub(b, a), h = hypot(...d), y = unit(d), x = unit(cross(abs(y[1]) > .95 ? [1, 0, 0] : [0, 1, 0], y)), z = cross(x, y), g = rod(r1, r2, h, sides), o = G();
  for (let k = 0; k < g.p.length; k += 3) for (const [s, t, q] of [[g.p, o.p, a], [g.n, o.n, [0, 0, 0]]]) t.push(q[0] + x[0] * s[k] + y[0] * s[k + 1] + z[0] * s[k + 2], q[1] + x[1] * s[k] + y[1] * s[k + 1] + z[1] * s[k + 2], q[2] + x[2] * s[k] + y[2] * s[k + 1] + z[2] * s[k + 2]);
  o.i = g.i; return o;
}
export const globe = (nu = 24, nv = 16) => sheet(nu, nv, (u, v) => { const a = u * TAU, e = (v - .5) * PI; return [cos(a) * cos(e), sin(e), -sin(a) * cos(e)]; }, true);
export const ring = (R, r, nu = 32, nv = 10, arc = TAU) => sheet(nu, nv, (u, v) => { const a = u * arc, b = v * TAU; return [cos(a) * (R + r * cos(b)), sin(a) * (R + r * cos(b)), r * sin(b)]; });
/// Every triangle on its own, for things with flat faces.
export function facets(g) { const o = G(); for (let k = 0; k < g.i.length; k += 3) { const q = [0, 1, 2].map(j => g.p.slice(g.i[k + j] * 3, g.i[k + j] * 3 + 3)), n = cross(sub(q[1], q[0]), sub(q[2], q[0])); if (hypot(...n) < 1e-10) continue; const m = unit(n); for (const v of q) { o.i.push(o.p.length / 3); o.p.push(...v); o.n.push(...m); } } return o; }

// ---------- from distance fields: surface nets on a sparse grid ----------
export function carve(f, lo, hi, h, target = 0, e = h * .5) {
  const nx = Math.ceil((hi[0] - lo[0]) / h) + 1, ny = Math.ceil((hi[1] - lo[1]) / h) + 1, nz = Math.ceil((hi[2] - lo[2]) / h) + 1, V = new Float32Array(nx * ny * nz).fill(1), B = 6, id = (i, j, k) => (k * ny + j) * nx + i;
  for (let k = 0; k < nz; k += B) for (let j = 0; j < ny; j += B) for (let i = 0; i < nx; i += B) {
    const c = f(lo[0] + (i + B / 2) * h, lo[1] + (j + B / 2) * h, lo[2] + (k + B / 2) * h), all = abs(c) > B * h * 1.5;
    if (all && c > 0) continue;
    for (let q = k; q < min(nz, k + B); q++) for (let b = j; b < min(ny, j + B); b++) for (let a = i; a < min(nx, i + B); a++) V[id(a, b, q)] = all ? -1 : f(lo[0] + a * h, lo[1] + b * h, lo[2] + q * h);
  }
  const P = [], I = [], cell = new Int32Array(nx * ny * nz).fill(-1);
  for (let k = 0; k < nz - 1; k++) for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) {
    let m = 0; const v = []; for (let q = 0; q < 8; q++) { const s = V[id(i + (q & 1), j + (q >> 1 & 1), k + (q >> 2))]; v.push(s); if (s < 0) m++; }
    if (!m || m === 8) continue; let sx = 0, sy = 0, sz = 0, n = 0;
    for (let a = 0; a < 8; a++) for (const b of [1, 2, 4]) { const c = a | b; if (c === a) continue; if ((v[a] < 0) !== (v[c] < 0)) { const t = v[a] / (v[a] - v[c]); sx += (a & 1) + (b === 1 ? t : 0); sy += (a >> 1 & 1) + (b === 2 ? t : 0); sz += (a >> 2) + (b === 4 ? t : 0); n++; } }
    cell[id(i, j, k)] = P.length / 3; P.push(lo[0] + (i + sx / n) * h, lo[1] + (j + sy / n) * h, lo[2] + (k + sz / n) * h);
  }
  const quad = (a, b, c, d, fl) => { if (min(a, b, c, d) < 0) return; fl ? I.push(a, b, c, a, c, d) : I.push(a, c, b, a, d, c); };
  for (let k = 1; k < nz - 1; k++) for (let j = 1; j < ny - 1; j++) for (let i = 1; i < nx - 1; i++) {
    const s = V[id(i, j, k)] < 0;
    if (s !== V[id(i + 1, j, k)] < 0) quad(cell[id(i, j - 1, k - 1)], cell[id(i, j, k - 1)], cell[id(i, j, k)], cell[id(i, j - 1, k)], s);
    if (s !== V[id(i, j + 1, k)] < 0) quad(cell[id(i - 1, j, k - 1)], cell[id(i - 1, j, k)], cell[id(i, j, k)], cell[id(i, j, k - 1)], s);
    if (s !== V[id(i, j, k + 1)] < 0) quad(cell[id(i - 1, j - 1, k)], cell[id(i, j - 1, k)], cell[id(i, j, k)], cell[id(i - 1, j, k)], s);
  }
  const grad = (x, y, z, q) => [f(x + q, y, z) - f(x - q, y, z), f(x, y + q, z) - f(x, y - q, z), f(x, y, z + q) - f(x, y, z - q)];
  for (let r = 0; r < 2; r++) for (let i = 0; i < P.length; i += 3) { const d = f(P[i], P[i + 1], P[i + 2]), g = grad(P[i], P[i + 1], P[i + 2], h * .3), l = hypot(...g) || 1, s = clamp(d, -h * .5, h * .5) * .8; for (let q = 0; q < 3; q++) P[i + q] -= g[q] / l * s; }
  let m = { P: new Float32Array(P), I: new Uint32Array(I) }; const before = I.length / 3;
  if (target && before > target) m = slim(m, target);
  const g = { p: [...m.P], n: [], i: [...m.I] }; for (let i = 0; i < g.p.length; i += 3) g.n.push(...unit(grad(g.p[i], g.p[i + 1], g.p[i + 2], e)));
  g.note = `${before} -> ${g.i.length / 3} triangles`; return g;
}
export function slim(m, target, err = .02) {
  const [I] = MS.simplify(m.I, m.P, 3, target * 3, err, ['LockBorder']), map = new Map(), P = [], o = new Uint32Array(I.length);
  I.forEach((v, i) => { let n = map.get(v); if (n === undefined) { map.set(v, n = P.length / 3); P.push(m.P[v * 3], m.P[v * 3 + 1], m.P[v * 3 + 2]); } o[i] = n; });
  return { P: new Float32Array(P), I: o };
}
