// Every carved surface in the game, described as a height, a colour and a finish at one point.
// The baker (Bake.metal) turns these into textures once, when the game starts.
#pragma once
#include "Common.h"

struct Surf {
    float h, metal, sss, rough;
    float3 alb;
};

struct Carver {
    texture2d<float> uG, uInk;
    int kind;
    float seed, uDom, uInkS, glyphSize;

    float4 bic(texture2d<float> t, float2 uv, float S) {  // B-spline sampling keeps the distance field smooth, so metal reflections stay clean
        float2 x = uv * S - .5, f = fract(x);
        x -= f;
        float2 f2 = f * f, f3 = f2 * f;
        float2 w0 = (1. - f) * (1. - f) * (1. - f) / 6., w1 = (4. - 6. * f2 + 3. * f3) / 6., w3 = f3 / 6., w2 = 1. - w0 - w1 - w3, g0 = w0 + w1,
               g1 = w2 + w3;
        float2 a = (x - .5 + w1 / g0 + .0) / S, b = (x + 1.5 + w3 / g1) / S;
        return (t.sample(kLinear, float2(a.x, a.y)) * g0.x + t.sample(kLinear, float2(b.x, a.y)) * g1.x) * g0.y +
               (t.sample(kLinear, float2(a.x, b.y)) * g0.x + t.sample(kLinear, float2(b.x, b.y)) * g1.x) * g1.y;
    }

    float4 glyph(float2 p) {
        float4 g = bic(uG, p + .5, glyphSize);
        return g;
    }

    float ink(float2 p) { return bic(uInk, p / uDom + .5, uInkS).r; }

    float4 inkv(float2 p) { return bic(uInk, p / uDom + .5, uInkS); }

    float along(float2 p) {
        float2 a = abs(p);
        return a.x > a.y ? p.y : p.x;
    }

    float milg(float e, float2 p, float half_, float r, float n) {  // a row of tiny soldered gold beads, n to a side, meeting in the corners
        float pt = 2. * half_ / n, f = (fract(along(p) / pt + .5) - .5) * pt;
        return sqrt(max(0., 1. - (f * f + e * e) / (r * r)));
    }

    float3 pal(float i) {
        i = gmod(floor(i + .5), 4.);
        return i < .5 ? float3(.012, .075, .38) : i < 1.5 ? float3(.50, .050, .018) : i < 2.5 ? float3(.012, .32, .29) : float3(.74, .40, .045);
    }

    float3 rock(float2 p, thread float& rough) {  // the quarry this temple was cut from
        float n = fbm(p * 3.1 + seed), f = fbm(p * 17. + seed), b = fbm(float2(p.x * 1.3, p.y * 9.) + n * 1.5 + seed);
        float3 c;
        c = mix(float3(.35, .260, .185), float3(.64, .530, .410), n);
        c = mix(c, float3(.76, .67, .55), sstep(.5, .8, b) * .5);
        c = mix(c, float3(.44, .21, .085), sstep(.56, .76, fbm(p * 1.6 + 3. + seed)) * .20);
        c *= .76 + .36 * f;
        rough = .80 + .14 * f;
        return c;
    }


    float3 gem(float2 p, int k, thread float& metal, thread float& rough) {
        float2 w = p + .10 * float2(fbm(p * 4. + seed), fbm(p * 4. + seed + 9.));
        float n = fbm(w * 6. + seed), f = fbm(w * 19. + seed), v2 = 1. - abs(2. * fbm(w * 5. + seed + 20.) - 1.);
        metal = 0.;
        rough = .13 + .09 * f;
        float3 c;
        if (k == 1) {
            c = mix(float3(.002, .020, .24), float3(.006, .110, .78), sstep(.25, .75, n));
            float v = sstep(.60, .74, fbm(w * float2(7., 12.) + 31.));
            c = mix(c, float3(.16, .28, .66), v * .40);
            c = mix(c, float3(.32, .42, .72), sstep(.955, .995, v2) * .45);
            float3 q = voro(p * 44. + seed);
            float py = step(q.x, .24) * step(.84, q.z);
            metal = py;
            c = mix(c, kGold, py);
        } else if (k == 2) {
            float b = .5 + .5 * sin(46. * (fbm(w * 2.6 + 5.) + .28 * p.y)), b2 = .5 + .5 * sin(150. * (fbm(w * 2.6 + 5.) + .28 * p.y));
            c = mix(float3(.001, .075, .030), float3(.002, .40, .140), b * .6 + .25 * n + .15 * b2);
            c = mix(c, float3(.04, .74, .32), pow(b, 9.) * .45);
        } else if (k == 3) {
            c = mix(float3(.22, .001, .008), float3(.80, .006, .022), sstep(.2, .8, n));
            c = mix(c, float3(.8, .05, .03), sstep(.62, .82, f) * .25);
            c = mix(c, float3(.95, .25, .14), sstep(.965, .995, v2) * .35);
        } else if (k == 4) {
            float z = .5 + .5 * sin(30. * (p.x * .5 + p.y * .86 + .22 * n));
            c = mix(float3(.085, .004, .24), float3(.34, .030, .80), sstep(.2, .85, n * .7 + z * .3));
            c = mix(c, float3(.55, .28, .85), sstep(.66, .85, f) * .3);
            c = mix(c, float3(.62, .42, .92), sstep(.96, .995, v2) * .4);
        } else if (k == 5) {
            float v = fbm(float2(p.x * 3., p.y * 8.) + n * 2.);
            c = mix(float3(.30, .42, .54), float3(.62, .74, .82), v);
            c = mix(c, float3(.22, .33, .42), sstep(.56, .70, fbm(w * 9. + 3.)) * .6);
            c = mix(c, float3(.62, .44, .24), sstep(.965, .995, v2) * .4);
        } else if (k == 6) {
            c = mix(float3(.012, .012, .020), float3(.05, .035, .09), n);
            rough = .07;
        } else {
            c = mix(float3(.52, .070, .001), float3(1.0, .300, .001), sstep(.2, .8, n));
            float3 q = voro(w * 13.);
            c *= .80 + .32 * sstep(0., .4, q.x);
            c = mix(c, float3(1., .42, .05), sstep(.965, .995, v2) * .4);
        }
        return c;
    }

    float3 accent(int k) {
        return k == 0   ? float3(.48, .012, .004)
               : k == 1 ? float3(.004, .006, .022)
               : k == 2 ? float3(.012, .44, .42)
               : k == 3 ? float3(.012, .07, .46)
               : k == 4 ? float3(.72, .10, .34)
               : k == 5 ? float3(.10, .33, .72)
                        : float3(.75, .80, .95);
    }

    float worn(float d, float2 p, float a) { return d + a * (fbm(p * 7. + seed) - .5) + a * .5 * (vn(p * 31.) - .5); }

    float tileSd(float2 p) { return sdRB(p, float2(.434), .085); }

    Surf rune(float2 p, bool m) {
        Surf s;
        float e = max(-tileSd(p), 0.);
        float4 g = glyph(p);
        float ins = max(-g.x, 0.), cr = cut(max(g.y, 0.), .0055), up = max(-g.z, 0.);
        float big = sstep(.0009, .0026, g.w), inl = bead(ins - .0125, .0030) * big;  // a milled line just inside every edge
        float cab = kind <= 6 ? sstep(.0085, .0115, up) : 0., collar = kind <= 6 ? bead(up - .0055, .0055) * step(.0001, up) : 0.;
        float h, me, groove = 0., bd = 0.;
        // hand-hammered gold, a soldered row of beads, corner claws, polished cabochon
        float dn = dents(p * 21. + seed) * .62 + dents(p * 43. + seed * 2.) * .38, hm = sstep(.010, .020, e) * sstep(.060, .052, e);
        float bez = .112 + .090 * rnd(e, .024) - .0105 * dn * hm - .010 * sstep(.0560, .0590, e) - .028 * sstep(.0605, .0635, e) +
                    .050 * (bd = milg(e - .0745, p, .3595, .0125, 26.)) + .034 * bead(e - .0965, .0085);
        float2 cu = clamp(p / .34, -1., 1.);
        float field = .140 + .052 * sqrt((1. - cu.x * cu.x * .92) * (1. - cu.y * cu.y * .92)), k = sstep(.1035, .1070, e);
        h = mix(bez, field, k);
        groove = sstep(.060, .063, e) * sstep(.0885, .0860, e);
        float2 cq = .334 - abs(p);
        float cl = length(cq) - .058;
        float claw = step(cl, 0.) * k;
        h += claw * (.030 * rnd(-cl, .022) - .010 * bead(cl + .018, .0035) - .008 * cut(abs(cq.x - cq.y), .0035) * step(.018, length(cq)));
        float gb = h, gl = .022 * rnd(ins, .013) + .35 * sqrt(g.w) * sstep(0., .03, ins) - .0011 * dents(p * 46. + 3.) * sstep(.01, .03, ins);
        if (g.x < 0.)
            h = gb + gl - .0125 * cr * sstep(0., .010, ins) - .0065 * inl + .010 * rnd(up, .014) * step(.0001, up) + .010 * collar +
                .020 * cab * rnd(max(up - .0085, 0.), .05);
        else
            h -= .012 * exp(-g.x * g.x / 1.3e-4);
        s.h = h;
        s.metal = 0.;
        s.alb = float3(0);
        s.rough = .3;
        s.sss = 0.;
        if (!m) return s;
        float sm, sr, tn = fbm(p * 9. + seed), fig = sstep(.0015, -.0015, g.x);
        float3 st = gem(p, kind, sm, sr);
        float3 au = mix(kGold * float3(.80, .70, .52), kGold, sstep(.25, .75, tn));
        groove *= 1. - sstep(.15, .6, bd);
        float dirt = max(max(cr * fig * .85, inl * fig * .5), groove * .55);
        me = max(max(1. - sstep(.1035, .1060, e), fig), claw);
        s.alb = mix(st, mix(au, float3(.26, .105, .028), dirt * .80), me);
        s.metal = max(me, sm * (1. - me));
        s.rough = mix(sr, .215 + .15 * tn + .18 * dirt, me);
        s.sss = (1. - me) * (kind == 5 ? .28 : kind == 6 ? .0 : kind == 0 ? .8 : 1.) * 1.;
        if (cab > 0.) {
            float q = fbm(p * 30. + seed);
            s.alb = mix(s.alb, accent(kind) * (.6 + .8 * q), cab);
            s.metal *= 1. - cab;
            s.rough = mix(s.rough, .07, cab);
            s.sss = mix(s.sss, kind == 6 || kind == 1 ? .2 : .75, cab);
        }
        return s;
    }

    Surf keystone(float2 p, bool m) {
        Surf s;
        float e = max(-worn(sdRB(p, float2(.462), .05), p, .006), 0.);
        float4 g = glyph(p - float2(0, .005));
        float ins = max(-g.x, 0.), cr = cut(max(g.y, 0.), .007);
        float gr = sstep(.066, .070, e) * sstep(.092, .088, e), g2 = sstep(.102, .104, e) * sstep(.112, .110, e);
        float cor = length(.335 - abs(p));
        float ros = sstep(.036, .033, cor) * step(e, .2);
        float h = .10 + .30 * rnd(e, .045) - .022 * gr - .012 * g2;
        h += .005 * (fbm(p * 22.) - .5) - .012 * sstep(.72, .86, fbm(p * 13. + 4.)) * step(.002, g.x) * (1. - gr);
        h += ros * (.018 * rnd(.036 - cor, .02) - .006 * cut(abs(cor - .018), .003));
        h += g.x < 0. ? .030 * rnd(ins, .012) - .015 * cr : -.010 * exp(-g.x * g.x / 2.0e-4);
        s.h = h;
        s.metal = 0.;
        s.alb = float3(0);
        s.rough = .8;
        s.sss = 0.;
        if (!m) return s;
        s.alb = mix(float3(.60, .52, .40), float3(.72, .65, .53), fbm(p * 4.)) * (.68 + .50 * fbm(p * 9. + 2.));
        s.rough = .74;
        float me = max(max(sstep(.002, -.002, g.x), gr), max(g2, ros)), tn = fbm(p * 9.);
        s.alb = mix(s.alb, mix(kGold * float3(.8, .7, .52), kGold, tn) * mix(1., .35, cr * step(g.x, 0.)), me);
        s.rough = mix(s.rough, .23 + .16 * tn, me);
        s.metal = me;
        return s;
    }

    Surf slab(float2 p, bool m) {
        Surf s;
        float e = max(-worn(sdRB(p, float2(.49), .03), p * 1.5, .014), 0.);
        float2 w = p + .05 * float2(fbm(p * 5. + seed), fbm(p * 5. + seed + 4.));
        float3 v = voro(w * 2.7 + seed);
        float ck = cut(v.y, .026) * sstep(.0, .05, e), fine = cut(voro(w * 7. + seed).y, .018) * sstep(.50, .62, fbm(p * 4. + seed)),
              hair = cut(voro(w * 17. + seed).y, .03) * sstep(.60, .72, fbm(p * 6. + seed + 2.));
        float tilt = (v.z - .5) * .035 + .03 * dot(p, float2(v.z - .5, fract(v.z * 7.) - .5));
        s.h = .045 + .090 * rnd(e, .020) + tilt - .10 * ck - .022 * fine - .008 * hair + .010 * (fbm(p * 15. + seed) - .5);
        s.metal = 0.;
        s.alb = float3(0);
        s.rough = .9;
        s.sss = 0.;
        if (!m) return s;
        // faience: a thick turquoise glaze, deeper where it has run together, worn down to the pale body along the rim
        float n = fbm(p * 3.4 + seed), q = fbm(p * 19. + seed), run = fbm(float2(p.x * 9., p.y * 2.2) + seed);
        float3 glaze = mix(float3(.002, .215, .260), float3(.010, .560, .540), sstep(.22, .78, n * .65 + run * .35));
        glaze = mix(glaze, float3(.16, .86, .76), sstep(.62, .86, q) * .35) * (.86 + .28 * v.z);
        float bare = sstep(.020, .004, e) * sstep(.40, .58, fbm(p * 8. + seed + 2.));
        s.alb = mix(glaze, float3(.88, .78, .58), bare) * mix(1., .16, ck) * mix(1., .45, fine) * mix(1., .72, hair);
        s.rough = mix(.13 + .07 * q, .80, max(bare, ck));
        s.sss = max(ck, .6 * fine);  // where the light shows through
        return s;
    }

    Surf flr(float2 p, bool m) {
        Surf s;
        float st;
        {
            float2 k1 = float2(.809017, -.587785), k2 = float2(-k1.x, k1.y), z = float2(abs(p.x), p.y);
            z -= 2. * max(dot(k1, z), 0.) * k1;
            z -= 2. * max(dot(k2, z), 0.) * k2;
            z.x = abs(z.x);
            z.y -= .27;
            float2 ba = .40 * float2(-k1.y, k1.x) - float2(0., 1.);
            float hh = clamp(dot(z, ba) / dot(ba, ba), 0., .27);
            st = length(z - ba * hh) * sign(z.y * ba.x - z.x * ba.y);
        }
        float2 c = .5 - abs(p);
        float ln = min(c.x, c.y);
        float ge = sstep(.011, .008, ln);
        float cor = length(c);
        ge = max(ge, sstep(.074, .070, cor));
        float bw = sstep(.004, .001, abs(st - .022));
        s.h = .012 * sstep(.014, .004, ln) + .012 * sstep(.078, .066, cor) - .006 * cut(abs(cor - .048), .005) + .006 * sstep(.006, -.004, st);
        s.metal = 0.;
        s.alb = float3(0);
        s.rough = .2;
        s.sss = 0.;
        if (!m) return s;
        float n = fbm(p * 7.), q = fbm(p * 23.);
        s.alb = mix(float3(.002, .012, .085), float3(.004, .036, .235), n) * (.75 + .5 * q);
        float me = max(max(ge, sstep(.004, -.004, st)), bw);
        s.alb = mix(s.alb, kGold * (.75 + .3 * n), me);
        s.metal = me;
        s.rough = mix(.10, .26 + .14 * n, me);
        return s;
    }

    float outer(float2 p) {
        float body = sdRB(p - float2(0, .1), float2(4.98, 5.2), .06);
        float corn = sdRB(p - float2(0, 5.02), float2(5.34 - .32 * sstep(5.2, 4.7, p.y), .40), .06);
        float sill = sdRB(p - float2(0, -4.86), float2(5.30, .52), .07);
        return min(body, min(corn, sill));
    }

    Surf frame(float2 p, bool m) {
        Surf s;
        float o = -worn(outer(p), p * .6, .030), in_ = sdRB(p, float2(4.06), .05), e = max(min(o, in_), 0.);
        float lint = sstep(4.40, 4.43, p.y), sill = sstep(-4.40, -4.43, p.y), colm = (1. - lint) * (1. - sill);
        float4 iv = inkv(p);
        float ik = sstep(.30, .70, iv.r), raised = iv.g;
        float h = .24 + .24 * rnd(e, .10) + .12 * lint + .10 * sill, gold = 0., paint = 0., dark = 0.;
        float3 pc = float3(0);
        // torus roll, bound with ribbon
        float tr = bead(p.y - 4.455, .060), rb = sstep(.62, .70, abs(fract(p.x * 1.6 + (p.y - 4.455) * 2.2) - .5) * 2.);
        h += tr * (.075 + .012 * rb);
        h += .05 * bead(p.y + 4.455, .050);
        gold = max(gold, rb * step(.05, tr));
        // cavetto cornice: a row of painted leaves
        float cv = sstep(5.005, 5.020, p.y) * sstep(5.385, 5.370, p.y), lx = p.x * 3.5 + .5, li = floor(lx), lf = abs(fract(lx) - .5),
              lt = 5.335 - .9 * lf * lf * step(0., lf), lfm = sstep(.415, .385, lf) * sstep(lt + .008, lt - .008, p.y);
        h += cv * (.05 * (p.y - 5.0) + .030 * lfm * sqrt(max(0., 1. - lf * lf * 5.2)) - .016);
        float rib = cut(abs(lf), .035) * lfm * cv;
        h -= .010 * rib;
        float cedge = cv * (1. - sstep(.0, .03, abs(lf - .40))) * step(p.y, lt);
        paint = max(paint, cv * lfm);
        pc = gmod(li, 2.) < .5 ? pal(0.) : gmod(li, 4.) < 1.5 ? pal(1.) : pal(2.);
        gold = max(gold, max(cedge, cv * bead(p.y - 5.010, .014)));
        // joints between dressed blocks
        float row = floor((p.y + 4.4) / 1.1);
        float jy = abs(fract((p.y + 4.4) / 1.1) - .5) * 1.1;
        float jo = cut(.55 - jy, .014) * colm;
        float jx = abs(fract(p.x / 1.9 + .5 * step(0., p.y)) - .5) * 1.9;
        jo = max(jo, cut(.95 - jx, .013) * (1. - colm) * sstep(4.51, 4.56, abs(p.y)) * (1. - cv));
        float bid = h11(row * 3.1 + sign(p.x) * 7. + floor(p.x / 1.9 + .5 * step(0., p.y)) * 13. * (1. - colm) + 3.);
        float pit = sstep(.64, .80, fbm(p * 5.5 + seed)), chis = sin((p.x * .8 + p.y) * 58. + 5. * fbm(p * 3.)) * sstep(.40, .62, fbm(p * 1.9 + 9.)),
              chip = sstep(.60, .72, fbm(p * 3.3 + 21.)) * sstep(.20, .03, min(o, e));
        h -= .042 * jo;
        h -= .020 * pit + .045 * chip;
        h += .016 * (fbm(p * 9.) - .5) + .0030 * chis;
        // hieroglyph panels, each in a painted block border
        float pn = sdRB(float2(abs(p.x) - 4.575, p.y), float2(.250, 4.02), .03);
        float inP = sstep(.006, -.006, pn);
        h -= .026 * inP;
        float gb = sstep(.0225, .0185, abs(pn - .020));
        h += .014 * gb;
        gold = max(gold, gb);
        float rowl = abs(fract((p.y + .015) / .605) - .5) * .605;
        float sepl = sstep(.0085, .0055, abs(rowl - .3025)) * sstep(-.012, -.02, pn);
        h -= .010 * sepl;
        gold = max(gold, sepl);
        h -= .048 * ik * (1. - raised);
        h += .030 * sstep(.25, .75, raised);
        // gold rope round the opening
        float lip = sstep(.150, .146, in_) * step(0., in_), rope = bead(in_ - .082, .052),
              tw = .5 + .5 * cos(6.2832 * (along(p) / .115 + (in_ - .082) * 6.5));
        h += lip * (rope * (.040 + .016 * tw) + .020 * bead(in_ - .017, .014) + .014 * bead(in_ - .143, .008));
        gold = max(gold, lip);
        dark = max(dark, lip * rope * pow(1. - tw, 3.) * .8);
        // sand tube bed and power sockets
        float tb = sdRB(p - float2(0, 4.77), float2(3.55, .17), .17);
        h = mix(h, .20 + .6 * tb * tb, sstep(.01, -.01, tb));
        float trm = sstep(.062, .058, abs(tb - .055));
        h += .040 * bead(tb - .040, .036) + .026 * bead(tb - .095, .018);
        gold = max(gold, trm);
        for (int i = 0; i < 4; i++) {
            float2 c = p - float2((float(i) - 1.5) * .92, -4.86);
            float r = length(c), a = atan2(c.y, c.x + 1e-5);
            h = mix(h, .30, sstep(.262, .25, r));
            h += .050 * bead(r - .288, .034);
            float bt = (fract(a / 6.2832 * 30.) - .5) * 6.2832 / 30. * r;
            h += .050 * sqrt(max(0., 1. - ((r - .343) * (r - .343) + bt * bt) / (.026 * .026)));
            gold = max(gold, sstep(.372, .366, r));
            dark = max(dark, sstep(.316, .320, r) * sstep(.372, .368, r) * (1. - sstep(.024, .018, length(float2(r - .343, bt)))));
        }
        s.h = h;
        s.metal = 0.;
        s.alb = float3(0);
        s.rough = .85;
        s.sss = 0.;
        if (!m) return s;
        float r;
        s.alb = rock(p * .55, r) * float3(1.40, 1.27, 1.06) * (.84 + .26 * bid);
        s.alb *= mix(1., .74, pit * .7) * mix(1., .30, jo) * mix(1., 1.22, sstep(.05, .0, min(o, e)) + chip * .5);
        s.rough = r;
        float f6 = fbm(p * 6. + 2.), f2 = fbm(p * 2.3 + 7.);
        float keep = sstep(.34, .56, f6 * .62 + f2 * .45), leaf = sstep(.24, .38, f6 * .6 + f2 * .45);
        s.alb = mix(s.alb, s.alb * float3(.86, .74, .62), inP * .6);
        s.alb = mix(s.alb, s.alb * float3(.42, .30, .22), ik);
        gold = max(gold, ik * leaf);
        s.alb = mix(s.alb, pc * (1.05 + .60 * f6), paint * mix(.55, 1., keep) * .96);
        s.rough = mix(s.rough, .62, paint * keep);
        gold = max(gold, sstep(.3, .7, raised));
        float tn = fbm(p * 5.);
        float3 au = kGold * mix(float3(.72, .60, .42), float3(1), tn);
        au = mix(au, float3(.24, .10, .03), dark);
        s.alb = mix(s.alb, au, gold);
        s.rough = mix(s.rough, .23 + .19 * tn + .2 * dark, gold);
        s.metal = gold;
        return s;
    }

    Surf pave(float2 p, bool m) {
        Surf s;
        float2 q = p;
        float row = floor(q.y / 2.);
        q.x += gmod(row, 2.) * 1.;
        float2 id = float2(floor(q.x / 2.), row), f = gmod(q, 2.) - 1.;
        float2 wid = gmod(id, 4.);
        float sd = h21(wid + 3.);
        float e = max(-(sdRB(f, float2(.980), .07) + .045 * (fbm(f * 3. + sd * 40.) - .5)), 0.);
        float2 w = f + .08 * float2(fbm(f * 4. + sd * 9.), fbm(f * 4. + sd * 5. + 3.));
        float3 v = voro(w * 1.1 + sd * 30.);
        float ck = cut(v.y, .007) * step(.66, sd) * sstep(.02, .1, e);
        float ch = sin((f.x * (sd - .5) * 2. + f.y) * 70. + 5. * fbm(f * 3. + sd)) * sstep(.42, .62, fbm(f * 2.1 + sd * 13.));
        float dr = sstep(.50, .66, fbm(f * 1.3 + sd * 3.) * .6 + .4 * sstep(.16, .0, e));
        s.h = .055 * rnd(e, .07) + .026 * (fbm(f * 2.5 + sd * 17.) - .5) + .014 * (fbm(f * 12. + sd * 9.) - .5) + .03 * sd - .03 * ck +
              .0022 * ch * (1. - dr) - .016 * sstep(.64, .8, fbm(f * 6. + sd * 21.));
        s.h = mix(s.h, max(s.h, .052 + .02 * fbm(f * 3.)), dr * .6);
        s.metal = 0.;
        s.alb = float3(0);
        s.rough = .9;
        s.sss = 0.;
        if (!m) return s;
        float n = fbm(f * 4. + sd * 31.), n2 = fbm(f * 15. + sd * 5.);
        s.alb = mix(float3(.19, .120, .070), float3(.42, .295, .185), n) * (.66 + .58 * sd) * (.62 + .72 * n2);
        float3 dust = float3(.60, .40, .215);
        s.alb *= mix(1., .3, ck);
        s.alb = mix(s.alb, dust * (.8 + .35 * n2), max(sstep(.055, .0, e) * .85, dr * .62));
        return s;
    }

    // raw limestone, straight from the quarry: bedding, fossils, pits, saw and chisel marks. A neutral tone; each use tints it.
    Surf quarry(float2 p, bool m) {
        Surf s;
        float n = fbm(p * 1.15 + 3.), b = fbm(float2(p.x * .8, p.y * 5.5) + n * 1.3), f = fbm(p * 8.), g = fbm(p * 29.);
        float3 v = voro(p * 5. + 5.), w = voro(p * 1.25 + .25 * float2(n, b));
        float pit = sstep(.60, .76, fbm(p * 6.5 + 11.)), shell = sstep(.30, .10, v.x) * step(.88, v.z) * .6,
              ck = cut(w.y, .010) * sstep(.52, .68, fbm(p * .9 + 20.)),
              ch = sin((p.x * .32 + p.y) * 88. + 4. * fbm(p * 2.)) * sstep(.42, .62, fbm(p * 1.3 + 9.)), bed = sstep(.02, .0, abs(b - .52)) * .6;
        s.h = .060 * b + .034 * f + .010 * g - .034 * pit - .030 * shell + .0052 * ch - .045 * ck - .012 * bed;
        s.metal = 0.;
        s.alb = float3(0);
        s.rough = .9;
        s.sss = 0.;
        if (!m) return s;
        float3 c = mix(float3(.60, .585, .56), float3(.93, .91, .87), clamp(n * .45 + f * .62, 0., 1.));
        c = mix(c, float3(.90, .74, .52), sstep(.48, .74, b) * .55);
        c = mix(c, float3(.70, .47, .27), sstep(.60, .80, fbm(p * 1.7 + 31.)) * .14);
        c *= (.84 + .32 * g) * (1. - .26 * pit) * (1. - .22 * shell) * (1. - .45 * ck) * (1. + .035 * ch);
        s.alb = c;
        s.rough = .80 + .18 * f;
        return s;
    }

    Surf surf(float2 p, bool m) {
        if (kind == 12) return quarry(p, m);
        if (kind <= 6) return rune(p, m);
        if (kind == 7) return keystone(p, m);
        if (kind == 8) return slab(p, m);
        if (kind == 9) return flr(p, m);
        if (kind == 10) return frame(p, m);
        return pave(p, m);
    }
};
