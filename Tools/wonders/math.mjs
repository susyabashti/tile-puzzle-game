// Numbers, vectors and distance fields.
export const { sqrt, abs, min, max, hypot, sin, cos, PI, exp, atan2, floor, round, sign, pow } = Math;
export const TAU = 2 * PI;
export const clamp = (x, a = 0, b = 1) => min(b, max(a, x)), mix = (a, b, t) => a + (b - a) * t;
export const ss = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
export const mix3 = (a, b, t) => [mix(a[0], b[0], t), mix(a[1], b[1], t), mix(a[2], b[2], t)];
export const add = (a, b, s = 1) => [a[0] + b[0] * s, a[1] + b[1] * s, a[2] + b[2] * s], sub = (a, b) => add(a, b, -1);
export const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], len = v => hypot(v[0], v[1], v[2]);
export const unit = v => { const l = len(v) || 1; return [v[0] / l, v[1] / l, v[2] / l]; };
export const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
export const scale = (a, s) => [a[0] * s, a[1] * s, a[2] * s];

// a repeatable roll of the dice
export function dice(seed) {
  let s = seed >>> 0 || 1;
  const roll = () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  return { roll, range: (a, b) => a + (b - a) * roll(), pick: l => l[floor(roll() * l.length)] };
}
const hash = (x, y, z) => { const s = sin(x * 127.1 + y * 311.7 + z * 74.7) * 43758.5453; return s - floor(s); };
export function noise(x, y, z = 0) {
  const i = floor(x), j = floor(y), k = floor(z), f = x - i, g = y - j, h = z - k, u = f * f * (3 - 2 * f), v = g * g * (3 - 2 * g), w = h * h * (3 - 2 * h);
  const l = (a, b, t) => a + (b - a) * t, q = c => l(l(hash(i, j, k + c), hash(i + 1, j, k + c), u), l(hash(i, j + 1, k + c), hash(i + 1, j + 1, k + c), u), v);
  return l(q(0), q(1), w);
}
export const fbm = (x, y, z = 0) => .5 * noise(x, y, z) + .25 * noise(x * 2.03 + 7, y * 2.03, z * 2.03) + .125 * noise(x * 4.1, y * 4.1 + 3, z * 4.1) + .0625;

// ---------- frames: rigid moves as three axes and a place ----------
export const frame = (o, x, y, z) => ({ o, x, y, z });
export const STILL = frame([0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]);
export const into = (f, p) => { const d = sub(p, f.o); return [dot(d, f.x), dot(d, f.y), dot(d, f.z)]; };
export const out = (f, p) => add(add(add(f.o, f.x, p[0]), f.y, p[1]), f.z, p[2]);
export const turned = (v, axis, a) => { const c = cos(a), s = sin(a), k = dot(axis, v) * (1 - c), w = cross(axis, v); return [v[0] * c + w[0] * s + axis[0] * k, v[1] * c + w[1] * s + axis[1] * k, v[2] * c + w[2] * s + axis[2] * k]; };
/// Turned about the point `o` (given in the outer space) by yaw, pitch, roll.
export const euler = (rx, ry, rz) => { const t = v => turned(turned(turned(v, [0, 0, 1], rz), [1, 0, 0], rx), [0, 1, 0], ry); return [t([1, 0, 0]), t([0, 1, 0]), t([0, 0, 1])]; };

// ---------- distance fields ----------
export const smin = (a, b, k) => { const h = max(k - abs(a - b), 0) / k; return min(a, b) - h * h * k * .25; }, smax = (a, b, k) => -smin(-a, -b, k);
export const ell = (x, y, z, cx, cy, cz, a, b, c) => { const X = x - cx, Y = y - cy, Z = z - cz, k0 = hypot(X / a, Y / b, Z / c), k1 = hypot(X / a / a, Y / b / b, Z / c / c); return k1 < 1e-9 ? -min(a, b, c) : k0 * (k0 - 1) / k1; };
export const ball = (x, y, z, cx, cy, cz, r) => hypot(x - cx, y - cy, z - cz) - r;
export const cone = (x, y, z, A, B, r1, r2) => { const bx = B[0] - A[0], by = B[1] - A[1], bz = B[2] - A[2], px = x - A[0], py = y - A[1], pz = z - A[2], h = clamp((px * bx + py * by + pz * bz) / (bx * bx + by * by + bz * bz)); return hypot(px - bx * h, py - by * h, pz - bz * h) - mix(r1, r2, h); };
export const slab = (x, y, z, cx, cy, cz, a, b, c, r = 0) => { const X = abs(x - cx) - a + r, Y = abs(y - cy) - b + r, Z = abs(z - cz) - c + r; return hypot(max(X, 0), max(Y, 0), max(Z, 0)) + min(max(X, Y, Z), 0) - r; };
/// An ellipsoid along a bone: u along it, f forwards, s sideways.
export const oell = (x, y, z, C, u, f, s, a, b, c) => { const p = [x - C[0], y - C[1], z - C[2]]; return ell(dot(p, u), dot(p, f), dot(p, s), 0, 0, 0, a, b, c); };
/// A tube through points, each with its own radius.
export const tube = (x, y, z, pts, k = .02) => { let d = 9; for (let i = 1; i < pts.length; i++) { const a = pts[i - 1], b = pts[i]; d = smin(d, cone(x, y, z, a, b, a[3], b[3]), k); } return d; };
