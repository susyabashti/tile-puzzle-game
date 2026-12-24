// Sculpted, skinned people. One shared body, posed by its bones and painted in the shader at rest pose, so that kohl,
// brows, linen and braids stay crisp at any size.
#include "Lighting.h"

struct BodyVertex {
    packed_short3 position;  // 16000 to the metre, from the height of the hips
    short part;              // which piece of the sculpt: skin, eyes, linen, belt, wig ...
    packed_char3 normal;
    char occlusion;
    packed_uchar4 joints;
    packed_uchar4 weights;
};
struct Bone {
    float3 x, y, z, t;
};
struct BodyOut {
    float4 position [[position]];
    float3 world;
    float3 normal;
    float3 rest;        // where this point is on the sculpt, in metres
    float3 restNormal;
    float occlusion;
    int part [[flat]];
    float4 dress [[flat]];
    float4 face [[flat]];
    float4 gaze [[flat]];
};

constant int kBones = 17;

/// Which pieces this person wears. Hair: 0 cropped, 1 wig, 2 headcloth. Extras: 1 beads, 2 collar and bands.
static bool wears(int part, float4 dress) {
    int hair = int(dress.y + .5), extras = int(dress.w + .5);
    switch (part) {
        case 5: case 6: return hair == 1;
        case 7: case 8: return hair == 2;
        case 9: return extras >= 2;
        case 10: return extras == 1;
        case 11: case 12: return extras >= 1;
        default: return true;
    }
}
struct Posed {
    float3 world, normal, rest, restNormal;
};
static Posed pose(BodyVertex v, const device PersonData& who, const device Bone* bones) {
    Posed o;
    o.rest = float3(short3(v.position)) / 16000. + float3(0., .9, 0.);
    o.restNormal = float3(char3(v.normal)) / 127.;
    float3 p = float3(0.), n = float3(0.);
    for (int i = 0; i < 4; i++) {
        float w = float(v.weights[i]) / 255.;
        if (w == 0.) continue;
        Bone b = bones[int(who.gaze.w) * kBones + int(v.joints[i])];
        p += w * (b.x * o.rest.x + b.y * o.rest.y + b.z * o.rest.z + b.t);
        n += w * (b.x * o.restNormal.x + b.y * o.restNormal.y + b.z * o.restNormal.z);
    }
    if (!wears(v.part, who.dress)) p = bones[int(who.gaze.w) * kBones].t;  // folded away to nothing
    o.world = p;
    o.normal = n;
    return o;
}
vertex BodyOut bodyVertex(uint vid [[vertex_id]], uint iid [[instance_id]], const device BodyVertex* vertices [[buffer(0)]],
                          const device PersonData* people [[buffer(1)]], constant FrameUniforms& frame [[buffer(2)]], const device Bone* bones [[buffer(3)]]) {
    Posed q = pose(vertices[vid], people[iid], bones);
    BodyOut o;
    o.world = q.world;
    o.normal = q.normal;
    o.rest = q.rest;
    o.restNormal = q.restNormal;
    o.position = frame.viewProjection * float4(q.world, 1.);
    o.occlusion = float(vertices[vid].occlusion) / 127.;
    o.part = vertices[vid].part;
    o.dress = people[iid].dress;
    o.face = people[iid].face;
    o.gaze = people[iid].gaze;
    return o;
}
vertex float4 bodyShadow(uint vid [[vertex_id]], uint iid [[instance_id]], const device BodyVertex* vertices [[buffer(0)]],
                         const device PersonData* people [[buffer(1)]], constant FrameUniforms& frame [[buffer(2)]], const device Bone* bones [[buffer(3)]],
                         constant uint& which [[buffer(4)]]) {
    float4 s = frame.shadow[which] * float4(pose(vertices[vid], people[iid], bones).world, 1.);
    return float4(s.x * 2. - 1., 1. - s.y * 2., s.z, 1.);
}

// ---- paint ----
static float3 dye(float a) {
    int i = int(a + .5);
    return i == 0 ? float3(.020, .16, .42) : i == 1 ? float3(.50, .075, .035) : i == 2 ? float3(.62, .33, .045) : i == 3 ? float3(.015, .27, .25) : float3(.30, .10, .32);
}
struct Paint {
    float3 colour;
    float rough;
    float metal;
    float height;  // fine relief, in metres
    bool isSkin;
};
/// Detail finer than a pixel settles to its average instead of flickering.
static float calm(float n, float frequency, float pixel) { return mix(n, .5, sstep(.25, 1., pixel * frequency)); }

static Paint paintBody(BodyOut in, float pixel) {
    float3 q = in.rest;
    float X = abs(q.x), skinTone = in.dress.x, accent = in.dress.z, beard = in.face.x, grey = in.face.y;
    int part = in.part;
    Paint o = {float3(0.), .55, 0., 0., false};
    float n1 = fbm(q.xy * 38. + q.z * 31.), n2 = calm(fbm(float2(q.x + q.z, q.y) * 120.), 120., pixel);
    float3 skin = mix(mix(float3(.50, .255, .130), float3(.350, .160, .077), saturate(skinTone)), float3(.205, .088, .045), saturate(skinTone - 1.)), c;

    if (part < 2) {
        o.isSkin = true;
        c = skin * (.90 + .20 * n1) * (.94 + .10 * n2);
        float front = sstep(.0, .05, q.z), warm = 0.;
        // blood close to the surface: ears, nose, cheeks, knuckles, elbows, knees
        if (q.y > 1.45) {
            warm += .65 * sstep(.088, .102, X) * sstep(.05, .0, q.z) * step(1.56, q.y);
            warm += .60 * exp(-(sq(q.x / .020) + sq((q.y - 1.602) / .018))) * sstep(.09, .11, q.z);
            warm += .38 * exp(-(sq((X - .056) / .026) + sq((q.y - 1.603) / .024))) * front;
        }
        warm += .45 * exp(-sq((q.y - .478) / .045)) * step(q.y, .6) * sstep(.0, .05, q.z) + .4 * sstep(.10, .02, q.y);
        if (X > .46) warm += .35;
        c = mix(c, c * float3(1.30, .72, .60), saturate(warm) * .75);
        o.rough = .50 + .12 * n1;
        if (q.y > 1.46 && q.z > 0.) {
            float soft = pixel * .5, thin = min(1., .0030 / max(pixel, 1e-5));
            // eyes, rimmed with kohl
            float2 e = float2(X - .0375, q.y - 1.640);
            float open = max(0., 1. - sq(e.x / .0262)), top = .0125 * sqrt(open) + .001 * e.x / .02, low = -.0096 * open, lid = max(e.y - top, low - e.y);
            float rim = sstep(.0044 + soft, .0012, abs(lid - .0006)) * step(abs(e.x), .0275) * sstep(.045, .062, q.z);
            rim = max(rim, sstep(.0024 + soft, .0010, abs(e.y + .0008 - (e.x - .022) * .10) - .0012 * sstep(.052, .024, e.x)) * step(.020, e.x) * step(e.x, .044));
            c = mix(c, float3(.012, .010, .012), rim * .93 * mix(.75, 1., thin));
            c = mix(c, c * float3(.80, .62, .55), sstep(.013, .0, abs(e.y - .0165)) * sstep(.034, .012, abs(e.x)) * .45);
            // brows
            float by = .0335 + .0060 * (1. - sq((e.x - .002) / .034)) - .0030 * sstep(.0, .034, e.x), bw = .0046 * sstep(-.034, -.014, e.x) * sstep(.036, .008, e.x) + .0008;
            float hair = calm(vn(float2(e.x * 900. + e.y * 500., e.y * 160.)), 900., pixel), brow = sstep(bw + soft, bw * .45, abs(e.y - by)) * step(abs(e.x), .034);
            c = mix(c, float3(.018, .013, .012), brow * (.72 + .28 * hair));
            // lips
            float ly = q.y - 1.5600, upper = .0088 * (1. - sq(q.x / .0340)) + .0012 * exp(-sq((X - .008) / .006)) - .0010 * exp(-sq(q.x / .004)), lower = -.0125 * (1. - sq(q.x / .0305));
            float lips = sstep(.0014 + soft, -.0008, max(ly - upper, lower - ly)) * step(X, .0345) * sstep(.068, .080, q.z);
            c = mix(c, skin * float3(1.05, .52, .50), lips * .80);
            o.rough = mix(o.rough, .34, lips);
            c = mix(c, float3(.05, .012, .010), sstep(.0020 + soft, .0006, abs(ly + .0004 - .10 * X * X / .03)) * step(X, .0305) * step(.066, q.z) * .8 * mix(.6, 1., thin));
            float stubble = sstep(1.592, 1.565, q.y + .10 * X) * sstep(1.475, 1.50, q.y) * (1. - lips);
            stubble = max(stubble, sstep(.0095, .004, abs(q.y - 1.5775)) * sstep(.036, .020, X) * step(.07, q.z));
            c = mix(c, c * float3(.50, .47, .50), stubble * max(beard, 0.) * (.55 + .45 * n2));
        }
        if (q.y > 1.56) {  // cropped hair
            float line = 1.722 - .55 * sq(X) - sstep(.058, .088, X) * .052 - sstep(.030, -.045, q.z) * .115 + .004 * (vn(float2(atan2(q.x, q.z) * 70., 1.)) - .5);
            float hair = sstep(line - .004, line + .006, q.y) * (1. - sstep(.0955, .100, X) * step(q.y, 1.665)), curl = calm(vn(q.xy * 420. + q.z * 300.), 420., pixel);
            c = mix(c, mix(float3(.016, .012, .011), float3(.045, .032, .026), curl) * mix(1., 9., grey), hair * .95);
            o.rough = mix(o.rough, .85, hair);
            o.height += hair * curl * .0022;
        }
        if (q.y > .86 && q.y < 1.4 && q.z > 0. && X > .05) c = mix(c, skin * float3(.62, .42, .38), sstep(.0125, .009, length(float2(X - .078, q.y - 1.240))) * .75);
        if (q.y < .03 && q.z > .12) c = mix(c, skin * 1.25 + float3(.05, .03, .03), sstep(.55, .85, in.restNormal.y) * .6);
        c = mix(c, float3(.62, .44, .27), sstep(.16, .0, q.y) * .35 * (.5 + n1));  // dust from the site
    } else if (part == 2) {  // eyes
        float2 e = float2(q.x - sign(q.x) * .0375, q.y - 1.640) - in.gaze.xy * .0085;
        float r = length(e), a = atan2(e.y, e.x + 1e-6);
        c = mix(float3(.80, .77, .71), float3(.62, .36, .30), sstep(.013, .024, r) * .55);
        float3 iris = mix(float3(.16, .066, .022), float3(.36, .175, .060), vn(float2(a * 9., r * 300.))) * mix(1.2, .45, sstep(.006, .0112, r));
        c = mix(c, iris, sstep(.0116, .0106, r));
        c = mix(c, float3(.004), sstep(.0058, .0050, r));
        c *= mix(.42, 1., sstep(.0135, .0045, q.y - 1.640)) * mix(1., .55, sstep(.003, .010, pixel));  // from afar, lids and lashes shade them
        o.rough = mix(.06, .35, sstep(.003, .010, pixel));
        if (in.face.z > .5) {  // closed
            c = mix(skin * .92, float3(.012), sstep(.0022, .0008, abs(q.y - 1.6325 - .002 * sq((X - .0375) / .02))));
            o.rough = .5;
        }
    } else if (part == 3) {  // linen
        float a = atan2(q.x, q.z), weave = calm(vn(float2(a * 420., q.y * 60.)) * .5 + vn(float2(a * 60., q.y * 900.)) * .5, 900., pixel);
        float down = (1.002 - q.y) / .437, pleat = abs(fract(a * 22. / 3.14159) - .5) * 2.;
        c = mix(float3(.62, .56, .45), float3(.80, .76, .66), .35 + .4 * n1 + .22 * weave);
        c *= mix(1., .60 + .50 * sstep(.0, .55, pleat), sstep(.05, .7, down) * (1. - .9 * sstep(.42, .30, abs(a - .10))));
        c = mix(c, float3(.56, .40, .25), sstep(.55, 1.05, down + .35 * (n1 - .5)) * .42);
        if (beard < 0.) c = mix(c, dye(accent), saturate(sstep(.012, .008, abs(down - .955)) + sstep(.006, .003, abs(down - .915))) * .9);
        c *= 1. - .28 * sstep(.012, .004, abs(a + .38 - down * .35));
        o.rough = .88;
        o.height += weave * .0004;
    } else if (part == 4) {  // belt
        float weave = calm(vn(float2(atan2(q.x, q.z) * 300., q.y * 700.)), 700., pixel);
        c = dye(accent) * (.75 + .4 * weave);
        c = mix(c, float3(.80, .72, .55),
                sstep(.0035, .002, abs(abs(q.y - .984) - .0145)) * step(.955, q.y) * .85 + sstep(.004, .002, min(abs(q.y - .788), abs(q.y - .838))) * .8);
        o.rough = .8;
        o.height += weave * .0012;
    } else if (part == 5) {  // braided wig
        float a = atan2(q.x, q.z + .03), tier = q.y * 26. + .25 * sin(a * 3.), strand = abs(sin(a * 30. + floor(tier) * 1.57));
        float h = pow(strand, .6) * (.45 + .55 * sin(fract(tier) * 3.1416));
        c = mix(float3(.006, .005, .007), float3(.050, .040, .040), h) * mix(1., 7., grey);
        o.rough = .60;
        o.height += h * .0028;
    } else if (part == 6 || part == 8) {  // bands on wig and headcloth
        float check = step(.5, fract(atan2(q.x, q.z) * 9.));
        c = part == 6 ? mix(float3(.95, .66, .26), dye(accent), check * .95) : dye(accent);
        o.metal = part == 6 ? 1. - check : 0.;
        o.rough = mix(.6, .3, o.metal);
    } else if (part == 7) {  // headcloth
        float weave = calm(vn(float2((q.x + q.z) * 900., q.y * 900.)), 900., pixel), fold = sin(q.y * 70. + 6. * fbm(q.xy * 12.)) * sstep(1.70, 1.56, q.y);
        c = mix(float3(.66, .60, .50), float3(.86, .82, .73), .5 * weave + .5 * n1);
        if (beard < 0.) c = mix(c, dye(accent), sstep(-.15, .15, sin(q.y * 230. + q.z * 60.)) * .9);
        o.rough = .88;
        o.height += weave * .0008 + fold * .0016;
    } else if (part == 9) {  // broad collar, rows of faience beads
        float r = length(float3(q.x, (q.z + .034) * (q.z > -.034 ? 1.04 : 1.25), (q.y - 1.43) * .88)), a = atan2(q.x, q.z + .034);
        float row = (r - .0800) / .0177, i = floor(row), kind = gmod(i, 3.);
        bool gold = i < .5 || i > 4.5;
        float2 b = float2(fract(row), fract(a * (24. + i * 3.))) - .5;
        c = gold ? float3(.95, .66, .26) : kind < .5 ? dye(accent) : kind < 1.5 ? float3(.03, .42, .40) : float3(.60, .10, .05);
        float bead = sqrt(max(0., 1. - 3.2 * dot(b, b)));
        c *= .35 + .75 * bead;
        o.metal = gold ? 1. : 0.;
        o.rough = .30;
        o.height += bead * .0050;
    } else if (part == 10) {  // a string of beads
        float a = atan2(q.x, q.z) * 16., b = sin(fract(a) * 3.1416);
        c = (gmod(floor(a), 2.) < .5 ? dye(accent) * 1.2 : float3(.80, .50, .22)) * (.45 + .7 * b);
        o.rough = .35;
        o.height += b * .003;
    } else if (part == 11 || part == 12) {  // copper bands
        c = float3(.80, .43, .18);
        o.metal = 1.;
        o.rough = .30 + .15 * n1;
        o.height += .0012 * sin(q.y * 1400.) * sstep(.004, .0015, pixel);
    } else {  // sandals
        c = mix(float3(.13, .065, .030), float3(.26, .14, .070), n1);
        o.rough = .75;
    }
    o.colour = c;
    return o;
}

fragment float4 bodyFragment(BodyOut in [[stage_in]], constant FrameUniforms& frame [[buffer(2)]], texturecube<float> environment [[texture(5)]],
                             depth2d_array<float> shadowMap [[texture(6)]]) {
    float pixel = max(length(dfdx(in.rest)), length(dfdy(in.rest)));
    Paint paint = paintBody(in, pixel);
    float3 n = normalize(in.normal), view = normalize(frame.camera - in.world);
    if (dot(n, view) < -.15) n = -n;  // the inside of the kilt

    // braids, weave and beads push the light about
    float h = paint.height * in.gaze.z * sstep(.010, .003, pixel), hx = dfdx(h), hy = dfdy(h);
    float3 px = dfdx(in.world), py = dfdy(in.world), r1 = cross(py, n), r2 = cross(n, px);
    float det = dot(px, r1);
    n = normalize(max(abs(det), 1e-9) * n - sign(det) * (hx * r1 + hy * r2));

    Finish f;
    f.albedo = paint.colour;
    f.roughness = paint.rough;
    f.metallic = paint.metal;
    f.coat = 0.;
    f.coatRoughness = .1;
    f.environment = .7;
    f.occlusion = in.occlusion;
    f.glass = 0.;
    float rim = 1. - saturate(dot(n, view));
    // light bleeding through skin: a soft red edge where day turns to shade, and a warm outline
    f.emission = paint.isSkin ? paint.colour * float3(1., .36, .20) * frame.skinLight * (.10 + .30 * pow(rim, 2.5)) * in.occlusion : float3(0.);
    f.emission += float3(1., .6, .35) * frame.skyColour * .05 * pow(rim, 3.) * in.occlusion;
    LightContext c = {frame, environment, shadowMap};
    return float4(throughAir(frame, shade(c, f, in.world, n, view, in.position.xy), in.world), 1.);
}
