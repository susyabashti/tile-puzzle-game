// Sculpture: gods, heroes and animals, carved as distance fields.
import { abs, add, atan2, ball, clamp, cone, cos, dot, ell, exp, fbm, floor, hypot, max, min, mix, mix3, noise, oell, PI, sin, slab, smax, smin, sqrt, ss, sub, TAU, tube, turned, unit } from './math.mjs';
import { bar, box, carve, crisp, globe, lathe, ring, rod, Shape, sheet } from './mesh.mjs';
import { figure, J } from './body.mjs';

const GOLD = [1, .69, .24], IVORY = [.93, .80, .62], BRONZE = [.86, .47, .17], MARBLE = [.92, .87, .79], LAPIS = [.025, .115, .46], RED = [.62, .060, .035], TURQ = [.030, .38, .40], SAFFRON = [.88, .44, .045], WOOD = [.27, .125, .055], IRON = [.13, .115, .105];
const metal = (c, r = .28) => [...c, r, 1];
const L = v => [v[0], v[1], v[2]], M = v => [-v[0], v[1], v[2]];
/// Standing with the weight on one leg; whatever is not given comes from here.
const stand = { chest: [0, 0, 0], head: [.04, 0, 0], hands: [[[.33, .93, .08], [.6, 0, -1], [-.3, 0, 1]], [[-.33, .93, .08], [-.6, 0, -1], [.3, 0, 1]]], feet: [[[.13, .083, -.03], [.15, 0, 1], [.25, 0, 1]], [[-.12, .083, .05], [-.15, 0, 1], [-.3, 0, 1]]] };

/// As if a painter had gone over the carving: hollows lie deeper and warmer, edges catch the light. `f` is the field it was carved from.
const rubbed = (f, paint, { reach = .030, deep = [.52, .36, .32], bright = .16 } = {}) => (p, n) => {
  const at = k => f(p[0] + n[0] * k, p[1] + n[1] * k, p[2] + n[2] * k), open = clamp(min(at(reach) / reach, at(reach * 2.6) / reach / 2.6 * 1.15)), hollow = ss(.88, .12, open), edge = ss(.25, .85, 1 + at(-reach * .6) / (reach * .6)), c = paint(p, n), k = 1 + bright * edge * (1 - hollow);
  return [...[0, 1, 2].map(i => min(1, c[i] * mix(1, deep[i], hollow) * k)), min(1, (c[3] ?? .5) + .22 * hollow), c[4] ?? 0];
};

// ---------- hair ----------
/// Curls: `k` how deep, on the shape d at a point of the head's own space.
const curls = (x, y, z, k = .010, f = 34) => k * (noise(x * f, y * f * .8, z * f) - .5) + k * .5 * sin(atan2(x, z) * 17 + y * 60 + 3 * noise(x * 20, y * 20, z * 20));
const hairCap = (x, y, z, low = 1.56) => { let d = ell(x, y, z, 0, 1.692, -.026, .117, .127, .138); d = smin(d, ell(x, y, z, 0, 1.60, -.062, .108, .090, .082), .05); d = smax(d, -max(y - 1.712 + .25 * x * x, .040 - z - .55 * max(0, abs(x) - .06)), .012); return smax(d, low - y - .12 * z, .012); };
const beard = (x, y, z) => { let d = ell(x, y, z, 0, 1.515, .070, .070, .085, .050); d = smin(d, cone(x, y, z, [.066, 1.60, .020], [.030, 1.53, .075], .022, .026), .03); d = smin(d, ell(x, y, z, 0, 1.445, .078, .045, .060, .034), .03); d = smin(d, cone(x, y, z, [.008, 1.584, .112], [.040, 1.566, .094], .010, .007), .008); return smax(d, -ell(x, y, z, 0, 1.5575, .118, .021, .0065, .02), .004); };

/// The locks of a god: a full wreath of curls around the face, longer behind.
const mane = (X, y, z, long = 0) => {
  let d = ell(X, y, z, 0, 1.694, -.028, .110, .120, .130); d = smin(d, ell(X, y, z, .078, 1.625 - long * .3, -.028, .042, .080 + long * .5, .058), .05); d = smin(d, ell(X, y, z, 0, 1.56 - long * .5, -.080, .098, .100 + long, .052), .05);
  d = smin(d, tube(X, y, z, [[0, 1.782, .062, .026], [.050, 1.772, .058, .030], [.088, 1.715, .038, .030], [.103, 1.640, .012, .027], [.098, 1.575 - long, -.004, .024]], .02), .02);
  return smax(d, -ell(X, y, z, 0, 1.640, .125, .074, .118, .085), .012);
};
/// Curls that turn over each other, for `mane`.
const locks = (x, y, z, k = .020) => { const w = noise(x * 13, y * 13, z * 13) * 2.4, a = noise(x * 27 + w, y * 21, z * 27 - w), b = noise(x * 52, y * 40 + w, z * 52); return k * (abs(a - .5) * 2.4 - .55) + k * .35 * (b - .5); };

// ---------- cloth ----------
/// A long pleated dress, girded at the waist, with an overfold: distance in the figure's own rest space.
function peplos(b, { hem = .06, belt = 1.05, flare = 1, folds = 13 } = {}) {
  return p => {
    const [x, y, z] = p, a = atan2(x, z), t = clamp((1.04 - y) / (1.04 - hem)), rx = mix(.150, .185 * flare, t ** .8) + .020 * sin(min(1, t * 1.6) * PI), rz = mix(.118, .155 * flare, t ** .8) + .016 * sin(min(1, t * 1.6) * PI);
    const fold = (.0035 + .016 * ss(0, .55, t)) * (.6 * sin(a * folds + 1.4 * sin(y * 5)) + .4 * sin(a * (folds * 1.7 + 1) - y * 6)), r = hypot(x / rx, z / rz); let d = (r - 1) * min(rx, rz) * .92 - fold;
    d = smax(d, y - 1.10, .02); d = smax(d, hem - y + .012 * sin(a * folds), .01);
    const chest = smin(b.torso(p), 1, .01) - .014 - .004 * sin(x * 95 + 3 * sin(y * 11)) * ss(1.05, 1.15, y); let up = smax(chest, y - 1.385 + .6 * max(0, .09 - abs(x)), .012);
    const over = smax((hypot(x / .172, z / .138) - 1) * .135 - .006 * sin(a * 17 + y * 3), max(y - 1.09, .90 + .03 * sin(a * 17) - y), .012); d = smin(d, up, .03); d = smin(d, over, .012);
    return smin(d, max(abs(y - belt) - .012, (hypot(x / .158, z / .124) - 1) * .125), .006);
  };
}
/// A man's cloak around the hips and over one shoulder.
function himation(b, { hem = .20, side = 1 } = {}) {
  return p => {
    const [x0, y, z] = p, x = x0 * side, a = atan2(x, z), t = clamp((1.02 - y) / .82), rx = mix(.158, .182, t), rz = mix(.128, .150, t), sweep = a * 7 + y * 16, fold = .011 * sin(sweep) * (.4 + .6 * t) + .006 * sin(sweep * 1.9 + 1);
    let d = (hypot(x / rx, z / rz) - 1) * rz * .94 - fold; d = smax(d, y - 1.02 - .10 * x - .03 * sin(a * 3), .015); d = smax(d, hem + .05 * sin(a + .6) - y, .012);
    const roll = hypot(b.torso(p) - .012, (y - 1.03 - .22 * x) * .8) - .022 - .005 * sin(a * 12); d = smin(d, roll, .02);
    const strap = smax(b.torso(p) - .024 - .006 * sin(x * 120), max(abs(x - .135) - .058, 1.0 - y), .012); return smin(d, strap, .015);
  };
}

/// A small statue standing on y = 0, about `tall` high.
function statuette(tall, { pose = {}, dress = null, wig = null, tris = 5000, extra = null, h = .011, legs = .30 } = {}, colour = null) {
  const b = figure({ ...stand, ...pose }), cloth = dress ? dress(b) : () => 1, top = p => { const q = b.head(p); return wig ? wig(abs(q[0]), q[1], q[2]) - locks(...q, .012) : 1; };
  const f = (x, y, z) => { const p = [x, y, z]; let d = smin(smin(b.torso(p), b.skull(p), .03), b.arms(p), .03); if (!dress || y < legs) d = smin(d, b.legs(p), .025); if (y > 1.35 && wig) d = min(d, top(p)); if (dress) d = min(d, cloth(p)); if (extra) d = min(d, extra(p, b)); return d; };
  const g = carve(f, [-.62, -.02, -.66], [.76, 2.35, .62], h, tris, .006), k = tall / 1.8;
  return new Shape().add(g, { size: k }, rubbed(f, (p, n) => { const c = colour ? colour(p, n, b, { cloth: dress ? cloth(p) : 1, hair: wig && p[1] > 1.4 ? top(p) : 1 }) : null; return c || [...MARBLE, .5, 0]; }));
}

const HEROHOLD = figure({ ...stand, hands: [[[.44, 1.42, .16], [1, -.3, -.5], [0, 1, 0], true], stand.hands[1]] }).limbs[0].grip;

// ---------- animals ----------
const lionField = (x0, y, z) => {
  const x = abs(x0); let d = tube(x, y, z, [[0, .50, .24, .165], [0, .49, -.04, .145], [0, .52, -.34, .140]], .08); d = smin(d, ell(x, y, z, .075, .46, .22, .080, .150, .115), .05); d = smin(d, ell(x, y, z, .085, .45, -.33, .070, .145, .125), .05);
  const st = x0 > 0 ? .05 : -.05; d = smin(d, tube(x, y, z, [[.095, .42, .24, .062], [.100, .24, .24 + st, .046], [.100, .07, .25 + st, .040]], .02), .04); d = smin(d, ell(x, y, z, .100, .034, .285 + st, .050, .036, .066), .02);
  d = smin(d, tube(x, y, z, [[.105, .38, -.29, .068], [.108, .27, -.25 - st, .050], [.108, .19, -.40 - st, .036], [.108, .06, -.37 - st, .034]], .02), .04); d = smin(d, ell(x, y, z, .108, .033, -.335 - st, .046, .034, .062), .02);
  const mane = ell(x, y, z, 0, .625, .335, .185, .235, .195) - .030 * abs(noise(x * 26 + 3 * noise(x * 9, y * 9, z * 9), y * 20, z * 14) - .5) * 2 + .008; let h = ell(x, y, z, 0, .735, .490, .094, .100, .105); h = smin(h, ell(x, y, z, 0, .695, .588, .052, .046, .060), .035); h = smin(h, ell(x, y, z, .020, .690, .628, .024, .020, .020), .012); h = smin(h, ell(x, y, z, 0, .655, .585, .038, .024, .045), .015);
  h = smax(h, -ell(x, y, z, .040, .752, .588, .016, .011, .018), .008); h = smin(h, ball(x, y, z, .036, .750, .572, .013), .004); h = smin(h, ball(x, y, z, 0, .716, .640, .015), .008); h = smin(h, ell(x, y, z, .074, .822, .440, .030, .034, .016), .01); d = smin(smin(d, mane, .05), h, .012);
  const tail = tube(x0, y, z, [[0, .57, -.45, .030], [.02, .47, -.56, .022], [.05, .30, -.60, .020], [.09, .17, -.66, .020]], .02); return smin(smin(d, tail, .03), ell(x0, y, z, .10, .14, -.68, .034, .062, .036), .02);
};
const horseField = (x0, y, z, k = 0) => {
  const x = abs(x0), s = x0 > 0 ? 1 : -1; let d = tube(x, y, z, [[0, .72, .27, .135], [0, .68, 0, .145], [0, .73, -.30, .140]], .08); d = smin(d, ell(x, y, z, .060, .70, .30, .070, .130, .085), .05); d = smin(d, ell(x, y, z, .070, .70, -.33, .072, .140, .115), .05);
  const neck = tube(x, y, z, [[0, .80, .33, .112], [0, .98, .43, .080], [0, 1.12, .50, .058]], .05); let h = tube(x, y, z, [[0, 1.145, .515, .056], [0, 1.07, .60, .046], [0, .985, .675, .032]], .03); h = smin(h, ell(x, y, z, .020, 1.075, .545, .030, .052, .040), .02); h = smin(h, ell(x, y, z, .026, 1.215, .487, .014, .038, .012), .012); h = smax(h, -ball(x, y, z, .018, .972, .700, .008), .006); h = smin(h, ball(x, y, z, .044, 1.125, .560, .011), .006);
  const mane = max(tube(x, y, z, [[0, .88, .27, .085], [0, 1.06, .37, .075], [0, 1.18, .455, .050]], .04) - .012 * sin(y * 95 + z * 40), x - .026 - .012 * sin(y * 60)); d = smin(smin(d, neck, .06), h, .02); d = smin(d, mane, .012);
  const up = (s + k) % 2 === 1 ? 1 : 0, F = up ? [[.070, .64, .30, .062], [.075, .49, .46, .036], [.075, .47, .47, .031], [.075, .31, .39, .021], [.075, .22, .33, .025]] : [[.070, .64, .29, .062], [.080, .40, .32, .034], [.080, .37, .325, .031], [.080, .17, .30, .020], [.080, .06, .32, .025]], B = up ? [[.080, .62, -.31, .085], [.088, .46, -.25, .048], [.088, .34, -.45, .026], [.088, .30, -.45, .021], [.088, .10, -.42, .024]] : [[.080, .62, -.31, .085], [.088, .46, -.20, .048], [.088, .33, -.37, .026], [.088, .29, -.36, .021], [.088, .08, -.27, .024]];
  d = smin(d, tube(x, y, z, F, .015), .035); d = smin(d, tube(x, y, z, B, .015), .035); const hoof = q => cone(x, y, z, [q[0], q[1] - .015, q[2] + .008], [q[0], q[1] - .060, q[2] + .022], .026, .034); d = smin(d, min(hoof(F[4]), hoof(B[4])), .008);
  return smin(d, tube(x0, y, z, [[0, .82, -.43, .034], [0, .80, -.54, .046], [.01, .60, -.60, .052], [.02, .36, -.60, .022]], .03) - .010 * sin(x0 * 120 + y * 14), .02);
};
/// Two horses abreast share a shape; four make a team.
const beast = (f, lo, hi, h, tris, paint) => { const g = carve(f, lo, hi, h, tris, .005); return new Shape().add(g, {}, rubbed(f, paint, { reach: .035 })); };

// ---------- Zeus ----------
const ZEUS = figure({ chest: [-.05, 0, 0], head: [.10, -.05, 0], hands: [[[.47, 1.42, .20], [1, -.6, -.3], [0, 1, 0], true], [[-.39, 1.08, .36], [-1, -.8, -.4], [1, .15, .3]]], feet: [[[.15, .46, .43], [.10, 1, 1], [.15, 0, 1]], [[-.15, .46, .38], [-.10, 1, 1], [-.15, 0, 1]]] });
const robeField = (x, y, z) => {
  const p = [x, y, z], legs = ZEUS.legs(p) - .020; let d = smin(legs, tube(x, y, z, [[-.17, .85, .32, .075], [0, .80, .30, .060], [.17, .85, .33, .075]], .06), .10);
  d = smin(d, slab(x, y, z, 0, .665, .345, .185, .195, .050, .045), .07); d = smin(d, ell(x, y, z, 0, .885, .06, .205, .105, .185), .06);
  const front = ss(.20, .34, z) * ss(.90, .80, y), top = ss(.80, .88, y); d -= .013 * front * (sin(x * 62 + 2.2 * sin(y * 7 + x * 6)) + .45 * sin(x * 118 - y * 9)) + .010 * top * sin((x * .75 + z * 1.05 - .5 * y) * 60 + 1.5 * sin(x * 14));
  const waist = hypot(ZEUS.torso(p) - .022, (y - .985 - .12 * x) * .75) - .030 - .006 * sin(atan2(x, z) * 15 + y * 30); d = smin(d, waist, .035);
  const c = ZEUS.chest(p), fall = smax(ZEUS.torso(p) - .034 - .009 * sin(c[0] * 95 + 2 * sin(c[1] * 8)), max(abs(c[0] - .150 + .10 * (1.35 - c[1])) - .066, .95 - y), .014); d = smin(d, fall, .02);
  const back = smax(smin(ZEUS.torso(p), 1, .01) - .030, max(z + .02, .9 - y, c[0] < -.02 ? .02 : -1), .012); d = smin(d, back, .02);
  return smax(d, max(.490 + .010 * sin(x * 62) - y, abs(x) - .285), .008);
};
/// Gold from top to toe: enamel at the hem would run into the gold in streaks. A band of redder gold takes its place, between two pale lines.
const robePaint = p => { const y = p[1], band = ss(.522, .530, y) * ss(.572, .564, y), line = max(ss(.007, .002, abs(y - .519)), ss(.007, .002, abs(y - .576))); return metal(mix3(mix3(GOLD, [1, .36, .10], band), [1, .88, .55], line), .28); };
const zeusHead = (x, y, z) => { const p = [x, y, z], q = ZEUS.head(p), X = abs(q[0]); let d = ZEUS.skull(p); const h = mane(X, q[1], q[2], .06) - locks(...q), b = beard(X, q[1], q[2]) - locks(q[0], q[1], q[2], .014); return min(d, min(h, b)); };
const zeusHair = p => { const q = ZEUS.head(p), X = abs(q[0]); return min(mane(X, q[1], q[2], .06) - locks(...q), beard(X, q[1], q[2]) - locks(q[0], q[1], q[2], .014)); };
const eyes = p => { const q = p; return hypot(abs(q[0]) - .0375, q[1] - 1.640, q[2] - .0765) - .0245; };

// ---------- the Colossus ----------
const HELIOS = figure({ chest: [-.03, .06, .045], head: [-.02, -.18, .02], hands: [[[.40, .98, .13], [1, 0, -.8], [-.3, .2, 1]], [[-.40, 1.795, .10], [-1, .15, -.35], [-.15, 1, 0], true]], feet: [[[.125, .083, -.07], [.12, 0, 1], [.30, 0, 1]], [[-.125, .083, .10], [-.2, 0, 1], [-.35, 0, 1]]] });
const cloak = (x, y, z) => { // from the left shoulder, over the forearm and down to the ground: it carries the arm
  const p = [x, y, z], fold = .014 * sin(x * 58 + 2 * sin(y * 4)) + .007 * sin(x * 110 + y * 6); let d = slab(x, y, z, .285 + .05 * ss(.9, .1, y), .50, -.115 - .02 * sin(y * 4), .105 + .035 * ss(.9, .1, y), .50, .028, .025) - fold; d = smin(d, tube(x, y, z, [[.20, 1.38, -.04, .050], [.27, 1.20, -.10, .055], [.29, .98, -.10, .062]], .04) - fold * .7, .04);
  const drape = tube(x, y, z, [[.31, 1.02, -.08, .050], [.375, 1.03, .03, .052], [.42, .95, .04, .040], [.43, .60, .03, .036], [.42, .42, .02, .018]], .03) - .010 * sin(x * 70 + y * 10); d = smin(d, drape, .03);
    const a = atan2(x, z), hang = ss(.98, .66, y), rx = .162 + .026 * hang, rz = .126 + .034 * hang, sweep = a * 6 + (y - .3 * x) * 24, cloth = smin((hypot(x / rx, (z - .012 * hang) / rz) - 1) * rz * .95, HELIOS.legs(p) - .016, .05) - .011 * hang * sin(sweep) - .005 * sin(sweep * 2.1 + 1);
  const hips = smax(cloth, max(y - .995 - .10 * x, .60 - .16 * x + .012 * sin(a * 7) - y), .012), roll = hypot(HELIOS.torso(p) - .014, (y - .985 - .12 * x) * .8) - .024 - .006 * sin(a * 13 + y * 40); return smin(smin(d, hips, .015), roll, .015);
};
const heliosHead = p => { const q = HELIOS.head(p); return mane(abs(q[0]), q[1], q[2], .02) - locks(...q, .024); };
const heliosBody = (x, y, z) => { const p = [x, y, z]; let d = smin(smin(HELIOS.torso(p), HELIOS.legs(p), .026), max(HELIOS.skull(p), y - 1.50), .03); return min(d, cloak(x, y, z)); };
/// Bronze skin and a gilded cloak, each a little uneven, as metal is that was beaten sheet by sheet.
const patina = (p, n, wrap) => { const k = .88 + .22 * fbm(p[0] * 7, p[1] * 7, p[2] * 7); return [...(wrap ? [1, .69, .24] : BRONZE).map(v => v * k), wrap ? .25 : .27, 1]; };

// ---------- Artemis of Ephesus ----------
/// The many-breasted goddess: gold, with face and hands of ivory and rings of lapis. Reliefs are broad and soft, because anything finer than the grid she is carved on turns to grain.
function artemis(s) {
  const b = figure({ ...stand, hands: [[[.34, 1.05, .28], [.6, -.6, -.6], [.2, 1, .4]], [[-.34, 1.05, .28], [-.6, -.6, -.6], [-.2, 1, .4]]], feet: [[[.06, .083, .02], [0, 0, 1], [.1, 0, 1]], [[-.06, .083, .02], [0, 0, 1], [-.1, 0, 1]]] });
  const skirt = (x, y, z) => { const t = clamp((1.0 - y) / .95), r = mix(.155, .108, t) + .035 * ss(.86, 1, t), row = y / .125, up = row - floor(row), a = atan2(x, z) / TAU * 14; return smax((hypot(x / r, z / (r * .86)) - 1) * r * .86 - .013 * ss(.06, .32, up) * ss(1, .78, up) * (.45 + .55 * sin(PI * (a - floor(a))) ** 2) - .004, max(y - 1.03, .02 - y), .01); };
  const polos = (x, y, z) => max(hypot(x, z + .02) - mix(.105, .135, clamp((y - 1.75) / .30)), 1.75 - y, y - 2.06), veil = (x, y, z) => max(abs(hypot(x / .19, (y - 1.62) / .27) - 1) * .19 - .018, abs(z + .06) - .035, 1.40 - y);
  const field = (x, y, z) => { const p = [x, y, z], X = abs(x); let d = smin(smin(b.torso(p), b.skull(p), .03), b.arms(p) - .006, .03); d = smin(d, skirt(x, y, z), .02); for (let i = 0; i < 4; i++) for (let j = 0; j < 4 - (i > 2 ? 1 : 0); j++) { const x1 = (j + (i % 2 ? .5 : 0)) * .054, y1 = 1.27 - i * .055; d = smin(d, ell(X, y, z, x1, y1, .128 - x1 * x1 * 2.2 - i * .006, .024, .031, .034), .006); } return smin(smin(d, polos(x, y, z), .008), veil(x, y, z), .012); };
  const skin = (x, y, z) => (y > 1.42 && y < 1.745 && z > -.015 && veil(x, y, z) > .012) || hypot(abs(x) - .345, y - 1.04, z - .29) < .088;
  s.add(carve(field, [-.52, 0, -.24], [.52, 2.1, .5], .0068, 19000, .008), { size: .56 }, rubbed(field, (p, n) => skin(...p) ? [...IVORY, .34, 0] : metal(n[2] < -.2 ? [.95, .58, .18] : GOLD, .25), { reach: .022, deep: [.62, .40, .30] }));
  for (const [y, r, w, q] of [[1.385, .150, .017, 1], [1.02, .166, .013, .86], [1.765, .112, .012, 1], [1.90, .123, .011, 1], [2.045, .137, .013, 1]]) s.add(ring(r, w, 40, 7), { at: [0, y * .56, (y > 1.2 ? -.02 : 0) * .56], turn: [PI / 2, 0, 0], size: [.56, .56 * q, .56] }, LAPIS, .22);
  for (const x of [-1, 1]) {
    s.add(bar([x * .34 * .56, 0, .33 * .56], [x * .34 * .56, 1.06 * .56, .30 * .56], .012), {}, GOLD, .25, 1); for (const y of [.03, .30, .57]) s.add(globe(8, 6), { at: [x * .34 * .56, y, mix(.33, .30, y / .6) * .56], size: .024 }, y === .30 ? RED : GOLD, .24, y === .30 ? 0 : 1);
    const hide = (X, y, z) => { const q = abs(X); let d = tube(q, y, z, [[0, .50, .16, .085], [0, .49, -.16, .080]], .05); d = smin(d, tube(q, y, z, [[0, .56, .20, .055], [0, .76, .28, .036]], .03), .04); d = smin(d, tube(q, y, z, [[0, .80, .29, .040], [0, .75, .39, .022]], .02), .02); d = smin(d, tube(q, y, z, [[.05, .45, .17, .036], [.05, .24, .19, .017], [.05, .02, .17, .016]], .01), .03); d = smin(d, tube(q, y, z, [[.05, .45, -.18, .045], [.05, .27, -.15, .022], [.05, .20, -.24, .017], [.05, .02, -.21, .016]], .01), .03); return smin(d, tube(q, y, z, [[.02, .83, .27, .010], [.07, .95, .22, .009], [.06, 1.05, .26, .006]], .008), .01); };
    s.add(carve(hide, [-.16, 0, -.36], [.16, 1.1, .46], .011, 2200), { at: [x * .42, 0, .02], turn: [0, x * .5, 0], size: .52 }, rubbed(hide, () => metal(GOLD, .25)));
  }
  return s;
}

// ---------- the parts, by name ----------
const src = [mane, locks, curls, hairCap, beard, peplos, himation, statuette, stand].map(f => typeof f === 'object' ? JSON.stringify(f) : f.toString()).join('');
const part = (make, ...uses) => ({ make, slow: true, source: src + uses.map(f => f.toString()).join('') });
const K = 1, isGold = c => c === GOLD ? 1 : 0;
/// Painted marble: hair, a cloth in one strong colour, a belt and a hem of another. `hem` is how high the cloth begins.
const marblePaint = (hair = [.42, .20, .07], cloth = [.90, .85, .76], trim = LAPIS, hem = .06) => (p, n, b, d) => d.hair < .004 ? [...hair, .5, 0] : d.cloth < .005 ? ((p[1] > 1.02 && p[1] < 1.08) || p[1] < hem + .075 ? [...trim, .35, isGold(trim)] : [...cloth, .55, 0]) : [...MARBLE, .42, 0];
void K; void L; void M; void dot; void oell; void turned; void exp; void sqrt; void sub; void unit; void crisp; void J; void IRON; void WOOD;
export const STATUES = {
  lion: part(() => beast(lionField, [-.26, -.01, -.78], [.26, .92, .72], .0095, 9000, p => p[2] > .18 && p[1] > .45 && hypot(p[0], p[1] - .72, (p[2] - .52)) > .115 ? metal([1, .64, .20], .3) : [...MARBLE, .42, 0]), lionField, beast),
  horse: part(() => beast((x, y, z) => horseField(x, y, z, 0), [-.18, -.02, -.72], [.18, 1.3, .76], .0095, 8000, p => metal(GOLD, .26)), horseField, beast),
  horse2: part(() => beast((x, y, z) => horseField(x, y, z, 2), [-.18, -.02, -.72], [.18, 1.3, .76], .0095, 8000, p => metal(GOLD, .26)), horseField, beast),
  maiden: part(() => statuette(1, { dress: b => peplos(b), wig: (x, y, z) => mane(x, y, z, .05), pose: { hands: [[[.30, 1.12, .20], [1, -.4, -.4], [-.6, .3, .8]], [[-.31, .93, .08], [-.6, 0, -1], [.3, 0, 1]]], head: [.05, .25, 0] } }, marblePaint([.46, .19, .05], [.66, .065, .045], GOLD)), marblePaint),
  elder: part(() => statuette(1, { dress: b => himation(b), wig: (x, y, z) => min(mane(x, y, z), beard(x, y, z)), pose: { hands: [[[.20, 1.10, .20], [1, -.3, -.4], [-.7, .5, .6]], [[-.36, .95, .12], [-.6, 0, -1], [.3, 0, 1]]], head: [.05, -.2, 0] } }, marblePaint([.62, .57, .50], [.92, .87, .77], RED, .22)), marblePaint),
  hero: part(() => statuette(1, { legs: .76, dress: b => himation(b, { hem: .62, side: -1 }), wig: (x, y, z) => mane(x, y, z), pose: { hands: [[[.44, 1.42, .16], [1, -.3, -.5], [0, 1, 0], true], [[-.33, .93, .08], [-.6, 0, -1], [.3, 0, 1]]], head: [0, .3, 0] }, extra: p => cone(...p, [HEROHOLD[0], .02, HEROHOLD[2]], [HEROHOLD[0], 2.05, HEROHOLD[2]], .014, .012) }, marblePaint([.40, .18, .06], [.030, .155, .56], GOLD, .60)), marblePaint),
  fighter: part(() => statuette(1, { legs: .78, tris: 3600, h: .013, dress: b => p => { const a = atan2(p[0], p[2]); return smax((hypot(p[0] / .175, p[2] / .150) - 1) * .15 - .010 * sin(a * 12), max(p[1] - 1.0, .62 - p[1]), .01); }, wig: (x, y, z) => { let d = hairCap(x, y, z, 1.55) - .006; return smin(d, max(tube(0, y, z, [[0, 1.80, .10, .035], [0, 1.87, -.02, .045], [0, 1.78, -.17, .035]], .03), x - .018), .01); }, pose: { chest: [.18, .5, 0], head: [-.05, .3, 0], hands: [[[.42, 1.25, .30], [1, -.6, 0], [0, 1, .2]], [[-.40, 1.52, -.12], [-1, .2, -.4], [.05, -.15, 1], true]], feet: [[[.22, .083, .28], [.2, 0, 1], [.4, 0, 1]], [[-.20, .083, -.30], [-.2, 0, 1], [-.8, 0, .7]]] }, extra: p => { const d = max(abs(hypot(p[0] - .46, p[1] - 1.20) - .0) - .235, abs(p[2] - .36 + .4 * ((p[0] - .46) ** 2 + (p[1] - 1.2) ** 2)) - .016); return min(d, cone(...p, [-.42, 1.62, -.60], [-.36, 1.46, .52], .012, .010)); } }, (p, n, b, d) => hypot(p[0] - .46, p[1] - 1.20) < .24 && p[2] > .26 ? (hypot(p[0] - .46, p[1] - 1.20) > .19 ? metal(GOLD, .3) : [...RED, .4, .2]) : d.hair < .006 ? (p[1] > 1.80 && abs(p[0] - b.head([0, 0, 0])[0]) < .3 && b.head(p)[1] > 1.785 ? [...RED, .5, 0] : metal([.95, .60, .20], .3)) : d.cloth < .006 ? [...TURQ, .5, 0] : [...MARBLE, .45, 0])),
  amazon: part(() => statuette(1, { legs: .70, tris: 3600, h: .013, dress: b => peplos(b, { hem: .55, flare: .95 }), wig: (x, y, z) => mane(x, y, z, .05), pose: { chest: [-.10, -.5, 0], head: [.05, -.4, 0], hands: [[[.30, 1.70, -.05], [1, .3, -.4], [-.03, .25, .72], true], [[-.42, 1.20, .30], [-1, -.4, -.2], [0, 1, .2]]], feet: [[[.24, .083, -.26], [.2, 0, 1], [.8, 0, .7]], [[-.22, .083, .26], [-.2, 0, 1], [-.4, 0, 1]]] }, extra: p => min(cone(...p, [.32, 1.62, -.42], [.30, 1.80, .30], .012, .010), slab(...p, .30, 1.83, .30, .012, .10, .055, .01)) }, marblePaint([.52, .20, .05], SAFFRON, RED, .55)), marblePaint),
  artemis: part(() => artemis(new Shape()), artemis),
  zeusRobe: part(() => new Shape().add(carve((x, y, z) => { const p = [x, y, z], feet = max(ZEUS.legs(p), y - .54); return min(robeField(x, y, z), feet); }, [-.34, .33, -.26], [.34, 1.46, .66], .0052, 46000, .003), {}, rubbed(robeField, p => max(ZEUS.legs(p), p[1] - .54) < robeField(...p) ? [...IVORY, .38, 0] : robePaint(p), { reach: .024, deep: [.70, .44, .30] })), robeField, robePaint),
  zeusBody: part(() => { const f = (x, y, z) => { const p = [x, y, z]; return smin(smin(ZEUS.torso(p), ZEUS.arms(p), .030), max(ZEUS.skull(p), y - 1.50 + .2 * z), .03); }; const g = carve((x, y, z) => max(f(x, y, z), -robeField(x, y, z) - .02, .92 - y), [-.62, .92, -.24], [.62, 1.62, .56], .0052, 34000, .003); return new Shape().add(g, {}, rubbed(f, () => [...IVORY, .34, 0], { deep: [.80, .58, .46], bright: .06 })).add(ring(.040, .011, 24, 8), { at: ZEUS.limbs[1].wr.map((v, i) => mix(v, ZEUS.limbs[1].el[i], .12)), turn: [.4, .2, 1.2] }, GOLD, .2, 1); }),
  zeusHead: part(() => new Shape().add(carve((x, y, z) => max(zeusHead(x, y, z), 1.40 - y - .3 * z), [-.18, 1.36, -.24], [.18, 1.90, .26], .0036, 30000, .002), {}, rubbed(zeusHead, p => { const q = ZEUS.head(p); return zeusHair(p) < .0035 ? metal([1, .62, .18], .32) : eyes(q) < .0015 ? (hypot(abs(q[0]) - .0385, q[1] - 1.640) < .0090 ? [.10, .045, .02, .15, 0] : [.93, .87, .74, .2, 0]) : hypot(abs(q[0]) * .4, q[1] - 1.5585, q[2] - .104) < .014 ? [.74, .32, .22, .4, 0] : [...IVORY, .34, 0]; }, { reach: .016, deep: [.66, .42, .32], bright: .06 })), zeusHead, zeusHair),
  helios: part(() => new Shape().add(carve(heliosBody, [-.34, -.01, -.30], [.56, 1.54, .30], .0058, 60000, .0032), {}, rubbed(heliosBody, (p, n) => patina(p, n, cloak(...p) < .004), { reach: .026, deep: [.42, .34, .32] })), heliosBody, cloak, patina),
  heliosArms: part(() => new Shape().add(carve((x, y, z) => { const p = [x, y, z]; const t = HELIOS.torso(p); return max(smin(HELIOS.arms(p), t, .055), -(t + .010)); }, [-.62, .85, -.26], [.56, 2.02, .32], .0052, 22000, .003), {}, rubbed((x, y, z) => smin(HELIOS.arms([x, y, z]), HELIOS.torso([x, y, z]), .055), (p, n) => patina(p, n, false), { reach: .026, deep: [.42, .34, .32] })), patina),
  heliosHead: part(() => new Shape().add(carve((x, y, z) => { const p = [x, y, z]; return max(min(HELIOS.skull(p), heliosHead(p)), 1.42 - y); }, [-.20, 1.40, -.24], [.20, 1.90, .22], .0040, 26000, .0022), {}, rubbed((x, y, z) => min(HELIOS.skull([x, y, z]), heliosHead([x, y, z])), (p, n) => heliosHead(p) < .003 ? [1, .66, .21, .26, 1] : eyes(HELIOS.head(p)) < .0015 ? [1, .86, .60, .16, 1] : patina(p, n, false), { reach: .018, deep: [.46, .34, .30] })), heliosHead, patina),
};
/// Where things are held: for the plans.
export const HOLD = { hero: HEROHOLD, zeus: { left: ZEUS.limbs[0], right: ZEUS.limbs[1], head: ZEUS.onHead }, helios: { left: HELIOS.limbs[0], right: HELIOS.limbs[1], head: HELIOS.onHead, chest: HELIOS.onChest } };
void add; void globe; void rod; void sheet; void box; void lathe; void TAU; void BRONZE;
