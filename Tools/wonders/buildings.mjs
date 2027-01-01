// Turns the seven finished buildings into one file for the game. Run: node buildings.mjs [folder with NAME.glb] [out file] [only these...]
//
// The buildings themselves are modelled in Blender (see models/README.md), which writes each of them as NAME.glb: every mesh once, with its colours and
// the shade of its hollows in the points, and where its copies stand. Here the meshes are sorted into the seven levels, those that always stand
// together become one shape, and every shape is made three times: for Macs, for tablets, and for phones and shadows. The plainer ones use the first
// points of the finest, so a device loads only as many points as it draws.
import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url'; import { MeshoptSimplifier as S, MeshoptEncoder as E } from 'meshoptimizer';

const here = path.dirname(fileURLToPath(import.meta.url)), from = process.argv[2] || path.join(here, 'models/out'), target = process.argv[3] || path.join(here, '../../App/Resources/Buildings.pack'), only = process.argv.slice(4);
await S.ready; await E.ready; const V = (p, k) => [p[k * 3], p[k * 3 + 1], p[k * 3 + 2]], clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));

/// How far a surface may move, in cells of the board, for a Mac, a tablet, and a phone: about a third of a pixel each, before the finished wonder.
const ERRORS = [.0022, .0045, .007];
/// What the shader has to know about a surface beyond its colour, roughness and metal. The same numbers stand in Built.metal.
const KIND = { plain: 0, brick: 1, glow: 2, water: 3, leaf: 4, marble: 5, rough: 6 };
const kind = m => {
  const n = m.name, x = m.extras || {};
  if (/^(pool|fall|foam|oil)$/.test(n)) return KIND.water; if (n === 'leaf') return KIND.leaf; if (x.tex === 'brick') return KIND.brick;
  if (x.glow > .5 || /^(lamp|lamp ?light|window light|inner light|warm pane|embers)$/.test(n)) return KIND.glow;
  return /marble/.test(x.tex) ? KIND.marble : /sandstone|rock/.test(x.tex) || /rock/.test(n) ? KIND.rough : KIND.plain;
};

/// For each building: its scale in the game, how far it reaches, and which level a mesh belongs to. Most carry the number of their level in their
/// name. `split`: a mesh that several levels build, by height: [level, up to this height] one after the other. `copies`: the same for the copies of a
/// mesh that stand on several floors, each of which goes up as a whole. `even`: large flat walls of blocks, on which the phone's plainest version would
/// show as dark corners, so phones draw the tablet's.
const words = (...l) => n => l.findIndex(r => r.test(n));
const numbered = n => +n[0] - 1;
const BUILDINGS = {
  // The pyramid itself is laid stone by stone (Worksite.swift). Here is what comes with it: 0 the platform, 1 the obelisks, 2 what appears at the
  // very end: the casing first (it comes down from the top), then the gate and its statues.
  giza: {
    scale: .94, shift: [0, 0, .80], skip: /^(core|people)/, whole: true, even: /^casing/,
    level: words(/^podium/, /^obelisk/, /^(stair|temple|lotus|door|flags|king|throne|sphinx|brazier|flame)/, /^casing/, /^(frieze|capstone)/),
  },
  babylon: { scale: .82, level: numbered, skip: /mist/, copies: [[/^2 (merlon|small lion)/, [[1, 4.5], [3, 9], [4, 99]]]] },
  ephesus: { scale: .86, level: numbered, copies: [[/^6 gable stag/, [[6, 4], [5, 99]]]] },
  olympia: {
    scale: .90,
    level: words(/^pool/, /^column/, /^nothing/, /^(throne|lion_head)/, /^nothing/, /^(zeus|hair|beard|brow|eye|skirt|sash|belt|brooch|bracers|sandals|key)/, /^(sceptre|thunderbolt|laurel|stem|tripods|fire)/),
    split: [[/^hall/, [[0, .56], [2, 9.05], [6, 99]]], [/^throne/, [[3, 5.35], [4, 99]]]],
  },
  halicarnassus: { scale: .92, level: n => /^flame/.test(n) ? (/00[23]/.test(n) ? 6 : 5) : numbered(n) },
  rhodes: { scale: .92, level: words(/^mole/, /^drum/, /^beacons/, /^legs/, /^torso/, /^arms/, /^head/) },
  alexandria: { scale: .88, level: numbered },
};

function read(file) {
  const b = fs.readFileSync(file), l = b.readUInt32LE(12), J = JSON.parse(b.subarray(20, 20 + l)), at = 28 + l, data = b.buffer.slice(b.byteOffset + at, b.byteOffset + b.length);
  const list = a => { const c = J.accessors[a], v = J.bufferViews[c.bufferView], T = { 5126: Float32Array, 5125: Uint32Array, 5121: Uint8Array }[c.componentType]; return new T(data, v.byteOffset, c.count * { SCALAR: 1, VEC3: 3, VEC4: 4 }[c.type]); };
  const meshes = J.meshes.map(m => ({ name: m.name, parts: m.primitives.map(p => ({ p: list(p.attributes.POSITION), n: list(p.attributes.NORMAL), c: list(p.attributes.COLOR_0), i: list(p.indices), m: J.materials[p.material] })), at: [] }));
  for (const n of J.nodes) meshes[n.mesh].at.push(n.matrix); return meshes;
}
const move = (m, p) => [0, 1, 2].map(r => m[r] * p[0] + m[4 + r] * p[1] + m[8 + r] * p[2] + m[12 + r]);
/// Normals go by the cofactors, which also holds for what is mirrored or stretched.
const lean = (m, n) => { const a = [0, 1, 2].map(c => [m[c * 4], m[c * 4 + 1], m[c * 4 + 2]]), x = (u, v) => [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], k = [x(a[1], a[2]), x(a[2], a[0]), x(a[0], a[1])], s = k[0][0] * a[0][0] + k[0][1] * a[0][1] + k[0][2] * a[0][2] < 0 ? -1 : 1, o = [0, 1, 2].map(r => s * (k[0][r] * n[0] + k[1][r] * n[1] + k[2][r] * n[2])), l = Math.hypot(...o) || 1; return o.map(v => v / l); };
const det = m => m[0] * (m[5] * m[10] - m[6] * m[9]) - m[4] * (m[1] * m[10] - m[2] * m[9]) + m[8] * (m[1] * m[6] - m[2] * m[5]);
/// A matrix as place, size and turns (first around z, then x, then y), or nothing when it cannot be written like that.
function undo(m) {
  const col = [0, 1, 2].map(c => [m[c * 4], m[c * 4 + 1], m[c * 4 + 2]]), size = col.map(c => Math.hypot(...c)); if (det(m) < 0) size[0] *= -1;
  const r = col.map((c, i) => c.map(v => v / size[i])), x = Math.asin(clamp(-r[2][1], -1, 1)), level = Math.abs(r[2][1]) > .9999;
  const y = level ? Math.atan2(-r[0][2], r[0][0]) : Math.atan2(r[2][0], r[2][2]), z = level ? 0 : Math.atan2(r[0][1], r[1][1]), t = [x, y, z], back = redo(m.slice(12, 15), size, t);
  return back.every((v, i) => Math.abs(v - m[i]) < 2e-3) ? { at: m.slice(12, 15), size, turn: t } : null;
}
function redo(at, s, [x, y, z]) {
  const mul = (a, b) => [0, 1, 2].map(c => [0, 1, 2].map(r => a[0][r] * b[c][0] + a[1][r] * b[c][1] + a[2][r] * b[c][2])), C = Math.cos, N = Math.sin;
  const m = mul(mul([[C(y), 0, -N(y)], [0, 1, 0], [N(y), 0, C(y)]], [[1, 0, 0], [0, C(x), N(x)], [0, -N(x), C(x)]]), [[C(z), N(z), 0], [-N(z), C(z), 0], [0, 0, 1]]); return [...m[0].map(v => v * s[0]), 0, ...m[1].map(v => v * s[1]), 0, ...m[2].map(v => v * s[2]), 0, ...at, 1];
}

/// Meshes that stand together, as one list of points and corners. `m` puts each into the space they share.
function join(list) {
  let n = 0, k = 0; for (const { mesh } of list) for (const q of mesh.parts) { n += q.p.length / 3; k += q.i.length; }
  const p = new Float32Array(n * 3), nor = new Float32Array(n * 3), look = new Uint8Array(n * 7), i = new Uint32Array(k); let a = 0, b = 0;
  for (const { mesh, m } of list) for (const q of mesh.parts) {
    const count = q.p.length / 3, r = q.m.pbrMetallicRoughness, x = q.m.extras || {}, tail = [r.roughnessFactor ?? 1, r.metallicFactor ?? 1, x.coat || 0].map(v => Math.round(clamp(v) * 255)).concat(kind(q.m)), isTurned = m && det(m) < 0, light = tail[3] === KIND.glow && q.m.emissiveFactor?.some(v => v > 0) ? q.m.emissiveFactor.map(v => Math.round(Math.sqrt(clamp(v)) * 255)) : null;
    for (let v = 0; v < count; v++) { const P = m ? move(m, V(q.p, v)) : V(q.p, v), N = m ? lean(m, V(q.n, v)) : V(q.n, v), c = q.c.subarray(v * 4, v * 4 + 3); p.set(P, (a + v) * 3); nor.set(N, (a + v) * 3); look.set([...(light || c), ...tail], (a + v) * 7); }
    for (let t = 0; t < q.i.length; t += 3) { const c = [q.i[t], q.i[t + 1], q.i[t + 2]].map(v => v + a); if (isTurned) c.reverse(); i.set(c, b); b += 3; } a += count;
  }
  return weld({ p, n: nor, look, i });
}
/// Points in the same place that look the same way and nearly alike become one; otherwise nothing around them could be simplified.
function weld({ p, n, look, i }) {
  const known = new Map(), to = new Uint32Array(p.length / 3), keep = [];
  for (let v = 0; v < to.length; v++) {
    const q = v * 7, k = `${Math.round(p[v * 3] * 5e3)},${Math.round(p[v * 3 + 1] * 5e3)},${Math.round(p[v * 3 + 2] * 5e3)},${Math.round(n[v * 3] * 6)},${Math.round(n[v * 3 + 1] * 6)},${Math.round(n[v * 3 + 2] * 6)},${look[q] >> 5},${look[q + 1] >> 5},${look[q + 2] >> 5},${look[q + 3]},${look[q + 4]},${look[q + 6]}`;
    let w = known.get(k); if (w === undefined) { known.set(k, w = keep.length); keep.push(v); } to[v] = w;
  }
  const P = new Float32Array(keep.length * 3), N = new Float32Array(keep.length * 3), L = new Uint8Array(keep.length * 7), I = []; keep.forEach((v, w) => { P.set(V(p, v), w * 3); N.set(V(n, v), w * 3); L.set(look.subarray(v * 7, v * 7 + 7), w * 7); });
  for (let t = 0; t < i.length; t += 3) { const [a, b, c] = [to[i[t]], to[i[t + 1]], to[i[t + 2]]]; if (a !== b && b !== c && c !== a) I.push(a, b, c); } return { p: P, n: N, look: L, i: new Uint32Array(I) };
}
/// Leaves are too small to be made plainer one by one. Tablets and phones draw every second or third of them, and those larger. What they grow on (the
/// trunk, or the dark heart of a bush) is no leaf: it stays as it is.
function thin(g, leaves, step, grow) {
  const n = g.p.length / 3, up = Int32Array.from({ length: n }, (_, v) => v), root = v => { while (up[v] !== v) v = up[v] = up[up[v]]; return v; }, places = new Map(), same = v => { const k = V(g.p, v).map(x => x.toFixed(4)).join(); if (!places.has(k)) places.set(k, v); return places.get(k); };
  for (const v of new Set(leaves)) up[root(v)] = root(same(v)); for (let t = 0; t < leaves.length; t += 3) { up[root(leaves[t])] = root(leaves[t + 1]); up[root(leaves[t + 1])] = root(leaves[t + 2]); }
  const whole = new Map(); for (const v of new Set(leaves)) { const r = root(v); if (!whole.has(r)) whole.set(r, []); whole.get(r).push(v); }
  const span = l => Math.hypot(...[0, 1, 2].map(a => { let lo = 9e9, hi = -9e9; for (const v of l) { lo = Math.min(lo, g.p[v * 3 + a]); hi = Math.max(hi, g.p[v * 3 + a]); } return hi - lo; })), large = span(leaves) * .3, moved = new Map(), P = [...g.p], N = [...g.n], L = [...g.look]; let k = 0;
  for (const [, list] of whole) { if (span(list) > large) { for (const v of list) moved.set(v, v); continue; } if (k++ % step) continue; const c = [0, 1, 2].map(a => list.reduce((s, v) => s + g.p[v * 3 + a], 0) / list.length); for (const v of list) { moved.set(v, P.length / 3); P.push(...V(g.p, v).map((x, a) => c[a] + (x - c[a]) * grow)); N.push(...V(g.n, v)); L.push(...g.look.subarray(v * 7, v * 7 + 7)); } }
  g.p = new Float32Array(P); g.n = new Float32Array(N); g.look = new Uint8Array(L); const out = []; for (let t = 0; t < leaves.length; t += 3) { const c = [0, 1, 2].map(j => moved.get(leaves[t + j])); if (c.every(v => v !== undefined)) out.push(...c); } return out;
}
/// Three ever plainer versions of a shape, whose points are sorted so that each uses the first ones of the list. `size`: how large it stands at most.
function plainer(g, size, isEven) {
  const isLeaf = t => g.look[g.i[t] * 7 + 6] === KIND.leaf, leaves = [], rest = []; for (let t = 0; t < g.i.length; t += 3) (isLeaf(t) ? leaves : rest).push(g.i[t], g.i[t + 1], g.i[t + 2]);
  const green = [leaves, [], []]; if (leaves.length) { green[1] = thin(g, leaves, 2, 1.35); green[2] = thin(g, leaves, 3, 1.6); }
  const n = g.p.length / 3, traits = new Float32Array(n * 7); for (let v = 0; v < n; v++) { traits.set(V(g.n, v), v * 7); for (let k = 0; k < 3; k++) traits[v * 7 + 3 + k] = g.look[v * 7 + k] / 255; traits[v * 7 + 6] = g.look[v * 7 + 6]; }
  const levels = []; let last = new Uint32Array(rest);
  for (const [k, e] of ERRORS.entries()) { const err = (isEven ? Math.min(e, ERRORS[1]) : e) / size, w = [err, err, err, err * 5, err * 5, err * 5, 1]; if (last.length) [last] = S.simplifyWithAttributes(last, g.p, 3, traits, 7, w, null, 0, err, ['ErrorAbsolute', 'Prune', 'Permissive']); levels.push(new Uint32Array([...last, ...green[k]])); }
  const order = new Int32Array(n).fill(-1), old = []; const out = [];
  for (const l of levels.toReversed()) { const i = l.length ? tidy(l, n) : l, j = new Uint32Array(i.length); for (let t = 0; t < i.length; t++) { const v = i[t]; if (order[v] < 0) { order[v] = old.length; old.push(v); } j[t] = order[v]; } out.unshift({ i: j, points: old.length }); }
  return { levels: out, old };
}
/// Triangles that share points follow each other, which spares the chip half the work on them.
function tidy(i, n) { const copy = new Uint32Array(i), [map] = E.reorderMesh(copy, true, true), back = new Uint32Array(n); for (let v = 0; v < n; v++) if (map[v] !== 0xffffffff) back[map[v]] = v; return copy.map(v => back[v]); }

function build(name, b) {
  const meshes = read(path.join(from, name + '.glb')), s = b.scale, shift = b.shift || [0, 0, 0], shapes = [], pieces = [], fires = [], groups = new Map();
  const into = m => { const o = m.map((v, i) => i % 4 < 3 ? v * s : v); for (let k = 0; k < 3; k++) o[12 + k] = (m[12 + k] + shift[k]) * s; return o; };
  const floors = meshes.flatMap(m => {
    const f = b.copies?.find(([r]) => r.test(m.name))?.[1]; if (!f) return [m];
    return f.map(([level, to], k) => ({ ...m, floor: level, at: m.at.filter(t => t[13] <= to && t[13] > (f[k - 1]?.[1] ?? -99)) })).filter(q => q.at.length);
  });
  for (const m of floors) {
    if (b.skip?.test(m.name)) continue; const split = b.split?.find(([r]) => r.test(m.name))?.[1], level = split ? null : m.floor ?? b.level(m.name); if (!split && !(level >= 0 && level < 7)) throw new Error(`${name}: which level does "${m.name}" belong to?`); m.at = m.at.map(into);
    if (m.parts.every(q => q.m.extras?.fire || /^(fire|flame)$/.test(q.m.name))) { // the game lights its own fires
      for (const t of m.at) { const lo = [9e9, 9e9, 9e9], hi = [-9e9, -9e9, -9e9]; for (const q of m.parts) for (let v = 0; v < q.p.length / 3; v++) move(t, V(q.p, v)).forEach((x, k) => { lo[k] = Math.min(lo[k], x); hi[k] = Math.max(hi[k], x); }); fires.push({ stage: level, at: [(lo[0] + hi[0]) / 2, lo[1] + .02, (lo[2] + hi[2]) / 2], size: (hi[1] - lo[1]) / 1.25 }); } continue;
    }
    const single = m.at.length === 1, key = single ? `${split ? m.name.split(' ')[0] : level}` : `${level} ${m.at.map(t => t.map(v => v.toFixed(3)).join()).join(';')}`;
    if (!groups.has(key)) groups.set(key, { name: `${name} ${single && split ? m.name.split(' ')[0] : m.name}`, level, split, single, list: [], at: m.at }); groups.get(key).list.push(m);
  }
  const box = [[9e9, 9e9, 9e9], [-9e9, -9e9, -9e9]], tell = [0, 0, 0], used = new Set();
  for (const g of groups.values()) {
    // what stands in one place only is stored where it stands; copies are stored once, in the space of the model
    const joined = join(g.list.map(mesh => ({ mesh, m: g.single ? mesh.at[0] : null }))), places = g.single ? [{ at: [0, 0, 0], size: [1, 1, 1], turn: [0, 0, 0] }] : g.at.map(undo);
    if (places.some(p => !p)) throw new Error(`${name}: "${g.name}" stands askew`);
    const size = Math.max(...places.flatMap(p => p.size.map(Math.abs))), { levels, old } = plainer(joined, size, b.even?.test(g.list[0].name)), lo = [9e9, 9e9, 9e9], hi = [-9e9, -9e9, -9e9]; if (!levels[0].i.length) { console.log('   nothing left of', g.name); continue; }
    for (const v of old) V(joined.p, v).forEach((x, k) => { lo[k] = Math.min(lo[k], x); hi[k] = Math.max(hi[k], x); });
    let id = g.name.replace(/\.\d+$/, ''); while (used.has(id)) id += '+'; used.add(id); levels.forEach((l, k) => tell[k] += l.i.length / 3 * places.length);
    const shape = shapes.push({ name: id, joined, levels, old, lo, hi }) - 1, high = hi[1] - lo[1];
    for (const p of places) { for (let c = 0; c < 8; c++) move(redo(p.at, p.size, p.turn), [0, 1, 2].map(k => (c >> k & 1 ? hi : lo)[k])).forEach((x, k) => { box[0][k] = Math.min(box[0][k], x); box[1][k] = Math.max(box[1][k], x); }); }
    if (g.single && !b.whole) { let a = lo[1]; for (const [level, to] of g.split || [[g.level, 99]]) { const z = Math.min(to * s, hi[1]); if (z > a) pieces.push({ stage: level, shape, ...places[0], rise: [(a - lo[1]) / high, (z - lo[1]) / high], base: a, high: z - a }); a = z; } }
    else for (const p of places) { const m = redo(p.at, p.size, p.turn), low = Math.min(...Array.from({ length: 8 }, (_, c) => move(m, [0, 1, 2].map(k => (c >> k & 1 ? hi : lo)[k]))[1])); pieces.push({ stage: g.level, shape, ...p, base: low }); }
  }
  // what is built as one mesh rises in courses: as many as it takes for every block of the level to become something
  const all = []; for (let level = 0; level < 7; level++) {
    const own = pieces.filter(p => p.stage === level), rising = own.filter(p => p.rise), tall = rising.reduce((n, p) => n + p.high, 0), wanted = Math.max(40 - (own.length - rising.length), 0), list = own.filter(p => !p.rise);
    for (const p of rising) { const n = Math.max(3, Math.ceil(p.high / .22), Math.ceil(wanted * p.high / tall)), [a, b] = p.rise; for (let i = 0; i < n; i++) list.push({ ...p, part: [a + (b - a) * i / n, a + (b - a) * (i + 1) / n], base: p.base + p.high * i / n }); }
    list.sort((p, q) => Math.round(p.base * 5) - Math.round(q.base * 5) || p.shape - q.shape || p.at[2] - q.at[2] || p.at[0] - q.at[0] || p.base - q.base); all.push(...list);
  }
  if (!b.whole) all.at(-1).last = true;
  const plan = { name, top: box[1][1], half: Math.max(-box[0][0], box[1][0]), front: box[1][2], pieces: all, fires };
  console.log(name.padEnd(14), `${shapes.length} shapes, ${all.length} pieces`, 'levels', [0, 1, 2, 3, 4, 5, 6].map(l => all.filter(p => p.stage === l).length).join(' '), ' triangles for Mac, tablet, phone', tell.join(' '), ' box', box.map(v => v.map(x => x.toFixed(2)).join(' ')).join(' to '), ` fires ${fires.map(f => `${f.stage}:${f.size.toFixed(2)}`).join(' ')}`);
  return { shapes, plan };
}

const out = []; let size = 0; const w = b => { out.push(b); size += b.length; }, pad = () => { while (size % 4) w(Buffer.from([0])); };
const u32 = (...v) => w(Buffer.from(new Uint32Array(v).buffer)), f32 = (...v) => w(Buffer.from(new Float32Array(v).buffer)), text = t => { const b = Buffer.from(t); u32(b.length); w(b); pad(); };
const made = Object.entries(BUILDINGS).filter(([n]) => !only.length || only.includes(n)).map(([n, b]) => build(n, b)), count = made.reduce((n, m) => n + m.shapes.length, 0);
u32(0x32444E57, count, made.length); // "WND2"
for (const { shapes } of made) for (const s of shapes) {
  const n = s.old.length, b = Buffer.alloc(n * 16); text(s.name); f32(...s.lo, ...s.hi);
  for (const l of s.levels) u32(l.points, l.i.length);
  // 16 bytes to a point, as the shader reads them: place (shares of the box), kind and glaze; normal and roughness; colour (square roots) and metal
  s.old.forEach((v, k) => {
    const o = k * 16; V(s.joined.p, v).forEach((x, j) => b.writeUInt16LE(Math.round(clamp((x - s.lo[j]) / (s.hi[j] - s.lo[j] || 1)) * 65535), o + j * 2)); const [r, g, bl, rough, metal, coat, kind] = s.joined.look.subarray(v * 7, v * 7 + 7);
    b[o + 6] = kind; b[o + 7] = coat; V(s.joined.n, v).forEach((x, j) => b.writeInt8(Math.round(clamp(x, -1, 1) * 127), o + 8 + j)); b[o + 11] = rough; b[o + 12] = r; b[o + 13] = g; b[o + 14] = bl; b[o + 15] = metal;
  }); w(b); for (const l of s.levels) { w(Buffer.from((l.points > 65536 ? l.i : new Uint16Array(l.i)).buffer)); pad(); }
}
let first = 0; for (const { shapes, plan: p } of made) {
  text(p.name); f32(p.top, p.half, p.front); u32(p.pieces.length, p.fires.length); for (const f of p.fires) { u32(f.stage); f32(...f.at, f.size); }
  for (const q of p.pieces) { const all = [...q.at, ...q.size, ...q.turn, ...(q.part || [0, 0])]; if (!all.every(Number.isFinite)) throw new Error(`${p.name}: a number that is none`); u32(q.stage | (q.part ? 1 << 8 : 0) | (q.last ? 1 << 9 : 0), q.shape + first); f32(...all); } first += shapes.length;
}
fs.writeFileSync(target, Buffer.concat(out)); console.log('shapes', count, ' file', (size / 1e6).toFixed(2), 'MB');
