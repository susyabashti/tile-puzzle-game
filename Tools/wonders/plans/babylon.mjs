// Terraces on brick vaults, one garden above the other, and water lifted up to them.
import { PI } from '../math.mjs'; import { Plan } from '../plan.mjs';
export function babylon() {
  const k = new Plan('babylon', { top: 9.0, half: 4.7, front: 7.0 }), d = k.d, clay = [.84, .47, .21], pale = [.94, .71, .42], blue = [.025, .16, .52], BRICK = [[.74, .36, .155], [.84, .47, .21], [.90, .60, .30], [.94, .71, .42]];
  // width, depth, height of the vaults, foot, middle
  const T = [[9.2, 7.6, 1.7, 0, 0], [7.0, 5.6, 1.5, 1.7, -.5], [4.9, 3.9, 1.35, 3.2, -.9], [3.0, 2.5, 1.2, 4.55, -1.2]].map(([w, dp, h, y, z]) => ({ w, dp, h, y, z, front: z + dp / 2, top: y + h })); T.forEach((t, i) => { t.clay = BRICK[i]; }); // the bricks grow lighter from terrace to terrace
  const wall = { stuff: 'brick', jitter: .16 };
  const vaults = t => {
    const n = Math.round(t.w / 1.12), m = Math.round(t.dp / 1.12), bw = t.w / n, bd = t.dp / m;
    k.put('slab', [0, t.y + t.h / 2, t.z], [t.w - .66, t.h - .04, t.dp - .66], { stuff: 'shade', tint: [.055, .038, .028] });
    for (let i = 0; i < n; i++) k.put('bay', [(i + .5) * bw - t.w / 2, t.y, t.z - t.dp / 2], [bw, t.h, 1], { ...wall, tint: t.clay, turn: PI });
    for (let j = 0; j < m; j++) for (const s of [-1, 1]) k.put('bay', [s * t.w / 2, t.y, t.z - t.dp / 2 + (j + .5) * bd], [bd, t.h, 1], { ...wall, tint: t.clay, turn: s * PI / 2 });
    for (let i = 0; i < n; i++) k.put('bay', [(i + .5) * bw - t.w / 2, t.y, t.front], [bw, t.h, 1], { ...wall, tint: t.clay });
  };
  const tooth = i => i % 2 ? { stuff: 'glaze', tint: blue, jitter: .1 } : { ...wall, tint: pale };
  const deck = (t, gap) => {
    const n = Math.round(t.w / .9), m = Math.round(t.dp / .9); for (let j = 0; j < m; j++) for (let i = 0; i < n; i++) k.put('slab', [(i + .5) * t.w / n - t.w / 2, t.top + .03, t.z - t.dp / 2 + (j + .5) * t.dp / m], [t.w / n - .015, .08, t.dp / m - .015], { stuff: 'brick', tint: pale, jitter: .14 });
    const f = Math.round(t.w), g = Math.round(t.dp); for (let i = 0; i < f; i++) for (const s of [-1, 1]) k.put('frieze', [(i + .5) * t.w / f - t.w / 2, t.top - .20, t.z + s * (t.dp / 2 + .055)], [t.w / f, 1, 1], { turn: s > 0 ? 0 : PI }); for (let i = 0; i < g; i++) for (const s of [-1, 1]) k.put('frieze', [s * (t.w / 2 + .055), t.top - .20, t.z - t.dp / 2 + (i + .5) * t.dp / g], [t.dp / g, 1, 1], { turn: s * PI / 2 });
    const mw = .34, q = Math.floor(t.w / .44), r = Math.floor(t.dp / .44); for (let i = 0; i < q; i++) { const x = (i + .5) * t.w / q - t.w / 2; if (abs(x) > gap) k.put('merlon', [x, t.top + .06, t.front - .06], [mw, .30, .36], { ...tooth(i) }); k.put('merlon', [x, t.top + .06, t.z - t.dp / 2 + .06], [mw, .30, .36], { ...tooth(i) }); } for (let i = 1; i < r; i++) for (const s of [-1, 1]) k.put('merlon', [s * (t.w / 2 - .06), t.top + .06, t.z - t.dp / 2 + i * t.dp / r], [mw, .30, .36], { ...tooth(i), turn: PI / 2 });
  };
  const { abs } = Math;
  /// Steps from z1 down to z0, on solid brick, between low walls: four of brick, then one of blue glaze.
  const stairs = (w, y0, y1, z0, z1) => { const n = Math.round((y1 - y0) / .155), r = (y1 - y0) / n, t = (z0 - z1) / n; for (let i = 0; i < n; i++) k.put('step', [0, (y0 + (i + 1) * r + y0) / 2, z1 + (n - i - .5) * t], [w, (i + 1) * r, t + .012], i % 5 === 4 ? { stuff: 'glaze', tint: blue, jitter: .1 } : { stuff: 'brick', tint: i % 5 % 2 ? T[2].clay : pale, jitter: .1 }); for (const s of [-1, 1]) for (let i = 0; i < 5; i++) { const u = (i + .5) / 5, h = (y1 - y0) * (1 - u) + .30; k.put('slab', [s * (w / 2 + .13), y0 + h / 2, z1 + u * (z0 - z1)], [.26, h, (z0 - z1) / 5 - .01], { ...wall, tint: clay }); k.put('slab', [s * (w / 2 + .13), y0 + h + .03, z1 + u * (z0 - z1)], [.32, .07, (z0 - z1) / 5], { stuff: 'glaze', tint: blue }); } };
  const green = ['shrub', 'blooms', 'oleander', 'shrub'];
  /// Planters along the edge of a terrace, and what grows in them.
  const garden = (t, gap, dense = 1) => { const n = Math.round(t.w / .95 * dense); for (let i = 0; i < n; i++) { const x = (i + .5) * t.w / n - t.w / 2; if (abs(x) < gap + .3) continue; const s = d.range(.85, 1.2); k.put('planter', [x, t.top + .07, t.front - .36], [t.w / n * .86, 1, 1]); k.put(d.pick(green), [x - .16, t.top + .28, t.front - .36], [s, s * d.range(.9, 1.15), s], { turn: d.roll() * 6 }); k.put(d.pick(green), [x + .2, t.top + .26, t.front - .33], [s * .8, s * .8, s * .8], { turn: d.roll() * 6 }); } const m = Math.round(t.dp / 1.3); for (let j = 0; j < m; j++) for (const s of [-1, 1]) { const z = t.z - t.dp / 2 + (j + .4) * t.dp / m, q = d.range(.85, 1.25); k.put(d.pick(green), [s * (t.w / 2 - .34), t.top + .06, z], [q, q, q], { turn: d.roll() * 6 }); } };
  const hang = (t, gap, n) => { for (let i = 0; i < n; i++) { const x = (i + .5) / n * t.w - t.w / 2 + d.range(-.1, .1); if (abs(x) < gap + .35) continue; const l = d.range(.7, 1.15) * t.h; k.put(d.roll() < .6 ? 'vine' : 'vine2', [x, t.top + .16, t.front + .08], [d.range(.8, 1.15), l, 1]); } for (const s of [-1, 1]) for (let j = 0; j < 3; j++) k.put(d.roll() < .5 ? 'vine' : 'vine2', [s * (t.w / 2 + .08), t.top + .16, t.z + (j - .8) * t.dp / 3.2], [d.range(.8, 1.1), d.range(.6, 1) * t.h, 1], { turn: s * PI / 2 }); };
  const trees = (l, y) => { for (const [x, z, s, q] of l) k.put(q ? 'palm2' : 'palm', [x, y, z], [s, s, s], { turn: d.roll() * 6 }); };

  k.level(0); vaults(T[0]);
  k.level(1); deck(T[0], 1.25); vaults(T[1]); garden(T[0], 1.3);
  k.level(2); stairs(2.0, 0, T[0].top + .07, 6.3, T[0].front); stairs(1.6, T[0].top + .07, T[1].top + .07, T[0].front - .15, T[1].front);
  for (const s of [-1, 1]) { k.put('slab', [s * 1.35, .32, 6.35], [.62, .64, .62], { ...wall, tint: pale }); k.put('slab', [s * 1.35, .67, 6.35], [.70, .07, .70], { stuff: 'glaze', tint: blue }); k.put('oleander', [s * 1.35, .68, 6.35], 1.15, { turn: s }); }
  k.level(3); deck(T[1], 1.0); vaults(T[2]); garden(T[1], 1.0); stairs(1.3, T[1].top + .07, T[2].top + .07, T[1].front - .15, T[2].front);
  k.level(4); for (const s of [-1, 1]) for (const [x0, y0, x1, y1, z, w] of [[4.55, .20, 2.15, 2.15, 4.35, 1.15], [3.45, 1.95, 1.85, 3.62, 2.85, .95], [2.35, 3.4, 1.35, 4.95, 1.6, .8]]) {
    const l = Math.hypot(x1 - x0, y1 - y0), a = Math.atan2(x1 - x0, y1 - y0) * -s; k.put('pool', [s * (x0 + .05), y0 - .20, z], [w, 1, w * .75]); k.put('screw', [s * x0, y0, z], [1.9, l, 1.9], { turn: [0, 0, a] }); k.put('winding', [s * x0, y0, z], [1.9, l, 1.9], { turn: [0, 0, a] }); for (const u of [.35, .8]) { const x = s * (x0 + (x1 - x0) * u), y = y0 + (y1 - y0) * u; k.put('slab', [x, (y0 - .15 + y) / 2, z - .05], [.10, y - y0 + .05, .10], { stuff: 'tile', tint: [.34, .20, .11] }); }
  }
  for (const [t, x] of [[T[0], 3.35], [T[1], 2.55]]) for (const s of [-1, 1]) k.put('water', [s * x, t.y + .1, t.front + .06], [.5, t.h - .02, 1]);
  k.level(5); deck(T[2], .85); vaults(T[3]); stairs(1.05, T[2].top + .07, T[3].top + .07, T[2].front - .15, T[3].front); garden(T[2], .8); deck(T[3], .6);
  const p = T[3].top + .07; for (let i = 0; i < 4; i++) for (let j = 0; j < 3; j++) if (i === 0 || i === 3 || j === 0 || j === 2) k.put('palmPost', [(i - 1.5) * .56, p, -1.2 + (j - 1) * .62], [1.35, 1.45, 1.35]);
  k.put('slab', [0, p + 1.50, -1.2], [2.1, .10, 1.65], { stuff: 'brick', tint: pale }); for (let i = 0; i < 2; i++) for (const s of [-1, 1]) k.put('frieze', [(i - .5) * 1.05, p + 1.55, -1.2 + s * .84], [1.05, .9, 1], { turn: s > 0 ? 0 : PI }); for (const s of [-1, 1]) for (let i = 0; i < 2; i++) k.put('frieze', [s * 1.06, p + 1.55, -1.2 + (i - .5) * .82], [.82, .9, 1], { turn: s * PI / 2 }); k.put('slab', [0, p + 1.79, -1.2], [2.24, .08, 1.80], { stuff: 'brick', tint: pale }); garden(T[3], .5);
  k.level(6); trees([[-3.9, 2.9, 1.55, 0], [3.95, 2.8, 1.45, 1], [-4.1, -.6, 1.6, 1], [4.1, -1, 1.5, 0], [-2.0, 3.1, 1.15, 1], [2.1, 3.1, 1.2, 0]], T[0].top + .06); trees([[-3.0, 1.7, 1.45, 1], [3.05, 1.6, 1.5, 0], [-3.1, -1.6, 1.5, 0], [3.1, -1.7, 1.45, 1]], T[1].top + .06); trees([[-2.0, .5, 1.3, 0], [2.0, .55, 1.25, 1], [-2.1, -1.9, 1.3, 1], [2.1, -2, 1.3, 0]], T[2].top + .06); hang(T[0], 1.3, 9); hang(T[1], 1.0, 7); hang(T[2], .85, 5); hang(T[3], .6, 3);
  for (const [x, z, s] of [[-.75, -.7, 1], [.75, -.7, .95], [-.7, -1.7, .9], [.72, -1.7, 1]]) { k.put(d.pick(green), [x, p + 1.82, z], 1.0 * s, { turn: d.roll() * 6 }); k.put(s > .93 ? 'palm' : 'palm2', [x * .72, p + 1.82, z], .95 * s, { turn: d.roll() * 6 }); }
  k.put('crown', [0, p + 1.82, -1.0], 1.5, { last: true });
  return k;
}
