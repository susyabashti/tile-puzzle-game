// Sculpture: gods, heroes and animals, carved as distance fields.
import { abs, atan2, ball, clamp, cone, ell, hypot, max, min, mix, noise, PI, sin, smax, smin, ss, tube } from './math.mjs';
import { carve, Shape } from './mesh.mjs';
import { figure } from './body.mjs';
import { GOLD, LAPIS, RED, WHITE as MARBLE } from './paint.mjs';

const metal = (c, r = .28) => [...c, r, 1];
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
/// Two horses abreast share a shape; four make a team.
const beast = (f, lo, hi, h, tris, paint) => { const g = carve(f, lo, hi, h, tris, .005); return new Shape().add(g, {}, rubbed(f, paint, { reach: .035 })); };

// ---------- the parts, by name ----------
const src = [mane, locks, curls, hairCap, beard, peplos, himation, statuette, stand].map(f => typeof f === 'object' ? JSON.stringify(f) : f.toString()).join('');
const part = (make, ...uses) => ({ make, slow: true, source: src + uses.map(f => f.toString()).join('') });
const isGold = c => c === GOLD ? 1 : 0;
/// Painted marble: hair, a cloth in one strong colour, a belt and a hem of another. `hem` is how high the cloth begins.
const marblePaint = (hair = [.42, .20, .07], cloth = [.90, .85, .76], trim = LAPIS, hem = .06) => (p, n, b, d) => d.hair < .004 ? [...hair, .5, 0] : d.cloth < .005 ? ((p[1] > 1.02 && p[1] < 1.08) || p[1] < hem + .075 ? [...trim, .35, isGold(trim)] : [...cloth, .55, 0]) : [...MARBLE, .42, 0];
export const STATUES = {
  lion: part(() => beast(lionField, [-.26, -.01, -.78], [.26, .92, .72], .0095, 9000, p => p[2] > .18 && p[1] > .45 && hypot(p[0], p[1] - .72, (p[2] - .52)) > .115 ? metal([1, .64, .20], .3) : [...MARBLE, .42, 0]), lionField, beast),
  elder: part(() => statuette(1, { dress: b => himation(b), wig: (x, y, z) => min(mane(x, y, z), beard(x, y, z)), pose: { hands: [[[.20, 1.10, .20], [1, -.3, -.4], [-.7, .5, .6]], [[-.36, .95, .12], [-.6, 0, -1], [.3, 0, 1]]], head: [.05, -.2, 0] } }, marblePaint([.70, .62, .52], [.93, .56, .13], RED, .22)), marblePaint),
  hero: part(() => statuette(1, { legs: .76, dress: b => himation(b, { hem: .62, side: -1 }), wig: (x, y, z) => mane(x, y, z), pose: { hands: [[[.44, 1.42, .16], [1, -.3, -.5], [0, 1, 0], true], [[-.33, .93, .08], [-.6, 0, -1], [.3, 0, 1]]], head: [0, .3, 0] }, extra: p => cone(...p, [HEROHOLD[0], .02, HEROHOLD[2]], [HEROHOLD[0], 2.05, HEROHOLD[2]], .014, .012) }, marblePaint([.40, .18, .06], [.030, .155, .56], GOLD, .60)), marblePaint),
};
