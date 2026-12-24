// The land around a wonder: the shape of the ground, what covers it, and everything that stands or sails there.
// The board stands at the middle, x runs to the right, z towards the eye, and y = 0 is the ground of the building site.
import { abs, clamp, dice, exp, fbm, max, mix, noise, PI, sin, ss } from './math.mjs';
import { LIT } from './scenery.mjs';

/// How houses differ from their neighbours: a breath of lime, honey, rose or sky over everything.
const WASH = [[1, 1, 1], [1.02, .92, .76], [1.03, .84, .76], [.90, .96, 1.06], [1, 1, 1]];

export const GRID = { x0: -170, x1: 170, z0: 12, z1: -188, nu: 220, nv: 170 };

export class Region {
  /// `look`: soil, grass (dark and light), rock, sand: colours of the ground. water: tint, box [x0, x1, z0, z1] and level.
  constructor(name, look, seed = 5) { Object.assign(this, { name, look, close: [], away: [], ships: [], lamps: [], kept: [], homes: [], d: dice(seed), dusk: dice(seed + 100), land: () => 0, cover: () => [0, 0, 0] }); }
  y(x, z) { return this.land(x, z); }
  piece(list, shape, at, size, { turn = 0, stuff = null, tint = [1, 1, 1], jitter = 0 } = {}) { const s = Array.isArray(size) ? size : [size, size, size], t = Array.isArray(turn) ? turn : [0, turn, 0], k = 1 + (this.d.roll() - .5) * jitter; list.push({ stage: 0, shape, at, size: s, turn: t, stuff, tint: tint.map(v => v * k), vary: this.d.roll(), part: null, last: false }); return this; }
  /// By the temple, on the forecourt.
  put(shape, at, size = 1, look = {}) { return this.piece(this.close, shape, at, size, look); }
  /// Out on the land, standing on the ground there; `sink` lets it into a slope.
  far(shape, x, z, size = 1, { sink = 0, up = 0, ...look } = {}) { return this.piece(this.away, shape, [x, this.y(x, z) - sink + up, z], size, look); }
  /// Flattens a round terrace for something large, on whatever slope it stands, and keeps houses and trees off it.
  terrace(x, z, r, up = .25) { const land = this.land, y = land(x, z) + up; this.land = (X, Z) => { const q = Math.hypot(X - x, Z - z); return q > r * 1.9 ? land(X, Z) : mix(y, land(X, Z), ss(r, r * 1.9, q)); }; this.kept.push([x, z, r + 1.6]); return this; }
  isKept(x, z) { return this.kept.some(q => Math.hypot(q[0] - x, q[1] - z) < q[2]); }
  /// Scatters `n` of some shapes where `where(x, z, y)` allows, over a rectangle.
  strew(shapes, n, [x0, x1, z0, z1], where, [s0, s1], look = {}) { const d = this.d; for (let i = 0, tries = 0; i < n && tries < n * 30; tries++) { const x = d.range(x0, x1), z = d.range(z0, z1), k = where(x, z, this.y(x, z)); if (d.roll() > k || this.isKept(x, z) || this.homes.some(q => abs(q[0] - x) < 1.9 && z - q[1] > -1 && z - q[1] < 3)) continue; this.far(d.pick(shapes), x, z, d.range(s0, s1), { turn: d.range(0, 2 * PI), jitter: .35, sink: .06, ...look }); i++; } return this; }
  /// A quarter of a town: houses side by side in rows, with lamps behind some of the windows that look this way and a lantern by every second door. Trees keep clear of their fronts, and a porch always looks at the harbour.
  town(shapes, n, [x0, x1, z0, z1], where = () => 1, { size = [.85, 1.25], apart = 2.5 } = {}) { const d = this.d, there = []; for (let i = 0, tries = 0; i < n && tries < n * 60; tries++) { const x = d.range(x0, x1), z = d.range(z0, z1), y = this.y(x, z); if (y < .15 || this.isKept(x, z) || d.roll() > where(x, z, y) || there.some(q => Math.hypot(q[0] - x, (q[1] - z) * 1.2) < apart)) continue; there.push([x, z]); this.homes.push([x, z]); const s = d.range(...size), shape = d.pick(shapes); const turn = d.range(-.35, .35) + (d.roll() < .2 && shape !== 'tileHouse3' ? PI / 2 : 0); this.far(shape, x, z, s, { turn, jitter: .16, sink: .25, tint: this.dusk.pick(WASH) }); this.light(shape, [x, y - .25, z], s, turn, i % 2 ? [d.range(-.5, .5) < 0 ? -.44 : .44, d.range(.5, 1.3)] : null); i++; } return this; }
  /// Lamps in the windows of a house, just before the panes. `lantern`: how far beside the door it hangs, and how strong it is.
  light(shape, at, size, turn, lantern = null, share = .5) { const c = Math.cos(turn), s = sin(turn), e = this.dusk, front = LIT[shape][0][2]; for (const [x, y, z, side, strength] of [...LIT[shape], ...(lantern ? [[lantern[0], 1.0, front, 0, lantern[1]]] : [])]) { const nx = side ? side * c : s, nz = side ? -side * s : c; if (nz < .75 || (!strength && e.roll() > share)) continue; this.lamps.push([at[0] + (x * c + z * s) * size + nx * .09, at[1] + y * size, at[2] + (z * c - x * s) * size + nz * .09, strength || e.range(.55, 1.25)]); } return this; }
  sail(shape, x, z, size, turn, speed) { this.ships.push({ shape, at: [x, this.look.level, z], size, turn, speed }); return this; }
  /// How far each ship can go to the left and to the right before it meets land, a wall or a mole.
  chart() { const big = this.away.filter(q => /block|city|stag|boulder/.test(q.shape)), free = (x, z, s) => [-1, 0, 1].every(k => this.y(x + k * 2.6 * s, z) < this.look.level - .22) && !big.some(q => abs(q.at[2] - z) < 2.6 && abs(q.at[0] - x) < 5.2); for (const s of this.ships) { s.free = [-1, 1].map(q => { let x = s.at[0]; while (abs(x + q * .5) < 105 && free(x + q * .5, s.at[2], s.size)) x += q * .5; return x; }); if (s.free[1] - s.free[0] < 6) throw new Error(`${this.name}: the ${s.shape} at ${s.at} has no room`); } }
}

const ridge = (x, z, seed) => { const n = noise(x * .030 + seed, z * .042 + seed * 1.7), a = 1 - abs(2 * n - 1); return a * a * .75 + .35 * noise(x * .085 + seed * 3, z * .10) + .10 * noise(x * .24, z * .27 + seed); };
/// Mountains that rise beyond z = -from, up to `high`.
export const range = (x, z, from, over, high, seed) => ss(from, from + over, -z) * high * ridge(x, z, seed);
export const hill = (x, z, cx, cz, rx, rz, h, rough = .25) => { const q = Math.hypot((x - cx) / rx, (z - cz) / rz); return q > 1.6 ? 0 : h * exp(-q * q * 2.2) * (1 - rough + 2 * rough * noise(x * .12 + cx, z * .12)); };
/// Below nothing inside, above it outside: how far a place lies from a shore given as a soft-edged box with bays.
export const basin = (x, z, [x0, x1, z0, z1], wander = 6, seed = 1) => { const w = (noise(x * .045 + seed, z * .05 + seed) - .5) * 2 * wander + (noise(x * .16 + seed, z * .17) - .5) * wander * .5, dx = max(x0 - x, x - x1), dz = max(z0 - z, z - z1); return (dx > 0 && dz > 0 ? Math.hypot(dx, dz) : max(dx, dz)) + w; };
export const calm = z => ss(24, 44, -z);
/// Digs a theatre into a slope: `at` is the middle of its stage floor, on height `y`.
export const dug = (land, [cx, cz], y, size, turn) => (x, z) => { const h = land(x, z), dx = (x - cx) / size, dz = (z - cz) / size, X = dx * Math.cos(turn) - dz * Math.sin(turn), Z = dx * Math.sin(turn) + dz * Math.cos(turn), r = Math.hypot(X, Z); if (r > 13) return h; const seats = clamp((r - 2) / .42 * .30, 0, 4.4) * ss(.9, -.6, Z) - .22; return mix(h, y + seats * size, ss(13, 8.8, r)); };
export { abs, clamp, exp, fbm, mix, noise, PI, sin, ss };
