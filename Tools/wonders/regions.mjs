// The six places after Giza, each with the land its wonder stood in.
import { AZURE, LAPIS, MARBLE, POMPEII, ROSE, TERRA } from './paint.mjs';
import { abs, basin, calm, clamp, dug, fbm, hill, mix, noise, PI, range, Region, sin, ss } from './region.mjs';

/// A column of drums, d thick and h high. Returns where its foot ends and its capital begins.
function column(k, x, y, z, d, h, { kind = 'ionic', drums = 4, turn = 0, tint = MARBLE, from = 0, parts = 'bdc' } = {}) {
  const s = { stuff: 'marble', tint, jitter: .06 }, base = kind === 'ionic' ? d * .42 : 0, top = kind === 'ionic' ? d * .60 : d * .56, y0 = y + base, l = h - base - top;
  if (base && parts.includes('b')) k.put('base', [x, y, z], [d * 1.36, base, d * 1.36], { jitter: .06 });
  if (parts.includes('d')) for (let i = from; i < drums; i++) { const t = d * (1 - .15 * (i + .35) / drums); k.put('flutes', [x, y0 + i * l / drums, z], [t, l / drums, t], { ...s, turn: 0 }); }
  if (parts.includes('c')) k.put(kind, [x, y + h - top, z], kind === 'ionic' ? [d * 1.38, top / .485, d * 1.25] : [d * 1.36, top / .5, d * 1.36], { jitter: .06, turn });
  return [y0, y + h - top];
}

const POSTS = [[-11.75, -6.5], [-13.0, -12.5], [-14.25, -18.5]], TREES = ['oak', 'oak2'], PINES = ['umbrella', 'umbrella2'], SPIRES = ['spire', 'spire2'], TILED = ['tileHouse', 'tileHouse2', 'tileHouse3'], MUDDY = ['mudHouse', 'mudHouse2', 'mudHouse3'];
/// A row of columns beside the board, with beams from one to the next, running back into the distance.
function colonnade(k, kind, d, h, look = {}) { for (const [x, z] of POSTS) { k.put('step', [x, .12, z], [d * 2.2, .24, d * 2.2], { stuff: 'marble', tint: look.tint || MARBLE, turn: .3 }); column(k, x, .24, z, d, h, { kind, drums: 5, turn: .3, ...look }); } const a = Math.atan2(1.25, 6); for (const [y, t, w] of [[.31, .62, d * 1.1], [.79, .34, d * 1.3]]) k.put('block', [-13.0, h + .24 + y, -12.5], [w, t, 14.4], { stuff: 'marble', tint: look.beam && t < .5 ? look.beam : look.tint || MARBLE, turn: a }); }

function babylon() {
  const k = new Region('babylon', { soil: [.616, .431, .255], grass: [[.040, .17, .030], [.22, .40, .055]], rock: [.40, .215, .115], sand: [.622, .454, .277], tint: [.90, 1.75, 1.30], box: [-170, 170, -73, -44], level: -.62, meadow: [.42, .4] }, 21), bank = z => abs(z + 58.5);
  k.land = (x, z) => { const s = bank(z) + 4 * (noise(x * .05, 3) - .5) + 1.5 * (noise(x * .2, 9) - .5); return -.07 - 1.9 * ss(14.5, 11.5, s) + .35 * ss(13, 17, s) * calm(z) + ss(75, 110, -z) * 1.6 * fbm(x * .04, z * .05) + range(x, z, 150, 40, 5, 4); };
  k.cover = (x, z) => { const s = bank(z); return [ss(30, 17, s) * .95 + .25 * ss(74, 90, -z), 0, ss(28, 20, s) * ss(12, 16, s)]; };
  for (const [i, [x, z]] of POSTS.entries()) { // piers of glazed brick, as on the Processional Way
    const h = 6.4, w = 2.0, blue = [.025, .16, .52], s = { stuff: 'glaze', tint: blue, turn: .3, jitter: .15 }; k.put('step', [x, .15, z], [w + .4, .3, w + .4], { stuff: 'brick', tint: [.88, .60, .32], turn: .3 }); for (let j = 0; j < 8; j++) k.put('slab', [x, .3 + (j + .5) * h / 8, z], [w - (j % 2) * .015, h / 8 - .006, w - (j % 2) * .015], s);
    const c = Math.cos(.3), q = Math.sin(.3), on = (u, y, o, a) => { const e = .3 + a, X = Math.cos(e) * u + Math.sin(e) * o, Z = -Math.sin(e) * u + Math.cos(e) * o; return [[x + X, y, z + Z], e]; }; void c; void q;
    for (const a of [0, PI / 2]) { for (const y of [.55, 5.75]) for (const u of [-.5, .5]) { const [at, e] = on(u, y, w / 2, a); k.put('frieze', at, [1, 1.3, 1], { turn: e }); } for (const u of [-.72, -.24, .24, .72]) { const [at, e] = on(u, h + .3, w / 2 - .14, a); k.put('merlon', at, [.40, .5, .5], { ...s, turn: e }); } for (const y of [1.3, 3.1]) { const [at, e] = on(0, y, w / 2 + .02, a); k.put('lion', at, [.62, 1.15, 1.12], { turn: e + (i % 2 ? PI / 2 : -PI / 2) }); } }
  }
  for (const x of [-64, -56, -48, -40, -34, -20, -14, -6, 2, 10, 18, 26, 34, 42, 50, 58]) if (abs(x + 27) > 4) k.far('mudWall', x, -82, [1.36, 1, 1], { sink: .2 }); for (let x = -68; x < 64; x += 16) if (abs(x + 27) > 5) k.far('mudTower', x, -81.6, 1.05, { sink: .2 }); for (const q of [-1, 1]) k.far('mudWall', -27 + q * 6.6, -82.2, [1.0, 1, 1.1], { sink: .2 });
  k.far('ishtar', -27, -80.5, 1.0, { sink: .1 }); k.far('ziggurat', -40.5, -122, 1.08, { sink: .2, turn: .12 }); k.town(MUDDY, 46, [-80, 70, -112, -88], x => abs(x + 41) > 12 || x > -29 ? 1 : 0, { size: [1.0, 1.5] }); k.town(MUDDY, 22, [-46, 44, -42.5, -36], (x) => abs(x - 11) > 9 ? 1 : 0, { size: [.8, 1.1], apart: 2.3 });
  k.strew(['palm', 'palm2'], 60, [-62, 60, -80, -34], (x, z) => { const s = bank(z); return s > 14 && s < 23 && abs(x + 27) > 5 ? 1 : 0; }, [4.6, 6.6]); k.strew(['palm', 'palm2'], 14, [-40, 60, -110, -90], () => 1, [4.4, 6]); k.strew(['reeds'], 170, [-60, 60, -76, -40], (x, z, y) => y > -.55 && y < .12 ? 1 : .02, [.8, 1.6]);
  for (const q of [[-24, -52, 1.1, .3, .05], [-19.5, -56, 1, 2, -.04], [-33, -60, 1.15, 1, .06], [8, -55, 1, 0, .05], [30, -62, 1.1, 2, -.05]]) k.sail('coracle', ...q); k.sail('merchantPlain', -29, -64, .8, .15, .10); k.sail('merchantPlain', 25, -66, .8, PI + .1, -.08);
  return k;
}

function ephesus() {
  const k = new Region('ephesus', { soil: [.598, .431, .246], grass: [[.045, .16, .030], [.25, .40, .060]], rock: [.29, .170, .150], sand: [.722, .58, .361], tint: [.60, 2.10, 1.85], box: [-170, 170, -100, -44], level: -.62, surf: .5, meadow: [.74, .12] }, 33), bay = (x, z) => basin(x, z, [-140, 4, -90, -42], 5, 2);
  k.land = (x, z) => { const b = bay(x, z); return -.07 - 2.4 * ss(3, -5, b) + calm(z) * ss(2, 30, b) * (.5 + 2.2 * fbm(x * .05, z * .05)) + hill(x, z, -36, -124, 30, 22, 15) + hill(x, z, 46, -96, 34, 24, 13) + range(x, z, 118, 45, 34, 6) + range(x, z, 60, 40, 7, 9) * ss(12, 40, x); }; k.land = dug(k.land, [-33, -103], 2.0, .95, .15);
  k.cover = (x, z, y) => { const b = bay(x, z); return [clamp(.25 + .62 * calm(z) - .45 * ss(9, 24, y)) * ss(1, 6, b), ss(12, 26, y) * .85, ss(30, 14, b) * ss(4, 9, b) * ss(6, 2, y) * .8]; };
  colonnade(k, 'ionic', .95, 7.4, { beam: POMPEII });
  k.terrace(40, -84, 4.6).terrace(-49, -103, 4.6); k.piece(k.away, 'theatre', [-33, 2.0, -103], .95, { turn: .15 }); k.town(TILED, 58, [-66, 6, -122, -93], (x, z, y) => Math.hypot(x + 33, z + 103) > 10.5 && y > .4 ? 1 : 0, { size: [.95, 1.35], apart: 2.6 }); k.town(TILED, 26, [16, 60, -92, -58], (x, z, y) => y > .3 ? 1 : 0, { apart: 3.4 });
  for (const [s, x, z, a] of [['stoa', -21, -94.5, .02], ['farTempleRed', -49, -103, .3], ['farTemple', 40, -84, -.3]]) k.far(s, x, z, .9, { sink: .15, turn: a }); for (let i = 0; i < 9; i++) k.piece(k.away, 'block', [-52 + i * 3.4, -.55, -90.6], [3.3, 1.3, 1.8], { stuff: 'limestone', tint: [.773, .613, .386], jitter: .2 });
  k.strew(SPIRES, 90, [-75, 75, -132, -36], (x, z, y) => y > .2 && y < 12 && Math.hypot(x + 33, z + 103) > 10 && abs(x - 11) > 7 - (z < -50 ? 9 : 0) ? .8 : 0, [.9, 1.5]); k.strew(['oliveFar', 'oak'], 210, [-90, 90, -150, -38], (x, z, y) => y > .25 && y < 16 && Math.hypot(x + 33, z + 103) > 10 && (x > 2 || z < -88) ? .35 + .65 * ss(.45, .6, noise(x * .08, z * .08)) : 0, [.9, 1.7]); k.strew(PINES, 26, [-70, 70, -112, -40], (x, z, y) => y > .2 && y < 9 && Math.hypot(x + 33, z + 103) > 10 && (x > 14 || z < -88) ? 1 : 0, [.9, 1.25]); k.strew(['grass'], 160, [-45, 45, -52, -33], (x, z, y) => y > -.3 ? 1 : 0, [.6, 1.3]);
  k.sail('trireme', -26, -66, .95, .25, .16); k.sail('merchant', -37, -78, 1.05, PI + .2, -.09); k.sail('merchantPlain', -20.5, -83, .95, .1, .07); k.sail('triremeBlue', -58, -72, .95, .1, .13); k.sail('merchant', -5, -73, .9, PI - .2, -.06);
  return k;
}

function olympia() {
  const k = new Region('olympia', { soil: [.563, .405, .22], grass: [[.035, .165, .030], [.20, .41, .050]], rock: [.27, .175, .160], sand: [.672, .538, .328], tint: [.65, 1.95, 1.50], box: [-170, 170, -70, -48], level: -.62, meadow: [.85, .1] }, 44), mid = x => -58 + 5 * sin(x * .06 + 1) + 2.5 * sin(x * .13), river = (x, z) => abs(z - mid(x));
  k.land = (x, z) => { const s = river(x, z); return -.07 - 1.5 * ss(6.2, 3.6, s) + calm(z) * ss(5, 16, s) * (.3 + 1.4 * fbm(x * .06, z * .06)) + hill(x, z, -33, -98, 21, 19, 17, .12) + hill(x, z, 34, -92, 30, 20, 9) + range(x, z, 104, 50, 30, 3); };
  k.cover = (x, z, y) => [clamp(.35 + .65 * calm(z)) * ss(4, 7, river(x, z)), ss(19, 30, y) * .7, ss(24, 13, river(x, z)) * ss(5, 10, river(x, z)) * .35];
  colonnade(k, 'doric', 1.15, 7.0, { beam: LAPIS });
  k.terrace(-25, -73, 5.2).terrace(24, -74, 4.4); k.far('farTempleRed', -25, -73, 1.05, { sink: .15, turn: .45 }); k.far('stoa', -43, -79, .9, { sink: .15, turn: -.15 }); k.far('farTemple', 24, -74, .85, { sink: .15, turn: -.4 }); for (let i = 0; i < 7; i++) { const x = -38 + i * 2.6, z = -68.5 - i * .1; k.far('base', x, z, [.5, .7, .5]); k.far(i % 2 ? 'hero' : 'elder', x, z, 1.5, { up: .7 }); }
  k.town(TILED, 14, [28, 66, -84, -62], (x, z, y) => y > .2 ? 1 : 0, { apart: 4 }); k.strew(TREES, 330, [-90, 90, -140, -36], (x, z, y) => y > .15 && river(x, z) > 7 && Math.hypot(x + 25, (z + 73) * .8) > 7.5 && Math.hypot(x + 43, (z + 79) * 1.6) > 9 && Math.hypot(x - 24, z + 74) > 7 && abs(x - 11) > (z > -50 ? 8 : 0) ? .18 + .82 * ss(.8, 5, y) : 0, [.95, 1.75]); k.strew(PINES, 70, [-80, 80, -120, -38], (x, z, y) => y > .15 && river(x, z) > 7 && Math.hypot(x + 25, z + 73) > 7 && abs(x - 11) > (z > -50 ? 8 : 0) ? 1 : 0, [.95, 1.4]); k.strew(SPIRES, 60, [-70, 70, -112, -38], (x, z, y) => y > .15 && river(x, z) > 7 && Math.hypot(x + 25, z + 73) > 6 && abs(x - 11) > (z > -50 ? 8 : 0) ? 1 : 0, [1, 1.5]);
  k.strew(['oliveFar'], 60, [-60, 60, -56, -33], (x, z, y) => y > -.1 && river(x, z) > 7 && abs(x - 11) > 8 ? 1 : 0, [.9, 1.4]); k.strew(['grass'], 420, [-48, 48, -66, -30], (x, z, y) => y > -.4 ? 1 : 0, [.5, 1.3]); k.strew(['reeds'], 80, [-50, 50, -70, -48], (x, z, y) => y > -.6 && y < 0 ? 1 : 0, [.8, 1.5]);
  return k;
}

function halicarnassus() {
  const k = new Region('halicarnassus', { soil: [.651, .475, .29], grass: [[.055, .16, .035], [.29, .41, .075]], rock: [.37, .245, .165], sand: [.756, .622, .412], tint: [.50, 2.20, 2.00], box: [-170, 170, -165, -40], level: -.62, surf: .7, meadow: [.62, .12] }, 55), sea = (x, z) => Math.min(basin(x, z, [-200, 4, -84, -39], 4, 4), basin(x, z, [-200, -20, -200, -76], 6, 7));
  k.land = (x, z) => { const b = sea(x, z); return -.07 - 3 * ss(3, -6, b) + calm(z) * ss(1, 14, b) * (.4 + 1.6 * fbm(x * .06, z * .06)) + ss(0, 8, b) * (hill(x, z, 34, -104, 40, 26, 21) + hill(x, z, -7, -104, 13, 13, 9) + range(x, z, 112, 50, 30, 8)) + hill(x, z, -62, -176, 60, 14, 13, .35) * 1.4 + hill(x, z, -120, -168, 40, 14, 20, .35); }; k.land = dug(k.land, [29, -88], 7.2, .95, -.2);
  k.cover = (x, z, y) => [clamp(.30 + .55 * calm(z) - .35 * ss(10, 24, y)) * ss(.5, 4, sea(x, z) + (y > 1.5 ? 9 : 0)), .15 + ss(8, 24, y) * .7, 0];
  colonnade(k, 'ionic', 1.0, 7.6, { beam: AZURE });
  k.terrace(-7.5, -103, 4.2).terrace(50, -92, 4.6); k.town(TILED, 130, [-20, 84, -122, -74], (x, z, y) => y > .5 && Math.hypot(x - 29, z + 88) > 10.5 ? 1 : 0, { size: [.95, 1.35], apart: 2.35 }); k.piece(k.away, 'theatre', [29, 7.2, -88], .95, { turn: -.2 }); k.far('farTemple', -7.5, -103, .8, { sink: .2, turn: .5 }); k.far('farTempleRed', 50, -92, .9, { sink: .2, turn: -.3 });
  for (let i = 0; i < 9; i++) k.piece(k.away, 'block', [-19 - i * 3.0, -.45, -85.5 + i * .42], [3.1, 1.5, 2.2], { stuff: 'limestone', tint: [.79, .647, .42], jitter: .2, turn: .14 }); for (const [x, z] of [[-45, -81.8], [-17, -86]]) k.piece(k.away, 'cityTower', [x, .15, z], 1.05, { turn: .14 }); for (let i = 0; i < 5; i++) k.piece(k.away, 'cityWall', [-21.5 - i * 5.1, .25, -85.2 + i * .72], [.85, .42, .8], { turn: .14 });
  k.strew(SPIRES, 110, [-30, 80, -125, -38], (x, z, y) => y > .3 && (x > 0 || z < -80) && Math.hypot(x - 29, z + 88) > 10 && abs(x - 11) > (z > -46 ? 8 : 0) ? 1 : 0, [.9, 1.4]); k.strew(['oliveFar', 'oak2'], 230, [-90, 90, -160, -36], (x, z, y) => y > .3 && y < 20 && (x > 0 || z < -80) && Math.hypot(x - 29, z + 88) > 10 && abs(x - 11) > (z > -46 ? 8 : 0) ? .7 : 0, [.8, 1.4]); k.strew(['grass'], 120, [-45, 45, -48, -32], (x, z, y) => y > -.3 ? 1 : 0, [.5, 1.1]); k.strew(PINES, 18, [-40, 60, -48, -36], (x, z, y) => y > .1 && x > 19 ? 1 : 0, [.9, 1.2]);
  k.sail('triremeBlue', -23, -62, 1.0, .2, .15); k.sail('trireme', -31, -74, 1.0, PI + .25, -.12); k.sail('merchant', -44, -96, 1.15, .1, .09); k.sail('merchantPlain', -62, -112, 1.15, PI, -.08); k.sail('merchantPlain', -14, -72, .95, .3, .05); k.sail('trireme', -90, -90, 1.0, .1, .14); k.sail('merchant', -36, -130, 1.2, .2, .06);
  return k;
}

function rhodes() {
  const k = new Region('rhodes', { soil: [.686, .502, .299], grass: [[.040, .16, .035], [.24, .41, .060]], rock: [.39, .260, .160], sand: [.781, .647, .428], tint: [.40, 2.00, 2.10], box: [-420, 420, -390, -32], level: -.62, surf: 1, meadow: [.62, .16] }, 66), sea = (x, z) => basin(x, z, [-400, 22, -400, -40], 3.5, 11);
  k.land = (x, z) => { const b = sea(x, z), isle = hill(x, z, -74, -164, 34, 10, 15, .4) + hill(x, z, -38, -176, 26, 7, 7, .4) + hill(x, z, 6, -178, 40, 7, 11, .4); return -.07 - 3.2 * ss(2, -6, b) + calm(z) * ss(1, 14, b) * (.4 + 1.5 * fbm(x * .06, z * .06)) + ss(0, 9, b) * (hill(x, z, 58, -92, 36, 34, 17) + range(x, z, 100, 50, 24, 5)) + isle; };
  k.cover = (x, z, y) => [clamp(.35 + .5 * calm(z)) * ss(.5, 5, sea(x, z) + (y > .6 ? 9 : 0)), .10 + ss(9, 20, y) * .7, 0];
  colonnade(k, 'doric', 1.1, 7.2, { beam: TERRA });
  k.terrace(52, -84, 5); k.town(TILED, 95, [24, 92, -112, -58], (x, z, y) => y > .4 ? 1 : 0, { size: [.95, 1.35], apart: 2.6 }); k.far('farTemple', 52, -84, 1.0, { sink: .2, turn: -.35 }); for (let i = 0; i < 6; i++) k.far('cityWall', 25 + i * 6.6, -49.5, [1.1, 1, 1], { sink: .4 }); for (const x of [22, 41.5, 61]) k.far('cityTower', x, -49.2, 1.15, { sink: .4 });
  const mole = (x0, z0, x1, z1, n) => { for (let i = 0; i < n; i++) { const u = (i + .5) / n; k.piece(k.away, 'block', [mix(x0, x1, u), -.42, mix(z0, z1, u)], [Math.hypot(x1 - x0, z1 - z0) / n + .05, 1.5, 2.4], { stuff: 'limestone', tint: [.798, .647, .42], jitter: .18, turn: Math.atan2(z0 - z1, x1 - x0) }); } for (let i = 0; i < n * 2; i++) { const u = i / n / 2, a = Math.atan2(z0 - z1, x1 - x0); k.piece(k.away, i % 2 ? 'boulder' : 'boulder2', [mix(x0, x1, u) + Math.sin(a) * 1.7, -.75, mix(z0, z1, u) + Math.cos(a) * 1.7], [1.5, 1.1, 1.3], { stuff: 'rock', tint: [.638, .47, .319], jitter: .3, turn: i * 1.7 }); } };
  mole(22, -58, -27, -76, 15); mole(-44, -66, -72, -60, 9); for (const [x, z] of [[-28.5, -76.5], [-43, -66.4]]) { k.piece(k.away, 'cityTower', [x, .2, z], [1.25, 1.35, 1.25], { turn: .2 }); k.lamps.push([x, 7.0, z + 1.6, 2]); } for (let i = 0; i < 3; i++) k.piece(k.away, i % 2 ? 'spire' : 'stag', [-6 - i * 8, .33, -68.4 - i * 2.9], i % 2 ? .6 : 1.6, { turn: .4 });
  k.strew(SPIRES, 90, [16, 95, -125, -36], (x, z, y) => y > .25 && (z < -46 || x > 20) ? 1 : 0, [.9, 1.5]); k.strew(['oak', 'oliveFar'], 130, [-120, 110, -186, -36], (x, z, y) => y > .5 && (z < -46 || x > 20) ? 1 : 0, [.9, 1.7]); k.strew(['palm', 'palm2'], 14, [18, 60, -50, -36], (x, z, y) => y > .1 ? 1 : 0, [4, 5.4]); k.strew(['grass'], 90, [-45, 45, -42, -30], (x, z, y) => y > -.3 ? 1 : 0, [.5, 1.1]); k.strew(['boulder', 'boulder2'], 60, [-60, 20, -46, -36], (x, z, y) => y > -1.0 && y < -.2 ? 1 : 0, [.7, 1.8], { stuff: 'rock', tint: [.655, .487, .336] });
  k.sail('trireme', -21.5, -58, 1.05, .15, .16); k.sail('triremeBlue', -33, -70, 1.05, PI + .15, -.15); k.sail('merchant', -36, -98, 1.2, .1, .10); k.sail('merchantPlain', -30, -128, 1.25, PI, -.07); k.sail('merchant', -60, -118, 1.25, .1, .08); k.sail('trireme', 2, -96, 1.1, PI + .1, -.13); k.sail('merchantPlain', 6, -132, 1.3, .1, .06); k.sail('triremeBlue', -78, -84, 1.1, .1, .14); k.sail('merchantPlain', -12, -150, 1.3, .1, .05);
  return k;
}

function alexandria() {
  const k = new Region('alexandria', { soil: [.757, .554, .308], grass: [[.050, .18, .035], [.27, .42, .065]], rock: [.48, .29, .160], sand: [.79, .63, .386], tint: [.50, 2.30, 1.95], box: [-420, 420, -390, -32], level: -.62, surf: 1, meadow: [.22, .6] }, 77), sea = (x, z) => Math.min(basin(x, z, [-400, 400, -400, -40], 3, 13), 99), city = (x, z) => basin(x, z, [-130, -14, -116, -92], 5, 3);
  k.land = (x, z) => { const b = sea(x, z), c = city(x, z); return -.07 - 3.2 * ss(2, -6, b) + 3.7 * ss(3, -5, c) + ss(0, -14, c) * 1.6 * fbm(x * .05, z * .06) + ss(0, 10, b) * 0; };
  k.cover = (x, z, y) => [.10 + .55 * ss(-1, -7, city(x, z)) * ss(.45, .62, noise(x * .07, z * .08)), .1, 0];
  colonnade(k, 'ionic', 1.0, 7.6, { beam: LAPIS });
  k.far('farTemple', -30, -101, 1.15, { sink: .1, turn: .25 }); k.far('stoa', -45, -95.5, 1.0, { sink: .1 }); k.far('stoa', -22, -94.5, .75, { sink: .1, turn: .05 }); k.far('farTempleRed', -58, -103, 1.1, { sink: .1, turn: -.2 }); k.far('dome', -39, -106, [2.6, 2.6, 2.6], { up: 2.2 }); k.far('stoa', -39, -106, [.42, 1.1, 1.3], { sink: .1 });
  k.town([...TILED, 'mudHouse2'], 74, [-95, -15, -114, -94], (x, z, y) => y > .5 && Math.hypot(x + 30, z + 101) > 7.5 && Math.hypot(x + 39, z + 106) > 4.5 && Math.hypot(x + 58, z + 103) > 7 && (z < -98.5 || abs(x + 45) > 9) ? 1 : 0, { size: [1.0, 1.5], apart: 2.6 }); for (const x of [-34.6, -25.6]) { k.far('block', x, -92.8, [.8, 7.4, .8], { up: 3.7, stuff: 'limestone', tint: ROSE }); k.far('hip', x, -92.8, [.8, .8, .8], { up: 7.4, stuff: 'limestone', tint: [.84, .571, .168] }); }
  for (let i = 0; i < 22; i++) { const u = (i + .5) / 22, x = mix(-3, -15, u), z = mix(-38, -92, u), a = Math.atan2(54, -12); k.piece(k.away, 'block', [x, -.35, z], [2.5, 1.5, 2.2], { stuff: 'limestone', tint: [.79, .63, .386], jitter: .15, turn: a }); if (i % 4 === 2) k.piece(k.away, 'block', [x, .5, z], [2.6, .5, 2.5], { stuff: 'limestone', tint: ROSE, turn: a }); }
  k.strew(['palm', 'palm2'], 46, [-90, -14, -114, -92.5], (x, z, y) => y > .4 ? 1 : 0, [4.4, 6.4]); k.strew(['palm', 'palm2'], 16, [-34, 48, -40, -32], (x, z, y) => y > -.3 && (x < -18 || x > 22) ? 1 : 0, [4.6, 6.2]); k.strew(['reeds', 'grass'], 60, [-45, 45, -41, -32], (x, z, y) => y > -.5 ? 1 : 0, [.6, 1.2]); k.strew(['boulder', 'boulder2'], 90, [-60, 60, -46, -36], (x, z, y) => y > -1.1 && y < -.2 ? 1 : 0, [.7, 1.9], { stuff: 'rock', tint: [.706, .521, .336] });
  k.sail('lateen', -21, -54, 1.1, .2, .12); k.sail('lateen', -27, -68, 1.1, PI + .1, -.10); k.sail('merchant', -30, -80, 1.15, .1, .08); k.sail('trireme', 14, -86, 1.1, PI + .1, -.14); k.sail('merchantPlain', 30, -118, 1.3, .1, .07); k.sail('merchant', 2, -140, 1.35, PI, -.06); k.sail('lateen', 40, -72, 1.15, .1, .11); k.sail('triremeBlue', -70, -72, 1.05, .1, .13); k.sail('merchantPlain', 60, -150, 1.4, .1, .05);
  return k;
}
export const REGIONS = { babylon, ephesus, olympia, halicarnassus, rhodes, alexandria };
