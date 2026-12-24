// The anatomy of the game's people as distance fields, limb by limb, so that a statue can take any pose.
// Rest pose: metres, facing +z, the left side at +x; every function takes the folded (left) side.
import { abs, add, ball, clamp, cone, cross as X3, dot, ell, hypot, into, frame, max, min, mix, oell, sign, sin, cos, atan2, smax, smin, sqrt, ss, STILL, sub, turned, unit as N3 } from './math.mjs';
const sph = ball;
export const J = { pelvis: [0, .90, 0], spine: [0, 1.01, 0], chest: [0, 1.16, -.005], neck: [0, 1.395, -.02], head: [0, 1.475, -.002], shoulder: [.194, 1.352, -.022], elbow: [.354, 1.142, -.028], wrist: [.494, .957, .010], hip: [.098, .865, 0], knee: [.116, .475, .012], ankle: [.126, .082, -.025], toe: [.146, .026, .100] };
const U = N3(sub(J.elbow, J.shoulder)), F = N3(sub(J.wrist, J.elbow));
const uF = N3(sub([0, 0, 1], U.map(q => q * U[2]))), uS = X3(U, uF), fF = N3(sub([0, 0, 1], F.map(q => q * F[2]))), fS = X3(F, fF); // S points toward the body/palm side
const HS = 1.10, H = (u, t, n) => add(add(add(J.wrist, F, u * HS), fF, t * HS), fS, -n * HS); // hand frame: along, thumbward, palmward
const palmSide = dot(fS, [-1, 0, 0]) > 0 ? -1 : 1; const hp = (u, t, n) => H(u, t, n * palmSide);
const FING = [[.031, .072, .0112], [.0105, .080, .0116], [-.0100, .075, .0112], [-.0290, .058, .0098]].map(([t, L, r], i) => { const a = hp(.088 - .004 * abs(i - 1), t, .000), c1 = .28 + .04 * i, c2 = .78 + .05 * i, c3 = 1.25, sp = (t - .001) * .10; const b = hp(.088 + L * .44 * cos(c1), t + sp, L * .44 * sin(c1)), c = hp(.088 + L * .44 * cos(c1) + L * .32 * cos(c2), t + sp * 1.2, L * .44 * sin(c1) + L * .32 * sin(c2)), d = hp(.088 + L * .44 * cos(c1) + L * .32 * cos(c2) + L * .24 * cos(c3), t + sp * 1.3, L * .44 * sin(c1) + L * .32 * sin(c2) + L * .24 * sin(c3)); return { p: [a, b, c, d], r: r * HS }; });
const THUMB = [hp(.018, .026, .006), hp(.050, .052, .016), hp(.078, .062, .026), hp(.098, .062, .036)];
function hand(x, y, z) {
  const p = [x - J.wrist[0], y - J.wrist[1], z - J.wrist[2]], u = dot(p, F) / HS, t = dot(p, fF) / HS, n = -dot(p, fS) * palmSide / HS; if (u < -.06 || u > .24) return .05;
  const wd = mix(.027, .038, ss(.0, .075, u)), q = [abs(u - .048) - .036, abs(t - .001) - wd + .012, abs(n - .002) - .0135 + .010]; let d = (hypot(max(q[0], 0), max(q[1], 0), max(q[2], 0)) + min(max(q[0], q[1], q[2]), 0) - .0115) * HS;
  d = smin(d, oell(x, y, z, hp(.034, .026, .010), F, fF, fS, .034, .017, .015), .016); d = smin(d, oell(x, y, z, hp(.040, -.026, .009), F, fF, fS, .036, .013, .012), .014);
  for (const f of FING) { let e = min(cone(x, y, z, f.p[0], f.p[1], f.r * 1.06, f.r * .98), cone(x, y, z, f.p[1], f.p[2], f.r * .98, f.r * .90)); e = min(e, cone(x, y, z, f.p[2], f.p[3], f.r * .90, f.r * .78)); d = smin(d, e, .007); d = smin(d, sph(x, y, z, ...add(f.p[0], fS, .0035 * palmSide), f.r * 1.02), .008); }
  let e = min(cone(x, y, z, THUMB[0], THUMB[1], .0165, .0140), cone(x, y, z, THUMB[1], THUMB[2], .0140, .0125)); e = min(e, cone(x, y, z, THUMB[2], THUMB[3], .0125, .0100)); return smin(d, e, .012);
}
/// The same hand closed around a staff that runs towards the thumb.
function fist(x, y, z) {
  const p = [x - J.wrist[0], y - J.wrist[1], z - J.wrist[2]], u = dot(p, F) / HS, t = dot(p, fF) / HS, n = -dot(p, fS) * palmSide / HS; if (u < -.06 || u > .24) return .05;
  let d = (hypot(max(abs(u - .044) - .030, 0), max(abs(t) - .026, 0), max(abs(n - .000) - .004, 0)) - .0125) * HS;
  for (const [f, r] of [[.031, .0118], [.0105, .0122], [-.0100, .0118], [-.0290, .0104]]) d = smin(d, (hypot(hypot(u - .070, n - .024) - .0225, t - f) - r) * HS, .006);
  const a = hypot(max(abs(u - .030) - .014, 0), t - .034, n - .016) - .0150, b = hypot(max(abs(u - .062) - .018, 0), t - .047 , n - .040) - .0118; return smin(d, smin(a, b, .016) * HS, .012);
}
const along = (A, B, t) => [mix(A[0], B[0], t), mix(A[1], B[1], t), mix(A[2], B[2], t)];
const biC = add(along(J.shoulder, J.elbow, .54), uF, .016), trC = add(along(J.shoulder, J.elbow, .46), uF, -.017), brC = add(add(along(J.elbow, J.wrist, .24), fF, .010), fS, -palmSide * -.008), flC = add(along(J.elbow, J.wrist, .28), fF, -.012);
export function upperArm(x, y, z) {
  let d = cone(x, y, z, J.shoulder, J.elbow, .049, .0365); d = smin(d, oell(x, y, z, biC, U, uF, uS, .080, .036, .037), .022); d = smin(d, oell(x, y, z, trC, U, uF, uS, .088, .034, .038), .022);
  return smin(d, ell(x, y, z, .204, 1.334, -.020, .062, .084, .064), .034); // deltoid
}
export function foreArm(x, y, z, grips = false) {
  let d = cone(x, y, z, J.elbow, J.wrist, .0385, .0262); d = smin(d, oell(x, y, z, brC, F, fF, fS, .082, .030, .034), .020); d = smin(d, oell(x, y, z, flC, F, fF, fS, .080, .028, .034), .020); d = smin(d, sph(x, y, z, J.elbow[0] + .004, J.elbow[1] + .002, J.elbow[2] - .024, .021), .018);
  return smin(d, grips ? fist(x, y, z) : hand(x, y, z), .020);
}
export function thigh(x, y, z) {
  let d = cone(x, y, z, [.094, .865, 0], J.knee, .090, .0535); d = smin(d, ell(x, y, z, .108, .690, .030, .062, .150, .056), .030); d = smin(d, ell(x, y, z, .088, .565, .030, .032, .058, .034), .024); d = smin(d, ell(x, y, z, .150, .600, .022, .026, .080, .034), .024); d = smin(d, ell(x, y, z, .104, .680, -.040, .055, .130, .048), .030);
  return smin(d, ell(x, y, z, .117, .478, .046, .031, .036, .024), .020);
}
export function shin(x, y, z) {
  let d = cone(x, y, z, J.knee, [.126, .10, -.022], .0480, .0310); d = smin(d, ell(x, y, z, .140, .345, -.036, .036, .100, .044), .024); d = smin(d, ell(x, y, z, .104, .338, -.034, .031, .088, .040), .026); d = smin(d, cone(x, y, z, [.119, .43, .040], [.124, .16, .012], .020, .017), .024);
  d = smin(d, sph(x, y, z, .154, .092, -.026, .0155), .014); d = smin(d, sph(x, y, z, .098, .100, -.022, .0165), .014); d = smin(d, cone(x, y, z, [.126, .16, -.052], [.127, .05, -.066], .0145, .020), .018); // ankle bones, tendon
  let f = ell(x, y, z, .127, .038, -.052, .036, .040, .040); f = smin(f, cone(x, y, z, [.127, .078, -.010], [.140, .036, .080], .036, .026), .030); f = smin(f, ell(x, y, z, .146, .026, .078, .047, .026, .046), .022); f = smin(f, cone(x, y, z, [.154, .024, -.03], [.170, .020, .070], .022, .018), .022);
  for (const [tx, tz, r, L] of [[.118, .108, .0165, .036], [.1385, .114, .0122, .028], [.156, .110, .0115, .024], [.1715, .102, .0108, .020], [.184, .090, .0102, .016]]) f = smin(f, cone(x, y, z, [tx, .021, tz], [tx + (tx - .13) * .10, .0145, tz + L], r, r * .86), .008);
  f = smax(f, -y + .0008, .008); return smin(d, f, .026);
}
export function torso(x, y, z) { // x already folded
  let d = ell(x, y, z, 0, 1.215, -.010, .146, .170, .104); d = smin(d, ell(x, y, z, 0, 1.040, -.002, .126, .150, .090), .070); d = smin(d, ell(x, y, z, 0, .905, -.006, .142, .110, .102), .070); d = smin(d, ell(x, y, z, .066, .865, -.052, .076, .080, .066), .030);
  d = smin(d, cone(x, y, z, [.02, 1.335, -.022], [.168, 1.347, -.024], .062, .050), .045); d = smin(d, ell(x, y, z, .104, 1.175, -.042, .058, .130, .054), .045);
  d = smin(d, cone(x, y, z, [.012, 1.478, -.036], [.158, 1.376, -.032], .046, .036), .045); // trapezius
  const pr = [.96, .28]; const X = (x - .072) * pr[0] + (y - 1.262) * pr[1], Y = -(x - .072) * pr[1] + (y - 1.262) * pr[0]; let pc = ell(X, Y, z, 0, .004, .060, .088, .060, .034); d = smin(d, pc, .034); // pectoral
  d = smin(d, ell(x, y, z, .086, 1.245, -.088, .058, .072, .026), .030); // shoulder blade
  for (const [ay, r] of [[1.128, .023], [1.078, .023], [1.028, .025]]) d = smin(d, ell(x, y, z, .031, ay, .076, .029, r, .0165), .018); d = smin(d, ell(x, y, z, .096, 1.045, .028, .026, .075, .044), .030);
  d = smax(d, -cone(x, y, z, [0, .97, -.108], [0, 1.33, -.128], .010, .012), .030); d = smax(d, -cone(x, y, z, [0, 1.00, .099], [0, 1.30, .114], .004, .006), .022); d = smax(d, -sph(x, y, z, 0, .992, .094, .0075), .010);
  return smin(d, cone(x, y, z, [.016, 1.372, .046], [.150, 1.385, .002], .0100, .0115), .020); // collarbone
}
export const EY = [.0375, 1.640, .0765], ER = .0225;
export function head(x, y, z) {
  let d = ell(x, y, z, 0, 1.683, -.020, .1000, .1160, .1200); d = smin(d, ell(x, y, z, 0, 1.600, .022, .0780, .1050, .0800), .040); d = smin(d, cone(x, y, z, [.066, 1.578, -.004], [.022, 1.514, .072], .0230, .0215), .034); d = smin(d, sph(x, y, z, 0, 1.517, .084, .0225), .022); // skull, jaw, chin
  d = smin(d, ell(x, y, z, .056, 1.608, .062, .029, .023, .026), .026); d = smin(d, cone(x, y, z, [.006, 1.671, .092], [.060, 1.671, .066], .0120, .0095), .020); // cheekbone, brow
  d = smax(d, -ell(x, y, z, EY[0], EY[1] - .001, .110, .0285, .0175, .024), .018); // socket
  d = smin(d, cone(x, y, z, [0, 1.662, .0935], [0, 1.604, .1205], .0096, .0138), .016); d = smin(d, sph(x, y, z, .0142, 1.599, .1070, .0102), .010); d = smax(d, -ell(x, y, z, .0082, 1.5905, .1150, .0042, .0050, .0066), .005); // nose
  d = smin(d, ell(x, y, z, 0, 1.560, .0830, .0330, .0230, .0240), .020); d = smin(d, ell(x, y, z, .0100, 1.5665, .1030, .0210, .0064, .0085), .007); d = smin(d, ell(x, y, z, 0, 1.5525, .1005, .0250, .0080, .0100), .007);
  { const my = 1.5597 + .10 * x * x / .03 - .0016; d = smax(d, -(hypot(max(abs(x) - .0280, 0), y - my, max(.0980 - z, 0)) - .0017), .0045); } d = smax(d, -sph(x, y, z, .0325, 1.5625, .0960, .0042), .008);
  // eyelids wrap the eyeball, with an almond opening
  const ex = x - EY[0], ey = y - EY[1], rr = hypot(ex, ey, z - EY[2]); let lid = rr - (ER + .0034); const t = ex / .0245, o = max(0, 1 - t * t), up = .0104 * sqrt(o) + .0008 * ex / .02, lo = -.0084 * o; const slit = max(ey - up, lo - ey, abs(ex) - .0245, EY[2] - z); d = smin(d, lid, .007); d = smax(d, -max(slit, -(rr - ER + .004)), .0022); 
  // ear
  const ax = x - .0955 - (.012) * clamp((-.012 - z) / .03, -1, 1), ay = y - 1.622, az = z + .018, Y = ay * .97 + az * .22, Z = -ay * .22 + az * .97; let e = ell(ax, Y, Z, 0, 0, 0, .0095, .0350, .0235); e = smax(e, -ell(ax, Y, Z, .0085, .004, .003, .0075, .0220, .0130), .005); e = smin(e, sph(ax, Y, Z, .0, -.026, .006, .0085), .008); d = smin(d, e, .008);
  return d;
}
export const neck = (x, y, z) => { let d = cone(x, y, z, [0, 1.350, -.030], [0, 1.540, -.010], .0680, .0585); d = smin(d, cone(x, y, z, [.050, 1.545, -.024], [.014, 1.372, .040], .0120, .0125), .018); return smin(d, sph(x, y, z, 0, 1.455, .043, .0085), .020); };

// ---------- posing ----------
/// A rest frame that is laid onto a new place and direction. `side` -1 mirrors it for the right half of the body.
const laid = (o, d, f, o1, d1, f1, side) => {
  const e = N3(d), g = N3(sub(f, e.map(q => q * dot(f, e)))), s = X3(e, g), E = N3(d1), G = N3(sub(f1, E.map(q => q * dot(f1, E)))), S = X3(E, G).map(q => q * side);
  return p => { const q = sub(p, o1), a = dot(q, E), b = dot(q, G), c = dot(q, S); return [o[0] + e[0] * a + g[0] * b + s[0] * c, o[1] + e[1] * a + g[1] * b + s[1] * c, o[2] + e[2] * a + g[2] * b + s[2] * c]; };
};
const LEN = { arm: hypot(...sub(J.elbow, J.shoulder)), fore: hypot(...sub(J.wrist, J.elbow)), thigh: hypot(...sub(J.knee, J.hip)), shin: hypot(...sub(J.ankle, J.knee)) };
/// The bend of a limb: from `a` to `c` with bones of length p and q, the joint pointing towards `hint`.
export function bend(a, c, p, q, hint) {
  const d = sub(c, a), l = min(hypot(...d), (p + q) * .9995), e = N3(d), x = (p * p - q * q + l * l) / (2 * l), h = sqrt(max(p * p - x * x, 0)), n = N3(sub(hint, e.map(v => v * dot(hint, e))));
  return add(add(a, e, x), n, h);
}
/// pose: { chest: turn about the waist [x, y, z], head: [x, y, z], hands: [[place, hint for the elbow, hint for the thumb side] left, right], feet: [[ankle, hint for the knee, way the toes point] left, right] } in rest space.
export function figure(pose) {
  const about = (o, r) => { const t = v => turned(turned(turned(v, [0, 0, 1], r[2]), [1, 0, 0], r[0]), [0, 1, 0], r[1]); return frame(o, t([1, 0, 0]), t([0, 1, 0]), t([0, 0, 1])); };
  const c = about([0, 1.0, 0], pose.chest || [0, 0, 0]), lift = (f, o, p) => { const q = sub(p, o); return add(add(add(f.o, f.x, q[0]), f.y, q[1]), f.z, q[2]); }, chestTo = p => lift(c, [0, 1.0, 0], p);
  const neckAt = chestTo([0, 1.44, -.018]), h = about(neckAt, pose.head || [0, 0, 0]), rest = (f, o, p) => add(into(f, p), o);
  const limbs = [];
  [1, -1].forEach((side, i) => {
    const mir = v => [v[0] * side, v[1], v[2]], [hand_, eh, th, grips] = pose.hands[i], sh = chestTo(mir(J.shoulder)), el = bend(sh, hand_, LEN.arm, LEN.fore, eh), wr = add(el, N3(sub(hand_, el)), LEN.fore);
    const fold = v => sub(v, [0, 0, 0]);
    limbs.push({ side, sh, el, wr, grips, up: laid(J.shoulder, U, uF, sh, sub(el, sh), N3(sub(wr, el)).map((q, k) => q + .001 * eh[k] - 0), side), lo: laid(J.elbow, F, fF, el, sub(wr, el), th, side) });
    const [an, kh, toe] = pose.feet[i], hp0 = mir(J.hip), kn = bend(hp0, an, LEN.thigh, LEN.shin, kh), a1 = add(kn, N3(sub(an, kn)), LEN.shin);
    Object.assign(limbs[i], { kn, an: a1, th: laid(J.hip, sub(J.knee, J.hip), [0, 0, 1], hp0, sub(kn, hp0), kh, side), sn: laid(J.knee, sub(J.ankle, J.knee), [0, 0, 1], kn, sub(a1, kn), toe, side) });
    { // the middle of what a closed hand holds
      const l = limbs[i], e = N3(sub(l.wr, l.el)), g = N3(sub(th, e.map(q => q * dot(th, e)))), s = X3(e, g).map(q => q * side), palm = dot(fS, [0, 0, 0]) + 1; void palm;
      l.grip = add(add(l.wr, e, .070 * HS), s, -palmSide * .024 * HS); l.along = g;
    }
  });
  const cf = p => rest(c, [0, 1.0, 0], p), hf = p => rest(h, [0, 1.44, -.018], p);
  const near = (p, a, r) => (p[0] - a[0]) ** 2 + (p[1] - a[1]) ** 2 + (p[2] - a[2]) ** 2 < r * r;
  const parts = {
    chest: cf, head: hf, limbs,
    torso: p => { const q = cf(p), k = ss(.93, 1.06, p[1]), m = [mix(p[0], q[0], k), mix(p[1], q[1], k), mix(p[2], q[2], k)]; return torso(abs(m[0]), m[1], m[2]); },
    skull: p => { const q = hf(p); return q[1] < 1.30 ? 1 : smin(head(abs(q[0]), q[1], q[2]), neck(abs(q[0]), q[1], q[2]), .022); },
    arms: p => { let d = 1; for (const l of limbs) { if (near(p, l.sh, .5)) d = min(d, upperArm(...l.up(p))); if (near(p, l.el, .62)) d = smin(d, foreArm(...l.lo(p), l.grips), .02); } return d; },
    legs: p => { let d = 1; for (const l of limbs) { if (near(p, l.kn, .62)) d = smin(d, thigh(...l.th(p)), .01); if (near(p, l.an, .62)) d = smin(d, shin(...l.sn(p)), .022); } return d; },
    /// The place of a point given in the rest space of the chest or the head.
    onChest: chestTo, onHead: p => lift(h, [0, 1.44, -.018], p),
  };
  parts.all = p => smin(smin(smin(parts.torso(p), parts.skull(p), .030), parts.arms(p), .030), parts.legs(p), .026);
  return parts;
}
