// The Colossus: a statue of Helios on a marble base by the harbour, bronze plates hung on a frame of iron and stone.
import { cos, PI, sin, TAU } from '../math.mjs'; import { Plan } from '../plan.mjs'; import { HOLD } from '../statues.mjs';
import { course, CREAM, flight, GREY, LAPIS, MARBLE, paving, ROSE } from './greek.mjs';
export function rhodes() {
  const k = new Plan('rhodes', { top: 11.6, half: 4.7, front: 5.4 }), d = k.d, S = 4.75, y = 1.92, at = [0, y, -.2], s0 = { stuff: 'marble', tint: MARBLE, jitter: .1 }, here = q => [at[0] + q[0] * S, at[1] + q[1] * S, at[2] + q[2] * S];
  /// A ring of blocks, r wide at its outside.
  const round = (r, y0, h, deep, n, look = {}) => { for (let i = 0; i < n; i++) { const a = (i + .5) / n * TAU, c = r - deep / 2; k.put('block', [at[0] + sin(a) * c, y0 + h / 2, at[2] + cos(a) * c], [2 * r * Math.tan(PI / n) - .012, h - .008, deep], { ...s0, turn: a, ...look }); } };
  k.level(0); for (let i = 0; i < 2; i++) course(k, 9.4 - i * .3, 8.4 - i * .3, i * .25, .25, { z: 0, len: 1.15, deep: .7, phase: i, stuff: 'limestone', tint: i ? [.86, .66, .40] : [.70, .46, .27], jitter: .16, fill: true }); paving(k, 9.0, 8.0, .515, { size: 1.0, stuff: 'limestone', tints: [[.90, .72, .47], [.78, .55, .33]] });
  round(2.75, .5, .30, .7, 22, { tint: ROSE }); round(2.45, .80, .28, .7, 20); k.put('drum', [0, .5, at[2]], [4.4, .57, 4.4], s0); k.put('drum', [0, 1.08, at[2]], [3.72, .66, 3.72], { ...s0, jitter: 0 }); round(1.98, 1.08, .20, .5, 16); round(1.98, 1.60, .20, .5, 16); k.put('drum', [0, 1.78, at[2]], [3.80, .14, 3.80], { ...s0, jitter: 0 });
  for (let i = 0; i < 14; i++) { const a = (i + .5) / 14 * TAU; k.put('meander', [at[0] + sin(a) * 1.87, 1.30, at[2] + cos(a) * 1.87], [2 * 1.87 * Math.tan(PI / 14), 2.2, 1], { turn: a }); }
  flight(k, 0, 1.7, .5, 1.08, 4.0, 2.2, { tint: CREAM }, .12);
  k.level(1); const flow = (shape, n, a = 0, b = 1) => k.flow(shape, at, S, n, { a, b });
  flow('armature', 60); for (const s of [-1, 1]) for (const [x, z, h] of [[3.75, 3.1, 1], [3.75, -2.6, 1]]) { k.put('statue', [s * x, .5, z], [.86, .60, .86], s0); if (z > 0) { k.put('base', [s * x, 1.04, z], [.66, .24, .66]); k.put('flutes', [s * x, 1.28, z], [.46, .72, .46], s0); k.put('flutes', [s * x, 2.0, z], [.44, .72, .44], s0); } else for (let i = 0; i < h; i++) k.put('tripod', [s * x, 1.04, z], .9); }
  k.level(2); flow('helios', 50, 0, .56); for (const s of [-1, 1]) { k.put('doric', [s * 3.75, 2.72, 3.1], [.64, .52, .64]); for (const z of [1.4, -.6]) k.put('bollard', [s * 4.3, .5, z], .95); for (const x of [2.0]) k.put('bollard', [s * x, .5, 3.75], .95); }
  k.level(3); flow('helios', 50, .56, 1); for (const s of [-1, 1]) k.put('stag', [s * 3.75, 2.98, 3.1], 1.05, { turn: -s * .7 });
  k.level(4); flow('heliosArms', 40); const g = HOLD.helios.right.grip; k.put('torch', here(g), S * .92, { turn: [.10, 0, .08] });
  k.level(5); flow('heliosHead', 40); for (const s of [-1, 1]) { k.put('olive', [s * 3.55, .5, -.9], .95, { turn: s }); k.put('cypress', [s * 2.7, .5, -3.0], 1.25); }
  k.level(6); k.fire([here(g)[0] - .02, here(g)[1] + .24 * S * .92, here(g)[2] + .1], 1.05); for (const s of [-1, 1]) k.fire([s * 3.75, 2.06, -2.6], .5); for (let i = 0; i < 18; i++) { const a = i / 18 * TAU; k.put('antefix', [at[0] + sin(a) * 2.62, .80, at[2] + cos(a) * 2.62], .62, { turn: a }); } k.flow('rays', here(HOLD.helios.head([0, 1.745, -.012])), S, 20, { turn: [-.10, -.18, 0], last: true }); void d; void GREY; void LAPIS;
  return k;
}
