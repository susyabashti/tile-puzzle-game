// How the Greeks put a building up: courses of blocks, columns in drums, beams, cornices and roofs. All of it for a Plan.
import { atan2, hypot, PI, round, floor } from '../math.mjs';

import { AZURE, CREAM, GILT, LAPIS, MARBLE, POMPEII, RED, ROSE, TEAL, TERRA, TURQ } from '../paint.mjs';
export { AZURE, CREAM, GILT, LAPIS, MARBLE, POMPEII, RED, ROSE, TEAL, TERRA, TURQ };
/// Slate with a breath of blue in it: what the dark stones of a floor are cut from.
export const GREY = [.36, .46, .56];
const stone = { stuff: 'marble', tint: MARBLE, jitter: .10 };

/// One course of blocks round a rectangle whose outside is w by d, its foot at y. `phase` shifts the joints by half a block.
export function course(k, w, d, y, h, { x = 0, z = 0, len = .8, deep = .42, phase = 0, back = true, fill = false, shape = 'block', gap = null, ...look } = {}) {
  const s = { ...stone, ...look }, row = (l, put) => { const n = Math.max(1, round(l / len)), b = l / n; if (!phase || n === 1) for (let i = 0; i < n; i++) put((i + .5) * b - l / 2, b); else { put(-l / 2 + b / 4, b / 2); for (let i = 1; i < n; i++) put(i * b - l / 2, b); put(l / 2 - b / 4, b / 2); } }, t = .008;
  if (back) k.put(shape, [x, y + h / 2, z - d / 2 + deep / 2], [w, h - t, deep], s);
  row(d - (back ? 2 : 1) * deep, (u, b) => { for (const q of [-1, 1]) k.put(shape, [x + q * (w / 2 - deep / 2), y + h / 2, z + (back ? 0 : -deep / 2) - u], [deep, h - t, b - t], s); });
  row(w, (u, b) => { if (gap && Math.abs(u - gap[0]) + b / 2 < gap[1]) return; let c = u, l = b; if (gap) { const a = gap[0] - gap[1], e = gap[0] + gap[1], u0 = u - b / 2, u1 = u + b / 2; if (u0 < a && u1 > a) { c = (u0 + a) / 2; l = a - u0; } else if (u1 > e && u0 < e) { c = (e + u1) / 2; l = u1 - e; } } if (l > .04) k.put(shape, [x + c, y + h / 2, z + d / 2 - deep / 2], [l - t, h - t, deep], s); });
  if (fill) k.put('slab', [x, y + h / 2 - .004, z], [w - deep * 1.6, h - .02, d - deep * 1.6], s);
}
/// Paving stones over a rectangle, their tops at y.
export function paving(k, w, d, y, { x = 0, z = 0, size = .9, tints = [MARBLE], stuff = 'marble', thick = .08 } = {}) { const n = round(w / size), m = round(d / size); for (let j = 0; j < m; j++) for (let i = 0; i < n; i++) k.put('slab', [x + (i + .5) * w / n - w / 2, y - thick / 2, z + (j + .5) * d / m - d / 2], [w / n - .012, thick, d / m - .012], { stuff, tint: tints[(i + j) % tints.length], jitter: .10 }); }
/// A flight of steps from (y0, z0) up to (y1, z1): z0 is the front.
export function flight(k, x, w, y0, y1, z0, z1, look = {}, rise = .13) { const n = round((y1 - y0) / rise), r = (y1 - y0) / n, t = (z0 - z1) / n; for (let i = 0; i < n; i++) k.put('step', [x, y0 + (i + 1) * r / 2, z1 + (n - i - .5) * t], [w, (i + 1) * r, t + .012], { ...stone, jitter: .06, ...look }); }

/// A column of drums, d thick and h high. Returns where its foot ends and its capital begins.
export function column(k, x, y, z, d, h, { kind = 'ionic', drums = 4, turn = 0, tint = MARBLE, from = 0, parts = 'bdc' } = {}) {
  const s = { stuff: 'marble', tint, jitter: .06 }, base = kind === 'ionic' ? d * .42 : 0, top = kind === 'ionic' ? d * .60 : d * .56, y0 = y + base, l = h - base - top;
  if (base && parts.includes('b')) k.put('base', [x, y, z], [d * 1.36, base, d * 1.36], { jitter: .06 });
  if (parts.includes('d')) for (let i = from; i < drums; i++) { const t = d * (1 - .15 * (i + .35) / drums); k.put('flutes', [x, y0 + i * l / drums, z], [t, l / drums, t], { ...s, turn: 0 }); }
  if (parts.includes('c')) k.put(kind, [x, y + h - top, z], kind === 'ionic' ? [d * 1.38, top / .485, d * 1.25] : [d * 1.36, top / .5, d * 1.36], { jitter: .06, turn });
  return [y0, y + h - top];
}
/// The places of a ring of nx by nz columns whose outside is w by d: [x, z, turn, on the front, i, j].
export function around(w, d, nx, nz, z0 = 0) { const o = []; for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) { if (i && j && i < nx - 1 && j < nz - 1) continue; const front = j === nz - 1, side = !front && j > 0; o.push([(i / (nx - 1) - .5) * w, z0 + (j / (nz - 1) - .5) * d, side ? PI / 2 : 0, front, i, j]); } return o; }

const sides = (w, d, z) => [[w, 0, z + d / 2, 0], [d, w / 2, z, PI / 2], [d, -w / 2, z, -PI / 2], [w, 0, z - d / 2, PI]];
/// A painted or carved band round a building.
export function band(k, shape, w, d, y, { z = 0, unit = 1, tall = 1, out = 0, deep = 1, extra = 0, back = true, ...look } = {}) { for (const [l0, x0, z1, a] of sides(w + out * 2, d + out * 2, z)) { if (!back && a === PI) continue; const l = l0 + extra * 2, n = Math.max(1, round(l / unit)); for (let i = 0; i < n; i++) { const u = (i + .5) * l / n - l / 2; k.put(shape, [x0 + Math.cos(a) * u, y, z1 - Math.sin(a) * u], [l / n, tall, deep], { ...look, turn: a }); } } }
export function cornice(k, w, d, y, { z = 0, size = 1, tint = MARBLE, unit = 1.1, back = true, front = true } = {}) {
  const s = { stuff: 'marble', tint, jitter: .06 }; for (const [l, x0, z1, a] of sides(w, d, z)) { if ((!back && a === PI) || (!front && a === 0)) continue; const n = Math.max(1, round(l / unit)); for (let i = 0; i < n; i++) { const u = (i + .5) * l / n - l / 2; k.put('cornice', [x0 + Math.cos(a) * u, y, z1 - Math.sin(a) * u], [l / n, size, size], { ...s, turn: a }); } }
  for (const [x, q, a] of [[1, 1, 0], [1, -1, PI / 2], [-1, -1, PI], [-1, 1, -PI / 2]]) k.put('corniceCorner', [x * w / 2, y, z + q * d / 2], size, { ...s, turn: a });
}
/// Beams from column to column round a w by d building: plain marble below, a painted course above. Returns the height of their top.
export function beams(k, w, d, y, h, nx, nz, { z = 0, deep = .5, tint = MARBLE } = {}) { const s = { stuff: 'marble', tint, jitter: .08 }; for (const [l, x0, z1, a] of sides(w, d, z)) { const n = (a === 0 || a === PI ? nx : nz) - 1, side = a !== 0 && a !== PI, m = side ? l - deep * 2 : l; for (let i = 0; i < n; i++) for (const q of [0, 1]) { const u = (i + .5) * m / n - m / 2, e = deep / 2 - q * 0; k.put(q ? 'fascia' : 'block', [x0 + Math.cos(a) * u - Math.sin(a) * e, y + h * (q ? .77 : .27), z1 - Math.sin(a) * u - Math.cos(a) * e], [m / n - .008, h * (q ? .46 : .54) - .006, deep + (q ? .05 : 0)], { ...(q ? { jitter: .08 } : s), turn: a }); } } return y + h; }

/// A gabled roof whose ridge runs from front to back: gable wall, sloping cornices, tiles and their end pieces.
export function gable(k, w, d, y, rise, { z = 0, tile = TERRA, wall = LAPIS, over = .22, size = .62, parts = 'wctae' } = {}) {
  const s = atan2(rise, w / 2 + over), l = hypot(rise, w / 2 + over), f = z + d / 2;
  if (parts.includes('w')) for (const q of [1, -1]) k.put('wedge', [0, y, z + q * (d / 2 - .20)], [w - .10, rise * .93, .30], { stuff: 'marble', tint: q > 0 ? wall : MARBLE });
  if (parts.includes('c')) { const n = round(l / .8); for (const e of [1, -1]) for (const q of [-1, 1]) for (let i = 0; i < n; i++) { const u = (i + .5) / n; k.put('cornice', [q * (w / 2 + over) * (1 - u), y + rise * u - .02, z + e * d / 2], [l / n, size, size], { stuff: 'marble', tint: MARBLE, jitter: .05, turn: e > 0 ? [0, 0, -q * s] : [0, PI, q * s] }); } }
  const lift = .36 * size - .01; if (parts.includes('t')) { const n = round(d / 1.05), m = round(l / 1.0), D = d + .16 * size * 2; for (let j = 0; j < m; j++) for (let i = 0; i < n; i++) for (const q of [-1, 1]) { const u = (j + .5) / m, c = [q * (w / 2 + over) * (1 - u), y + rise * u]; k.put('tiles', [c[0] + q * Math.sin(s) * lift, c[1] + Math.cos(s) * lift, z + (n - 1 - i + .5) * D / n - D / 2], [D / n, 1, l / m * 1.01], { turn: [s, q * PI / 2, 0], jitter: .22 }); } for (let i = 0; i < n * 2; i++) k.put('slab', [0, y + rise + lift + .05, z + (i + .5) * D / n / 2 - D / 2], [.26, .10, D / n / 2 - .01], { stuff: 'tile', tint: tile, jitter: .2 }); }
  if (parts.includes('a')) { const n = floor(d / .62); for (let i = 0; i < n; i++) for (const q of [-1, 1]) k.put('antefix', [q * (w / 2 + over + .03), y + .20, z + (i + .5) * d / n - d / 2], .42, { turn: q * PI / 2 }); }
  return { slope: s, front: f, apex: y + rise + lift };
}
