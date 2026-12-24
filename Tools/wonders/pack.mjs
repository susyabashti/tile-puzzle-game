// Models every shape and every plan and writes them into one file for the game. Run: node pack.mjs [out file] [only these wonders...]
import { spawn } from 'child_process'; import crypto from 'crypto'; import fs from 'fs'; import os from 'os'; import path from 'path'; import { fileURLToPath } from 'url';
import { Shape } from './mesh.mjs'; import { SHAPES, YARD } from './shapes.mjs'; import { STUFF, STUFFS } from './plan.mjs'; import { PLANS } from './plans.mjs';

const here = path.dirname(fileURLToPath(import.meta.url)), target = process.argv[2] || path.join(here, '../../App/Resources/Wonders.pack'), only = process.argv.slice(3);
const cache = path.join(here, '.cache'); fs.mkdirSync(cache, { recursive: true });
const clampTo = (v, a, b) => Math.min(b, Math.max(a, v));

const plans = Object.entries(PLANS).filter(([n]) => !only.length || only.includes(n)).map(([n, f]) => { const p = f(); p.name = n; return p; });
const names = [...new Set([...plans.flatMap(p => p.pieces.map(q => q.shape)), ...YARD])], shapes = [];
const base = ['math.mjs', 'mesh.mjs', 'body.mjs'].map(f => fs.readFileSync(path.join(here, f), 'utf8')).join('');
const kept = n => { const s = SHAPES[n]; if (!s) throw new Error('no shape called ' + n); return path.join(cache, `${n}-${crypto.createHash('sha1').update(base + (s.source || '') + s.make.toString() + n).digest('hex').slice(0, 16)}.json`); };
const made = n => { const g = SHAPES[n].make(); return { p: g.p, n: g.n, c: g.c, f: g.f, i: g.i }; };
if (process.env.CARVE) { // one sculpture, in a process of its own
  const n = process.env.CARVE, t = Date.now(), g = made(n); fs.writeFileSync(kept(n), JSON.stringify(g)); console.log(n.padEnd(18), g.p.length / 3, 'points', g.i.length / 3, 'triangles', ((Date.now() - t) / 1000).toFixed(1) + ' s'); process.exit();
}
{ const todo = names.filter(n => SHAPES[n].slow && !fs.existsSync(kept(n))).reverse(); await Promise.all(Array.from({ length: Math.min(os.cpus().length, todo.length) }, async () => { while (todo.length) { const n = todo.shift(); await new Promise((yes, no) => spawn(process.execPath, [fileURLToPath(import.meta.url)], { env: { ...process.env, CARVE: n }, stdio: 'inherit' }).on('exit', c => c ? no(new Error('could not carve ' + n)) : yes())); } })); }
for (const n of names) shapes.push({ name: n, ...(SHAPES[n].slow ? JSON.parse(fs.readFileSync(kept(n))) : made(n)) });

const out = []; let size = 0; const w = b => { out.push(b); size += b.length; }, pad = () => { while (size % 4) w(Buffer.from([0])); };
const u32 = (...v) => w(Buffer.from(new Uint32Array(v).buffer)), f32 = (...v) => w(Buffer.from(new Float32Array(v).buffer)), text = t => { const b = Buffer.from(t); u32(b.length); w(b); pad(); };
u32(0x31444E57, STUFFS.length, shapes.length, plans.length); // "WND1"
for (const n of STUFFS) { const s = STUFF[n]; f32(s.scale, s.bump, s.dust, s.rough, s.tone, s.pits, ...s.raw); }
const hasPaint = s => !!(s.c && s.c.length);
for (const s of shapes) {
  const n = s.p.length / 3, lo = [9e9, 9e9, 9e9], hi = [-9e9, -9e9, -9e9]; for (let i = 0; i < s.p.length; i++) { lo[i % 3] = Math.min(lo[i % 3], s.p[i]); hi[i % 3] = Math.max(hi[i % 3], s.p[i]); }
  text(s.name); u32(hasPaint(s) ? 1 : 0, n, s.i.length); f32(...lo, ...hi);
  const pos = new Uint16Array(n * 3), nor = new Int8Array(n * 3); for (let i = 0; i < n * 3; i++) { pos[i] = Math.round((s.p[i] - lo[i % 3]) / ((hi[i % 3] - lo[i % 3]) || 1) * 65535); nor[i] = Math.round(clampTo(s.n[i], -1, 1) * 127); }
  w(Buffer.from(pos.buffer)); pad(); w(Buffer.from(nor.buffer)); pad();
  if (hasPaint(s)) { const c = new Uint8Array(n * 5); for (let i = 0; i < n; i++) { for (let k = 0; k < 3; k++) c[i * 5 + k] = Math.round(Math.sqrt(clampTo(s.c[i * 3 + k], 0, 1)) * 255); c[i * 5 + 3] = Math.round(clampTo(s.f[i * 2], 0, 1) * 255); c[i * 5 + 4] = Math.round(clampTo(s.f[i * 2 + 1], 0, 1) * 255); } w(Buffer.from(c.buffer)); pad(); }
  const wide = n > 65535; w(Buffer.from((wide ? new Uint32Array(s.i) : new Uint16Array(s.i)).buffer)); pad();
}
for (const p of plans) {
  text(p.name); f32(p.top, p.half, p.front); u32(p.pieces.length, p.fires.length); for (const f of p.fires) { u32(f.stage); f32(...f.at, f.size); }
  p.pieces.sort((a, b) => a.stage - b.stage); // stays in order inside a level
  for (const q of p.pieces) {
    const all = [...q.at, ...q.size, ...q.turn, ...q.tint, q.vary, ...(q.part || [0, 0])]; if (all.some(v => !Number.isFinite(v))) throw new Error(`${p.name}: ${q.shape} has a number that is none`);
    u32(q.stage | names.indexOf(q.shape) << 8 | (q.stuff === null ? 255 : STUFFS.indexOf(q.stuff)) << 16 | (q.part ? 1 << 24 : 0) | (q.last ? 1 << 25 : 0)); f32(...all);
  }
}
fs.mkdirSync(path.dirname(target), { recursive: true }); fs.writeFileSync(target, Buffer.concat(out));
for (const p of plans) { const c = [0, 0, 0, 0, 0, 0, 0], tri = Object.fromEntries(shapes.map(s => [s.name, s.i.length / 3])); let t = 0; for (const q of p.pieces) { c[q.stage]++; if (!q.part || q.part[0] === 0) t += tri[q.shape]; } console.log(p.name.padEnd(14), 'pieces per level', c.join(' '), ' triangles', Math.round(t)); }
console.log('shapes', shapes.length, ' file', (size / 1e6).toFixed(2), 'MB'); void Shape;
