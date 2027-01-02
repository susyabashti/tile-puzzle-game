// The parts that wonders are put together from. Stone parts take their colour and grain from the piece; painted parts carry their own.
import { abs, clamp, cos, dice, max, min, mix, mix3, noise, PI, pow, scale, sin, TAU, unit, cross, sub, add } from './math.mjs';
import { SCENERY } from './scenery.mjs';
import { STATUES } from './statues.mjs';
import { BRONZE, GOLD, LAPIS, MARBLE, POMPEII, RED, ROPE, TURQ, WHITE, WOOD } from './paint.mjs';
import { bar, box, crisp, facets, globe, lathe, ring, rod, Shape, sheet } from './mesh.mjs';

const stone = f => ({ make: () => { const g = f(); return { p: g.p, n: g.n, i: g.i }; } });
const painted = (f, slow = false) => ({ make: () => f(new Shape()), slow, source: f.toString() });
/// Several plain solids as one stone part.
const join = l => { const o = { p: [], n: [], i: [] }; for (const g of l) { const f = o.p.length / 3; for (const v of g.p) o.p.push(v); for (const v of g.n) o.n.push(v); for (const v of g.i) o.i.push(v + f); } return o; };
export const move = (g, at = [0, 0, 0], turn = [0, 0, 0], size = 1) => { const s = new Shape().add(g, { at, turn, size }); return { p: s.p, n: s.n, i: s.i }; };
/// A box with one bevel, for parts that are made of many.
export function brick(w, h, d, r = .012, at = [0, 0, 0]) {
  const g = { p: [], n: [], i: [] }, H = [w / 2, h / 2, d / 2], R = H.map(q => min(r, q * .8));
  for (let a = 0; a < 3; a++) for (const s of [-1, 1]) { const u = (a + 1) % 3, v = (a + 2) % 3, f = g.p.length / 3, A = [-H[u], -H[u] + R[u], H[u] - R[u], H[u]], B = [-H[v], -H[v] + R[v], H[v] - R[v], H[v]];
    A.forEach((x, i) => B.forEach((y, j) => { const p = [0, 0, 0], n = [0, 0, 0], ex = i === 0 ? -1 : i === 3 ? 1 : 0, ey = j === 0 ? -1 : j === 3 ? 1 : 0; p[a] = s * (H[a] - (ex || ey ? R[a] * .5 : 0)); p[u] = x; p[v] = y; n[a] = s; n[u] = ex * .8; n[v] = ey * .8; g.p.push(p[0] + at[0], p[1] + at[1], p[2] + at[2]); g.n.push(...unit(n)); }));
    for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) { const q = f + i * 4 + j; g.i.push(...(s > 0 ? [q, q + 4, q + 5, q, q + 5, q + 1] : [q, q + 5, q + 4, q, q + 1, q + 5])); } }
  return g;
}

const round4 = v => Math.round(v);

// ---------- leaves ----------
/// One pointed leaf folded along its middle, laid out from `at` along `d`, its face towards `n`.
function leaf(s, at, d, n, l, w, c) { const e = unit(d), x = unit(cross(e, n)), m = unit(cross(x, e)), tip = add(at, e, l), mid = add(add(at, e, l * .42), m, -w * .22), a = add(add(at, e, l * .42), x, w), b = add(add(at, e, l * .42), x, -w), f = s.count, nn = [unit(add(m, x, -.35)), unit(add(m, x, .35))]; for (const [p, q, k] of [[at, nn[0], .7], [a, nn[0], 1], [tip, nn[0], 1.15], [mid, nn[0], .8], [at, nn[1], .7], [b, nn[1], 1], [tip, nn[1], 1.15], [mid, nn[1], .8]]) { s.p.push(...p); s.n.push(...q); s.c.push(c[0] * k * k, c[1] * k, c[2] * k); s.f.push(.52, 0); } s.i.push(f, f + 1, f + 3, f + 3, f + 1, f + 2, f + 4, f + 7, f + 5, f + 7, f + 6, f + 5); }
/// A date palm of height one and a half or so: ringed trunk, drooping feathered fronds, dates.
function palm(s, seed, h, lean) {
  const d = dice(seed), rings = 18, bark = [.56, .34, .165], at = u => [lean * u * u, h * u, 0];
  for (let i = 0; i < rings; i++) { const u = i / rings, w = .062 - .022 * u + (i === 0 ? .02 : 0), k = d.range(.72, 1.15), v = h / rings * 1.25; s.add(lathe([[.92, 0], [1.02, .55], [1.17, .95], [.95, 1]], 8), { at: at(u), turn: [0, d.roll() * 6, -2 * lean * u / h], size: [w, v, w] }, q => scale(bark, k * mix(.66, 1.12, q[1])), .95); }
  const top = at(1); for (let i = 0; i < 3; i++) { const a = d.roll() * TAU; for (let j = 0; j < 14; j++) { const q = [top[0] + cos(a) * .09 + d.range(-.03, .03), top[1] - .10 - d.roll() * .09, sin(a) * .09 + d.range(-.03, .03)]; s.add(globe(6, 4), { at: q, size: [.013, .018, .013] }, mix3([.62, .17, .025], [.90, .46, .05], d.roll()), .4); } }
  const fronds = 21; for (let f = 0; f < fronds; f++) { const a = f * 2.39996 + d.range(-.2, .2), up = mix(1.25, -.10, f / fronds) + d.range(-.1, .1), l = .62 * d.range(.85, 1.12), dx = cos(a), dz = sin(a), rib = u => { const r = l * sin(u * 1.35) * .92, y = l * (up * u - (.55 + max(up, 0) * .75) * u * u); return [top[0] + dx * r, top[1] + .02 + y, dz * r]; }, n = 21, shade = d.range(.78, 1.2);
    for (let k = 0; k < 6; k++) s.add(bar(rib(k / 6), rib((k + 1) / 6), .009 * (1 - k / 7), .009 * (1 - (k + 1) / 7), 5), {}, [.42, .44, .09], .7);
    for (let k = 1; k < n; k++) { const u = k / n, p = rib(u), q = rib(min(u + .06, 1.05)), al = unit(sub(q, p)), long = .17 * sin(PI * min(1, u * .84 + .14)) * d.range(.9, 1.1); for (const e of [-1, 1]) { const o = unit(add(add(scale([-dz, 0, dx], e), al, .9), [0, -1, 0], .38 + .3 * u)), c = scale(mix3([.050, .23, .040], [.31, .45, .060], u * .6 + .3 * d.roll()), shade); leaf(s, p, o, unit(add([0, 1, 0], al, -.3)), long, .012, c); } } }
  return s;
}

// ---------- ornaments ----------
const rosette = (s, at, r, turn = [0, 0, 0], petals = 10, c = WHITE) => { for (let k = 0; k < petals; k++) { const a = k / petals * TAU, x = cos(a) * r * .62, y = sin(a) * r * .62; const [Y, P] = [turn[1], 0]; void P; s.add(globe(6, 4), { at: [at[0] + x * cos(Y), at[1] + y, at[2] - x * sin(Y)], turn: [0, Y, a], size: [r * .38, r * .17, r * .13] }, c, .35); } s.add(globe(10, 6), { at, turn, size: [r * .26, r * .26, r * .2] }, GOLD, .25, 1); };

const STAG = s => { const b = (a, c, r1, r2 = r1) => s.add(bar(a, c, r1, r2, 9), {}, BRONZE, .28, 1); s.add(globe(18, 12), { at: [0, .60, 0], size: [.115, .125, .27] }, BRONZE, .28, 1); b([0, .64, .18], [0, .92, .32], .085, .05); s.add(globe(14, 10), { at: [0, .97, .37], size: [.05, .055, .09] }, BRONZE, .28, 1); s.add(globe(10, 8), { at: [0, .945, .455], size: [.028, .03, .035] }, BRONZE, .28, 1); for (const x of [-1, 1]) { b([x * .07, .56, .17], [x * .075, .30, .19], .045, .024); b([x * .075, .30, .19], [x * .075, .02, .17], .022, .018); b([x * .075, .56, -.18], [x * .08, .32, -.13], .058, .028); b([x * .08, .32, -.13], [x * .08, .20, -.22], .026, .019); b([x * .08, .20, -.22], [x * .08, .02, -.19], .019, .018); s.add(sheet(2, 4, (u, v) => [x * (.03 + v * .09), 1.0 + v * .04 + (u - .5) * .05 * (1 - v), .32]), {}, BRONZE, .3, 1); let p = [x * .025, 1.02, .34]; for (const [dx, dy, dz, tx, ty] of [[.05, .12, -.06, .02, .11], [.07, .12, -.03, -.02, .12], [.03, .13, .02, .08, .05]]) { const q = [p[0] + x * dx, p[1] + dy, p[2] + dz]; b(p, q, .014, .011); b(q, [q[0] + x * tx, q[1] + ty, q[2] + .06], .010, .004); p = q; } } return s; };

export const SHAPES = {
  ...STATUES, ...SCENERY,
  // plain masonry
  block: stone(() => box(1, 1, 1, .045)),
  slab: stone(() => box(1, 1, 1, .014)),
  hip: stone(() => { const g = facets(lathe([[0, 0], [Math.SQRT1_2, 0], [0, 1]], 4)); return move(g, [0, 0, 0], [0, PI / 4, 0]); }),

  frieze: painted(s => { s.add(brick(1, .24, .07), { at: [0, .12, 0] }, LAPIS, .22); for (const y of [.012, .228]) s.add(brick(1, .026, .094, .006), { at: [0, y, 0] }, GOLD, .24, 1); for (const x of [-.25, .25]) rosette(s, [x, .12, .040], .080); for (const x of [-.5, 0, .5]) s.add(brick(abs(x) === .5 ? .02 : .034, .16, .085, .006), { at: [x * .98, .12, 0] }, TURQ, .2); return s; }),
  merlon: stone(() => join([brick(1, .34, .34, .02, [0, .17, 0]), brick(.68, .33, .34, .02, [0, .505, 0]), brick(.36, .33, .34, .02, [0, .835, 0])])),
  step: stone(() => box(1, 1, 1, .02)),
  palm: painted(s => palm(s, 3, 1.25, .12)), palm2: painted(s => palm(s, 8, 1.0, -.16)),
  // Greek building
  flutes: stone(() => { const n = 22, k = 6, pts = []; for (let i = 0; i < n; i++) for (let j = 0; j < k; j++) { const u = j / k, a = (i + u) / n * TAU, r = .5 * (1 - .085 * Math.sqrt(max(0, 1 - (2 * u - 1) ** 2))); pts.push([r, a]); } const m = pts.length; return sheet(m, 3, (u, v) => { const [r, a] = pts[Math.round(u * m) % m], y = [0, .012, .988, 1][Math.round(v * 3)], q = y === 0 || y === 1 ? .985 : 1; return [cos(a) * r * q, y, -sin(a) * r * q]; }, true); }),
  base: painted(s => { s.add(box(1, .20, 1, .03, true), {}, MARBLE, .5); s.add(lathe(crisp([[0, .2, 0], [.49, .20], [.50, .26], [.49, .33], [.45, .37], [.40, .40], [.375, .47], [.385, .54], [.42, .57], [.45, .62], [.455, .69], [.43, .75], [.39, .78], [.38, 1], [0, 1, 0]]), 32), {}, q => q[1] > .395 && q[1] < .565 ? [...LAPIS, .3] : q[1] > .565 && q[1] < .765 ? [...GOLD, .24, 1] : [...MARBLE, .5]); return s; }),
  ionic: painted(s => { // cushion, egg band, volutes at both faces, abacus: one wide, half as high; blue and gold where the light has to find it
    const put = (g, at, turn = [0, 0, 0], size = 1, c = WHITE, r = .45, m = 0) => s.add(g, { at, turn, size }, c, r, m); s.add(lathe(crisp([[0, 0, 0], [.36, 0], [.375, .03], [.36, .06], [.36, .09], [.44, .20], [.44, .24], [0, .24, 0]]), 32), {}, q => q[1] < .075 ? [...GOLD, .24, 1] : [...POMPEII, .45]); put(box(.98, .16, .62, .03, true), [0, .22, 0]); put(brick(.94, .09, .90, .02), [0, .445, 0], [0, 0, 0], 1, LAPIS, .35); put(brick(.97, .028, .93, .008), [0, .478, 0], [0, 0, 0], 1, GOLD, .24, 1);
    for (const z of [-1, 1]) for (const x of [-1, 1]) { const spiral = u => { const a = u * 2.6 * TAU, r = .185 * pow(1 - u, .9) + .02; return [x * (.335 + .0 * u) + x * -cos(a) * r * -1, .205 + sin(a) * r * -1]; }; const pts = Array.from({ length: 48 }, (_, i) => spiral(i / 47)); s.add(sheet(47, 5, (u, v) => { const [px, py] = pts[Math.round(u * 47)], b = v * TAU, r = .034 * (1 - .5 * u); return [px + cos(b) * r, py + sin(b) * r, z * (.335 + .010 + .022 * abs(sin(b)))]; }), {}, GOLD, .24, 1); put(rod(.19, .19, .05, 24), [x * .335, .205, z * .30 - .025], [PI / 2, 0, 0], 1, LAPIS, .35); put(globe(10, 6), [x * .335, .205, z * .345], [0, 0, 0], .042, RED, .35); }
    for (const x of [-1, 1]) put(lathe([[.19, -.30], [.15, -.12], [.125, 0], [.15, .12], [.19, .30]], 18), [x * .335, .205, 0], [PI / 2, 0, 0]);
    for (let i = 0; i < 16; i++) { const a = i / 16 * TAU; put(globe(6, 5), [cos(a) * .405, .145, sin(a) * .405], [0, 0, 0], [.055, .065, .055]); } return s; }),
  doric: painted(s => { s.add(lathe(crisp([[0, 0, 0], [.375, 0], [.375, .03], [.392, .04], [.38, .05], [.392, .07], [.38, .08], [.40, .10], [.475, .24], [.49, .30], [.47, .34], [0, .34, 0]]), 36, (a, y) => y > .02 && y < .09 ? 1.02 : 1), {}, q => q[1] < .028 ? [...RED, .4] : q[1] < .095 ? [...GOLD, .24, 1] : [...WHITE, .45]); s.add(box(1, .17, 1, .02, true), { at: [0, .33, 0] }, LAPIS, .35); s.add(brick(1.04, .035, 1.04, .010), { at: [0, .485, 0] }, GOLD, .24, 1); for (const [x, z, a] of [[0, 1, 0], [1, 0, PI / 2], [-1, 0, -PI / 2]]) for (const u of [-.3, 0, .3]) s.add(globe(8, 5), { at: [x * .5 + (x ? 0 : u), .405, z * .5 + (z ? 0 : u)], turn: [0, a, 0], size: [.052, .052, .022] }, u ? WHITE : GOLD, .3, u ? 0 : 1); return s; }),

  stag: painted(s => STAG(s)),

  // Alexandria
  boulder: stone(() => { const g = globe(14, 9); for (let i = 0; i < g.p.length; i += 3) { const [x, y, z] = [g.p[i], g.p[i + 1], g.p[i + 2]], k = .5 * (.72 + .55 * noise(x * 1.7 + 3, y * 1.7, z * 1.7) + .14 * noise(x * 5, y * 5, z * 5)); g.p[i] = x * k; g.p[i + 1] = y * k; g.p[i + 2] = z * k; } return facets(g); }),
  boulder2: stone(() => { const g = globe(12, 8); for (let i = 0; i < g.p.length; i += 3) { const [x, y, z] = [g.p[i], g.p[i + 1], g.p[i + 2]], k = .5 * (.66 + .7 * noise(x * 1.5 + 9, y * 1.5 + 4, z * 1.5)); g.p[i] = x * k; g.p[i + 1] = y * k; g.p[i + 2] = z * k; } return facets(g); }),
  dome: painted(s => { s.add(lathe(crisp([[0, 0, 0], [1.10, 0], [1.10, .10], [1.0, .12], [1.0, .20], [.97, .36], [.88, .55], [.72, .72], [.50, .85], [.25, .92], [.16, .93], [.16, 1.02], [.10, 1.06], [0, 1.06, 0]]), 48, (a, y) => y > .2 && y < .9 ? 1 - .018 * abs(sin(a * 8)) : 1), {}, q => q[1] < .20 ? [...LAPIS, .3, 0] : [...GOLD, .22, 1]); return s; }),

  // The crane that lifts the blocks. Its mast stands on the ground, its beam turns on top of the mast.
  craneMast: painted(s => {
    const top = 3.1, foot = .86, w = WOOD, dark = [.24, .115, .050], at = (x, z, y) => { const k = mix(foot, .27, y / top); return [x * k, y, z * k]; };
    for (const x of [-1, 1]) for (const z of [-1, 1]) { s.add(bar(at(x, z, 0), at(x, z, top), .085, .070, 12), {}, w, .7); s.add(box(.34, .10, .34, .02, true), { at: [x * foot, 0, z * foot] }, dark, .8); for (const y of [.55, 1.55, 2.55]) for (let i = 0; i < 3; i++) s.add(ring(.088, .013, 14, 5), { at: add(at(x, z, y), [0, i * .026, 0]), turn: [PI / 2, 0, 0] }, ROPE, .95); }
    for (const [y0, y1] of [[.55, 1.55], [1.55, 2.55]]) for (const [a, b] of [[[-1, 1], [1, 1]], [[1, 1], [1, -1]], [[1, -1], [-1, -1]], [[-1, -1], [-1, 1]]]) { s.add(bar(at(...a, y0), at(...b, y0), .045, .045, 9), {}, w, .7); s.add(bar(at(...a, y0), at(...b, y1), .036, .036, 8), {}, scale(w, 1.15), .7); }
    for (const [a, b] of [[[-1, 1], [1, 1]], [[1, 1], [1, -1]], [[1, -1], [-1, -1]], [[-1, -1], [-1, 1]]]) s.add(bar(at(...a, 2.55), at(...b, 2.55), .045, .045, 9), {}, w, .7);
    s.add(box(.86, .12, .86, .03), { at: [0, top, 0] }, dark, .7); s.add(lathe(crisp([[0, 0, 0], [.34, 0], [.34, .07], [.12, .08], [.12, .16], [0, .16, 0]]), 26), { at: [0, top + .05, 0] }, BRONZE, .35, 1); return s; }),
  // Its beam: it lies along y from the pivot at 0 to the pulley at 12, with a load of stone at the short end.
  craneBeam: painted(s => {
    const n = 17, side = y => mix(.27, .085, clamp(y / 12)), w = [.48, .25, .095]; for (const x of [-1, 1]) { s.add(bar([x * .30, -2.7, 0], [x * .27, 0, 0], .085, .10, 12), {}, w, .7); s.add(bar([x * .27, 0, 0], [x * .085, 12, 0], .10, .058, 12), {}, w, .7); }
    for (let i = 0; i < n; i++) { const y = .45 + i * 11 / n, a = side(y) + .07; s.add(bar([-a, y, 0], [a, y, 0], .032, .032, 8), {}, scale(w, 1.2), .7); for (const x of [-1, 1]) for (let k = 0; k < 2; k++) s.add(ring(mix(.105, .063, y / 12), .012, 12, 5), { at: [x * side(y), y + (k - .5) * .045, 0], turn: [PI / 2, 0, 0] }, ROPE, .95); }
    s.add(rod(.055, .055, .86, 14), { at: [-.43, 0, 0], turn: [0, 0, -PI / 2] }, BRONZE, .35, 1); s.add(box(.72, .62, .56, .05), { at: [0, -2.45, 0] }, [.80, .62, .38], .95); for (const y of [-2.62, -2.30]) for (let k = 0; k < 3; k++) s.add(box(.76, .022, .60, .008), { at: [0, y + k * .03, 0] }, ROPE, .95);
    s.add(lathe(crisp([[0, -.05, 0], [.20, -.05], [.20, -.035], [.15, -.02], [.15, .02], [.20, .035], [.20, .05], [0, .05, 0]]), 26), { at: [0, 12, .0], turn: [0, 0, PI / 2] }, [.32, .155, .065], .6); s.add(rod(.03, .03, .34, 10), { at: [-.17, 12, 0], turn: [0, 0, -PI / 2] }, BRONZE, .35, 1); return s; }),
  // The wheel turns about z, its middle at 0; a man walks inside it.
  craneWheel: painted(s => {
    const w = [.52, .28, .110]; for (const z of [-.36, .36]) { s.add(sheet(56, 4, (u, v) => { const a = u * TAU, q = [[.93, -.035], [1.05, -.035], [1.05, .035], [.93, .035], [.93, -.035]][round4(v * 4)]; return [cos(a) * q[0], sin(a) * q[0], z + q[1]]; }), {}, w, .7); for (let i = 0; i < 8; i++) { const a = i / 8 * TAU + .2; s.add(bar([cos(a) * .10, sin(a) * .10, z], [cos(a) * .95, sin(a) * .95, z], .038, .034, 8), {}, scale(w, .85), .7); } s.add(lathe(crisp([[0, -.05, 0], [.17, -.05], [.17, .05], [0, .05, 0]]), 20), { at: [0, 0, z], turn: [PI / 2, 0, 0] }, BRONZE, .35, 1); }
    for (let i = 0; i < 36; i++) { const a = i / 36 * TAU; s.add(brick(.030, .125, .70, .006), { at: [cos(a) * .955, sin(a) * .955, 0], turn: [0, 0, a] }, i % 3 ? scale(w, 1.15) : scale(w, .9), .75); } return s; }),
  // What the wheel hangs in, and the drum that the rope runs onto: the axle is at 1.06, along z.
  craneAxle: painted(s => { for (const z of [-.62, .62]) { for (const x of [-1, 1]) s.add(bar([x * .52, 0, z], [x * .05, 1.16, z], .060, .052, 10), {}, WOOD, .7); s.add(bar([-.40, .28, z], [.40, .28, z], .04, .04, 8), {}, WOOD, .7); s.add(box(.24, .14, .16, .02), { at: [0, 1.06, z] }, [.24, .115, .050], .7); } for (const z of [-.96, .32]) s.add(rod(.05, .05, z < 0 ? .64 : .38, 14), { at: [0, 1.06, z], turn: [PI / 2, 0, 0] }, BRONZE, .35, 1); s.add(rod(.12, .12, .26, 18), { at: [0, 1.06, -.96], turn: [PI / 2, 0, 0] }, WOOD, .7); for (let i = 0; i < 7; i++) s.add(ring(.125, .018, 20, 6), { at: [0, 1.06, -.93 + i * .033] }, ROPE, .95); return s; }),
  // The tray for the blocks: its floor is at .10.
  craneTray: painted(s => { const w = [.56, .32, .130]; for (let i = 0; i < 6; i++) s.add(brick(.205, .045, 1.10, .008), { at: [(i - 2.5) * .213, .0775, 0] }, scale(w, i % 2 ? 1 : 1.18), .8); for (const z of [-.40, 0, .40]) s.add(box(1.36, .055, .09, .012, true), { at: [0, 0, z] }, scale(w, .8), .8); for (const x of [-1, 1]) for (const z of [-1, 1]) { s.add(ring(.040, .012, 14, 6), { at: [x * .60, .14, z * .48], turn: [0, PI / 4, 0] }, BRONZE, .35, 1); } for (const z of [-.545, .545]) s.add(box(1.30, .05, .05, .01, true), { at: [0, .10, z] }, w, .8); return s; }),
  craneHook: painted(s => { const iron = [.16, .15, .15]; s.add(box(.15, .24, .10, .02, true), { at: [0, .10, 0] }, [.32, .155, .065], .6); s.add(ring(.07, .020, 18, 7), { at: [0, .36, 0] }, iron, .4, 1); s.add(ring(.075, .022, 20, 8, TAU * .78), { at: [0, .03, 0], turn: [0, 0, -PI * .95] }, iron, .4, 1); return s; }),
  // A piece of rope one unit long and one thick, along y.
  rope: painted(s => { s.add(rod(.5, .5, 1, 8), {}, ROPE, .95); return s; }),
};
/// What the yard needs besides the wonder itself.
export const YARD = ['craneMast', 'craneBeam', 'craneWheel', 'craneAxle', 'craneTray', 'craneHook', 'rope', 'block', 'slab'];
