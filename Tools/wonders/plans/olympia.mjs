// The seated Zeus: gold, ivory and cedar, in a hall that stays open to the front and to the sky so that he can be seen.
import { PI } from '../math.mjs'; import { Plan } from '../plan.mjs'; import { HOLD } from '../statues.mjs';
import { band, column, cornice, course, CREAM, GREY, LAPIS, MARBLE, paving, POMPEII, RED, ROSE } from './greek.mjs';
export function olympia() {
  const k = new Plan('olympia', { top: 8.9, half: 4.7, front: 5.4 }), y = .54, S = 4.4, lift = y - .20 - .30, back = -3.5, H = 5.7, W = 8.2;
  const zeus = q => [q[0] * S, q[1] * S + lift - .28 + .02, q[2] * S - .25], at = zeus([0, 0, 0]), limestone = { stuff: 'marble', tint: MARBLE, jitter: .08 };
  k.level(0); for (let i = 0; i < 3; i++) course(k, W + .4 + (2 - i) * .40, 8.6 + (2 - i) * .40, i * .18, .18, { z: .3, len: 1.05, deep: .6, phase: i % 2, fill: true, tint: [ROSE, CREAM, MARBLE][i] });
  paving(k, W, 8.2, y + .012, { z: .3, size: .82, tints: [MARBLE, [.16, .27, .40]] });
  k.put('slab', [0, y + .02, 3.35], [3.9, .05, 1.5], { stuff: 'glaze', tint: [.012, .012, .016] }); for (const s of [-1, 1]) { k.put('block', [0, y + .06, 3.35 + s * .82], [4.3, .13, .16], limestone); k.put('block', [s * 2.06, y + .06, 3.35], [.16, .13, 1.52], limestone); }
  for (let i = 0; i < 4; i++) course(k, W, 5.4, y + i * .42, .42, { z: back + 2.7, len: .95, deep: .32, phase: i % 2, tint: i ? POMPEII : MARBLE, gap: [0, 3.78], back: false }); for (let i = 0; i < 4; i++) for (let j = 0; j < 8; j++) k.put('block', [(j + .5) * W / 8 - W / 2, y + (i + .5) * .42, back + .16], [W / 8 - .008, .412, .32], { ...limestone, tint: i ? POMPEII : MARBLE });
  const walls = (a, b, tint) => { for (let i = a; i < b; i++) for (let j = 0; j < 8; j++) k.put('block', [(j + .5) * W / 8 - W / 2, y + (i + .5) * .42, back + .16], [W / 8 - .008, .412, .32], { ...limestone, tint }); };
  const rows = [-2.55, -1.05, .45, 1.95], sideX = W / 2 - .36;
  k.level(1); for (const x of [-1.6, 1.6]) for (const z of [-1.15, .75]) k.put('throneLeg', [x, y, z - .2]); for (const [z, a] of [[.78, 0], [-1.15, PI]]) k.put('throneBar', [0, y + 1.1, z - .2], 1, { turn: a }); for (const s of [-1, 1]) k.put('throneBar', [s * 1.6, y + 1.1, -.4], [.56, 1, 1], { turn: s * PI / 2 });
  k.put('slab', [0, y + 1.3, -.4], [2.7, 2.5, 1.5], { stuff: 'shade', tint: [.05, .025, .015] }); k.put('throneSeat', [0, y + 2.72, -.35]); k.put('throneBack', [0, y + 3.0, -1.5]); for (const s of [-1, 1]) k.put('throneArm', [s * 1.68, y + 3.86, -.35]); k.put('footstool', [0, y, 1.62]); for (const s of [-1, 1]) k.put('lion', [s * 2.72, y, 1.75], 1.25, { turn: s * .12 }); walls(4, 7, LAPIS);
  k.level(2); const flow = (shape, n) => k.flow(shape, at, S, n);
  flow('zeusRobe', 60); for (const z of rows) for (const s of [-1, 1]) column(k, s * sideX, y, z, .62, H, { kind: 'doric', drums: 6, tint: MARBLE });
  k.level(3); walls(7, 14, LAPIS); flow('zeusBody', 50); for (const x of [-2.35, -.78, .78, 2.35]) column(k, x, y, back + .68, .56, H, { kind: 'doric', drums: 6, tint: MARBLE });
  k.level(4); const g = zeus(HOLD.zeus.left.grip); k.flow('sceptre', [g[0] + .10, y, g[2] + .62], 1.0, 24, { turn: [-.115, 0, .02] }); const p = zeus(HOLD.zeus.right.grip); k.put('nike', [p[0] - .05, p[1] + .10, p[2] + .02], 1.05, { turn: .35 });
  const top = y + H, zf = 2.45, L = zf - back, cz = (zf + back) / 2; { const n = 8, m = 5; for (let i = 0; i < n; i++) k.put('block', [(i + .5) * W / n - W / 2, top + .24, back + .32], [W / n - .008, .48, .64], limestone); for (let j = 0; j < m; j++) for (const s of [-1, 1]) k.put('block', [s * sideX, top + .24, back + .64 + (j + .5) * (L - .64) / m], [.64, .48, (L - .64) / m - .008], limestone); }
  const inner = (shape, h, o) => { const n = 8; for (let i = 0; i < n; i++) k.put(shape, [(i + .5) * (W - 1.4) / n - (W - 1.4) / 2, h, back + .66], [(W - 1.4) / n, o, 1]); const m = 6; for (let j = 0; j < m; j++) for (const s of [-1, 1]) k.put(shape, [s * (sideX - .34), h, back + .66 + (j + .5) * (L - .66) / m], [(L - .66) / m, o, 1], { turn: -s * PI / 2 }); for (const s of [-1, 1]) k.put(shape, [s * sideX, h, zf + .02], [.68, o, 1]); };
  k.level(5); inner('meander', top + .16, 1.6); inner('dentils', top + .47, 1.3); cornice(k, W + .05, L + .05, top + .48, { z: cz, size: .6, front: false }); for (const s of [-1, 1]) { k.put('cornice', [s * sideX, top + .48, zf], [.70, .6, .6], { stuff: 'marble', tint: MARBLE }); }
  flow('zeusHead', 40); for (const x of [-1, 1]) k.put('shieldRound', [x * 3.05, y + 4.9, back + .36], .95); 
  k.level(6); for (const s of [-1, 1]) { k.put('antefix', [s * sideX, top + .70, zf + .02], 1.1); for (let j = 0; j < 4; j++) k.put('antefix', [s * (sideX + .42), top + .68, rows[j]], .6, { turn: s * PI / 2 }); k.put('tripod', [s * 2.75, y, 3.35], 1.15); k.fire([s * 2.75, y + 1.24, 3.35], .55); k.put('antefix', [s * 1.2, top + .70, back + .3], .8); k.put('antefix', [s * 2.6, top + .70, back + .3], .8); k.put('planter', [s * 3.65, y, 3.6], [.9, 1.2, 1.2]); k.put('olive', [s * 3.65, y + .26, 3.6], .92, { turn: s }); }
  const c = HOLD.zeus.head([0, 1.755, -.012]); k.put('wreath', zeus(c), S * 1.02, { turn: [.16, -.05, 0], last: true }); void RED; void GREY; void band;
  return k;
}
