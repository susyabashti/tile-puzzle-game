// The temple of Artemis: a forest of tall columns on marble steps, carved drums at their feet, a painted gable and the goddess in gold.
import { cos, PI, sin } from '../math.mjs'; import { Plan } from '../plan.mjs';
import { around, band, beams, column, cornice, course, CREAM, flight, gable, GREY, LAPIS, MARBLE, paving } from './greek.mjs';
export function ephesus() {
  const k = new Plan('ephesus', { top: 9.6, half: 4.7, front: 6.9 }), d = k.d, z = -.95, W = 7.9, D = 10.3, nx = 8, nz = 10, thick = .50, y = .78, H = 4.15, top = y + H;
  k.level(0); for (let i = 0; i < 3; i++) course(k, W + .55 + (2 - i) * .44, D + .55 + (2 - i) * .44, i * .26, .26, { z, len: 1.0, deep: .55, phase: i % 2, back: true, fill: true, tint: i === 0 ? CREAM : MARBLE });
  paving(k, W - .5, D - .5, y + .012, { z, size: 1.05, tints: [MARBLE, CREAM, MARBLE, GREY] });
  flight(k, 0, 3.3, 0, y, 5.75, z + D / 2 + .20); for (const s of [-1, 1]) { k.put('block', [s * 1.86, .42, 5.15], [.42, .84, 1.25], { stuff: 'marble', tint: MARBLE }); k.put('slab', [s * 1.86, .87, 5.15], [.50, .07, 1.33], { stuff: 'marble', tint: CREAM }); k.put('lion', [s * 1.86, .90, 5.12], 1.0, { stuff: null, tint: [1, 1, 1] }); }
  const ring = around(W - thick, D - thick, nx, nz, z), px = (W - thick) / (nx - 1), pz = (D - thick) / (nz - 1), f = z + (D - thick) / 2;
  k.level(1); for (const q of ring.filter(q => q[5] >= nz - 2)) column(k, q[0], y, q[1], thick, H, { turn: q[2], drums: 5 }); for (let i = 1; i < nx - 1; i++) column(k, (i / (nx - 1) - .5) * (W - thick), y, f - pz, thick, H, { drums: 5 });
  k.level(2); { const w = px * 5 - .35, dp = pz * 6.4, h = H, cz = f - 2.35 * pz - dp / 2, n = 9; for (let i = 0; i < n; i++) course(k, w, dp, y + i * h / n, h / n, { z: cz, len: .95, deep: .36, phase: i % 2, tint: i ? CREAM : MARBLE, gap: i < 7 ? [0, .95] : null }); const g = cz + dp / 2;
    k.put('door', [0, y, g - .22], [1.72, 7 * h / n - .16, .8]); for (const s of [-1, 1]) k.put('block', [s * .93, y + 3.5 * h / n - .08, g + .02], [.24, 7 * h / n - .16, .30], { stuff: 'marble', tint: MARBLE }); k.put('block', [0, y + 7 * h / n - .03, g + .04], [2.26, .28, .36], { stuff: 'marble', tint: MARBLE }); band(k, 'meander', w, dp, y + h * .80, { z: cz, out: .02, tall: 1.5, back: false }); band(k, 'meander', w, dp, y + .10, { z: cz, out: .02, tall: 1.2, back: false, extra: 0 });
    for (const s of [-1, 1]) { k.put('tripod', [s * 1.45, y, g + .55], .95); k.fire([s * 1.45, y + 1.02, g + .55], .42); } }
  k.level(3); for (const q of ring.filter(q => q[5] < nz - 2)) column(k, q[0], y, q[1], thick, H, { turn: q[2], drums: 5 });
  { const who = ['maiden', 'elder', 'hero', 'maiden', 'hero', 'elder']; let n = 0; for (const q of ring.filter(q => q[3] || (q[5] === nz - 2))) { k.put('block', [q[0], y + .12, q[1]], [thick * 1.52, .24, thick * 1.52], { stuff: 'marble', tint: MARBLE }); k.put('carved', [q[0], y + .24, q[1]], [thick * 1.24, .98, thick * 1.24]); const out = q[3] ? 0 : q[2] * Math.sign(q[0]); for (const a of [-.95, 0, .95]) k.put(who[n++ % 6], [q[0] + sin(a + out) * thick * .56, y + .315, q[1] + cos(a + out) * thick * .56], [.80, .80, .62], { turn: a + out }); } }
  k.level(4); let t = beams(k, W + .06, D + .06, top, .46, nx, nz, { z }); band(k, 'ovolo', W + .11, D + .11, t, { z, unit: .8, extra: .03 }); band(k, 'dentils', W + .11, D + .11, t + .085, { z, unit: .8, tall: 1.35, extra: .08 }); cornice(k, W + .16, D + .16, t + .24, { z, size: .62 }); const e = t + .24 + .36 * .62;
  k.level(5); k.put('slab', [0, e - .05, z], [W + .1, .09, D + .1], { stuff: 'marble', tint: MARBLE }); const g = gable(k, W + .16, D + .16, e, 1.50, { z }), gz = g.front - .04;
  k.put('door', [0, e + .10, gz], [.62, .86, .7]); for (const s of [-1, 1]) { k.put('door', [s * 1.62, e + .08, gz], [.42, .52, .7]); k.put('amazon', [s * .78, e + .06, gz + .10], .92, { turn: s * .3 }); k.put('fighter', [s * 2.32, e + .06, gz + .10], .60, { turn: -s * .4 }); k.put('lion', [s * 3.0, e + .06, gz + .12], .42, { turn: -s * 1.45 }); } k.put('shieldRound', [0, e + 1.14, gz], .32);
  for (const s of [-1, 1]) { k.put('block', [s * (W / 2 + .16), e + .28, g.front + .02], [.34, .22, .34], { stuff: 'marble', tint: MARBLE }); k.put('antefix', [s * (W / 2 + .16), e + .39, g.front + .02], 1.15); }
  k.level(6); k.put('block', [0, g.apex + .10, g.front - .12], [1.95, .34, .86], { stuff: 'marble', tint: MARBLE }); k.put('block', [0, g.apex + .34, g.front - .12], [1.80, .16, .74], { stuff: 'marble', tint: LAPIS });
  for (const s of [-1, 1]) k.put('stag', [s * 1.86, .12, 6.35], 1.25, { turn: s * .35 }), k.put('statue', [s * 1.86, 0, 6.25], [.7, .16, 1.1], { stuff: 'marble', tint: MARBLE });
  k.flow('artemis', [0, g.apex + .42, g.front - .12], 1.75, 36, { last: true }); void LAPIS; void PI; void d;
  return k;
}
