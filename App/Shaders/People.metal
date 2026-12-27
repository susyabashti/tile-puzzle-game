// The people: 20 real figures from People.pack. Faces, muscles, soft flesh and hanging cloth move in the vertex shader; one
// fragment shader paints skin, hair, eyes, linen, leather and gold in the same light as the stones around them.
#include "Lighting.h"

struct PersonVertex {
    packed_short3 position;  // 16000 to the metre, from the height of the hips
    uchar part;
    uchar section;           // head, hands, trunk, arms, legs, cloth that hangs, other clothes: each has a list of the shapes that touch it
    packed_char3 normal;
    char occlusion;
    packed_uchar4 joints;
    packed_uchar4 weights;
    packed_ushort2 uv;
    packed_uchar4 soft;      // skin: two points of soft flesh and how much it follows each. Clothes: strand, height, share, distance from the leg
};
struct Move {  // of one point in one shape
    packed_char3 offset;
    packed_char3 turn;
};
struct Bone {
    float3 x, y, z, t;
};
enum Part { kHead, kSkin, kEye, kTeeth, kTongue, kWear };

struct PersonOut {  // `centroid`: most triangles are smaller than a pixel, and in its middle there may be nothing of them
    float4 position [[position]];
    float3 world;
    float3 normal [[centroid_perspective]];     // smooth
    float3 across;     // where x and y of the rest pose have gone, for the normals in the pictures
    float3 up;
    float3 lean [[centroid_perspective]];       // what faces, muscles and wind add to a normal; for eyes: the place between the lids
    float3 rest [[centroid_perspective]];       // where this point is on the figure, in metres; for eyes: on the eyeball
    float2 uv [[centroid_perspective]];
    float occlusion [[centroid_perspective]];
    int part [[flat]];
    uint who [[flat]];
};

// ---- movement ----
constant int kStrands = 12;
constant int kSoftPoints = 13;

/// How far the hanging cloth has blown from its rest, smooth between 12 strands and 4 heights, and how that changes along both.
static void hang(const device float4* cloth, float strand, float height, thread float3& d, thread float3& alongStrands, thread float3& alongHeight) {
    float b = floor(strand + .5), f = strand - b, l = min(floor(height), 2.), g = height - l;
    float3 w = float3(.5 * sq(.5 - f), .75 - f * f, .5 * sq(.5 + f)), dw = float3(f - .5, -2. * f, f + .5);
    float4 q = float4(((-.5 * g + 1.) * g - .5) * g, (1.5 * g - 2.5) * g * g + 1., ((-1.5 * g + 2.) * g + .5) * g, (.5 * g - .5) * g * g);
    float4 dq = float4((-1.5 * g + 2.) * g - .5, (4.5 * g - 5.) * g, (-4.5 * g + 4.) * g + .5, (1.5 * g - 1.) * g);
    d = alongStrands = alongHeight = float3(0.);
    for (int i = 0; i < 3; i++) {
        const device float4* s = cloth + (int(b) + i - 1 + kStrands) % kStrands * 4;
        float3 here = float3(0.), slope = float3(0.);
        for (int k = 0; k < 4; k++) {
            float3 n = s[clamp(int(l) + k - 1, 0, 3)].xyz;
            here += n * q[k];
            slope += n * dq[k];
        }
        d += here * w[i];
        alongStrands += here * dw[i];
        alongHeight += slope * w[i];
    }
}
/// How far the skin of a leg is from its middle: `t` runs down 0...1, `angle` round it from the front.
static float legRadius(const device float* shape, float t, float angle) {
    float down = saturate(t) * 7., around = fract(angle / (2. * M_PI_F)) * 12.;
    int row = min(int(down), 6), a = int(around) % 12, b = (a + 1) % 12;
    const device float* r = shape + row * 12;
    return mix(mix(r[a], r[b], fract(around)), mix(r[12 + a], r[12 + b], fract(around)), down - float(row));
}
/// How deep somebody bends, from squatting to lifting a stone off the ground: `up` is how far the thigh still points down from the hips.
static float stoops(float up) { return sstep(-.56, -.76, up); }
/// Beside the belt the cloth lies deep in the fold of the hip and comes up out of it, the more gently the deeper the fold.
static float rises(float height, float up) { float deep = stoops(up); return mix(mix(.55, .35, deep), 1., sstep(0., mix(.8, 1.5, deep), height)); }
/// Over a raised thigh the straight way from the belt to the lap leads through the thigh. The cloth is moved out of it, every strand in a direction of its own
/// that is the same all the way down, and only as far as it must: so it stays one sheet from the belt to where it lies in the lap.
static void drape(thread float3& p, thread float3& n, const device Bone* bones, const device BodyData& body, float share, float room, float strand, float height, float facing) {
    float side = strand < 6. ? 1. : -1., own = side > 0. ? strand : float(kStrands) - strand;
    const device Bone& b = bones[side > 0. ? 11 : 14];
    float up = dot(normalize(b.y), normalize(bones[0].y)), over = sstep(.25, -.25, up) * sstep(0., .12, height) * sstep(2.2, 1.2, height) * sstep(0., .5, own) * sstep(4., 3., own) * sstep(.018, .0145, room);  // the ends of a sash and an apron stay in the fold
    if (over <= 0.) return;
    const device float* shape = (const device float*)body.legShape;
    float4 e = body.legPlaces[0], f = body.legPlaces[1];
    float3 from = p - b.t, x = b.x * side;
    float t = (e.x - dot(from, b.y) / dot(b.y, b.y)) / (e.x - e.y);
    over *= sstep(-.45, -.15, t);
    // the same turn round the thigh as in Kilt.lapped
    float turn = own < 1. ? mix(-1.55, -.80, own) : own < 2. ? mix(-.80, .25, own - 1.) : own < 3. ? mix(.25, 1.05, own - 2.) : mix(1.05, 2.09, own - 3.);
    float2 u = float2(sin(turn), cos(turn)), o = float2(dot(from, x) / dot(x, x), dot(from, b.z) / dot(b.z, b.z)) - mix(e.zw, f.xy, t);
    float k = (legRadius(shape, t, turn) + .008 + room) * rises(height, up), along = dot(o, u), beside = dot(o, o) - along * along;
    if (beside >= k * k) return;
    float out = sqrt(k * k - beside) - along;
    if (out <= 0.) return;
    float2 d = normalize(o + u * out);
    p += (x * u.x + b.z * u.y) * (out * over);
    n = normalize(mix(n, normalize(x * d.x + b.z * d.y) * facing, clamp(out / .03, 0., .7) * over));
}
/// Thighs and shins push cloth out of their way.
static void pushOut(thread float3& p, thread float3& n, const device Bone* bones, const device BodyData& body, float share, float room, float height, float ahead) {
    const device float* shape = (const device float*)body.legShape;
    float3 upright = normalize(bones[0].y);
    for (int i = 0; i < 4; i++) {
        int shin = i & 1;
        float side = i < 2 ? 1. : -1.;
        const device Bone& b = bones[11 + shin + (i >> 1) * 3];
        float4 e = body.legPlaces[shin * 2], f = body.legPlaces[shin * 2 + 1];
        float3 from = p - b.t, x = b.x * side;
        float t = (e.x - dot(from, b.y) / dot(b.y, b.y)) / (e.x - e.y);
        float up = dot(normalize(b.y), upright), bent = shin == 0 ? sstep(.35, -.20, up) : 0., seated = shin == 0 ? sstep(-.28, -.44, up) : 0.;
        float top = -.02 - .22 * max(bent * sstep(.1, .6, ahead), seated * sstep(-.7, -.1, ahead));  // in front a raised thigh begins further up, and at the sides when he sits
        if (t < top || t > 1.02) continue;
        float2 o = float2(dot(from, x) / dot(x, x), dot(from, b.z) / dot(b.z, b.z)) - mix(e.zw, f.xy, t);
        float away = max(length(o), 1e-4), k = (legRadius(shape + shin * 96, t, atan2(o.x, o.y)) + .006 + room) * (shin == 0 ? mix(1., rises(height, up), sstep(-.1, -.4, up)) : 1.);
        if (away >= k) continue;
        float w = sstep(0., mix(.5, .2, seated), share) * (shin == 0 ? sstep(top, top + .12, t) * mix(sstep(-.3, .4, o.y / away), 1., sstep(-.02, .10, t)) : 1.);
        float3 d = (x * o.x + b.z * o.y) / away;
        p += d * ((k - away) * w);
        n = normalize(mix(n, normalize(d), clamp((k - away) / .03, 0., .5) * w));
    }
}

/// The lining of a kilt has a strip of the picture to itself, the same one on every man.
static bool isLining(const device PersonVertex& v) { return v.part == kWear && v.uv[1] > 41300 && v.uv[1] < 43350; }

struct Posed {
    float3 world, normal, across, up, lean, rest;
};
static Posed pose(const device PersonVertex& v, int number, const device PersonData& who, const device BodyData& body, const device Bone* bones,
                  const device Move* moves, const device ShapeData* shapes, const device float4* flesh) {
    Posed o;
    bones += who.bones;
    float3 rest = float3(short3(v.position)) / 16000. + float3(0., .9, 0.), n = float3(char3(v.normal)) / 127. + float3(0., 1e-3, 0.), p = rest, turn = float3(0.);
    o.rest = rest;
    number -= body.first;
    for (int i = who.shapeStarts[v.section]; i < who.shapeStarts[v.section + 1]; i++) {
        ShapeData s = shapes[i];
        uint k = uint(number - s.first);
        if (k >= uint(s.count)) continue;
        const device Move& m = moves[s.entry + int(k)];
        p += float3(char3(m.offset)) * s.amount;
        turn += float3(char3(m.turn)) * s.turn;
    }
    if (v.part == kEye) {  // eyeballs turn about their middle
        int right = rest.x < 0. ? 1 : 0;
        float3 middle = body.eyes[right].xyz;
        float2 g = right == 1 ? who.gaze.zw : who.gaze.xy;
        float cx = cos(g.x), sx = sin(g.x), cy = cos(g.y), sy = sin(g.y);
        float3x3 turned = float3x3(float3(cy, 0., -sy), float3(sy * sx, cx, cy * sx), float3(sy * cx, -sx, cy * cx));
        o.rest = p - middle;
        p = middle + turned * o.rest;
        n = turned * n;
    }

    Bone b = {float3(0.), float3(0.), float3(0.), float3(0.)};
    for (int i = 0; i < 4; i++) {
        float w = float(v.weights[i]) / 255.;
        if (w == 0.) continue;
        const device Bone& j = bones[int(v.joints[i])];
        b.x += w * j.x;
        b.y += w * j.y;
        b.z += w * j.z;
        b.t += w * j.t;
    }
    o.world = b.x * p.x + b.y * p.y + b.z * p.z + b.t;
    o.across = b.x;
    o.up = b.y;
    float3 was = b.x * n.x + b.y * n.y + b.z * n.z;
    o.normal = normalize(was + b.x * turn.x + b.y * turn.y + b.z * turn.z);

    float4 soft = float4(uchar4(v.soft));
    if (v.part == kWear) {
        float share = soft.z / 255.;
        if (share > 0.) {
            float strand = soft.x / 10.;
            float3 d, ds, dh;
            hang(flesh + who.flesh + kSoftPoints, strand, soft.y / 80., d, ds, dh);
            float a = strand / float(kStrands) * 2. * M_PI_F, across = float(kStrands) / (2. * M_PI_F * max(length(rest.xz), .08)), size = dot(b.y, b.y);
            float3 gs = (b.x * cos(a) - b.z * sin(a)) * (across / size), gh = b.y * (-body.kiltStep / size);
            o.world += d * share;
            o.normal = normalize(o.normal - share * (gs * dot(ds, o.normal) + gh * dot(dh, o.normal)));
            drape(o.world, o.normal, bones, body, share, soft.w * 1e-4, strand, soft.y / 80., isLining(v) ? -1. : 1.);
            pushOut(o.world, o.normal, bones, body, share, soft.w * 1e-4, soft.y / 80., cos(a));
            if (isLining(v)) o.world += o.normal * (.004 * share);  // where the cloth has folded over, "further in" is no longer the way it was cut
        }
    } else {
        o.world += (flesh[who.flesh + int(soft.x)].xyz * soft.z + flesh[who.flesh + int(soft.y)].xyz * soft.w) / 255.;
    }
    o.lean = v.part == kEye ? p - body.eyes[rest.x < 0. ? 1 : 0].xyz : o.normal - normalize(was);
    return o;
}

/// Where a raised thigh meets the belly, the cloth from the belt to the lap lies deep in the fold. Hip, thigh and loincloth make way for it there: how far.
static float yields(const device PersonVertex& v, const device Bone* bones) {
    if (v.part != kSkin && (v.part != kWear || v.soft[2] > 0)) return 0.;
    float3 rest = float3(short3(v.position)) / 16000. + float3(0., .9, 0.);
    float up = dot(normalize(bones[rest.x > 0. ? 11 : 14].y), normalize(bones[0].y)), from = mix(.70, .58, stoops(up));  // the lower he bends, the further down the thigh the fold reaches
    float covered = sstep(from, from + .10, rest.y) * (v.part == kSkin ? sstep(.955, .935, rest.y) * sstep(.02, .07, abs(rest.x)) : sstep(.93, .90, rest.y)) * sstep(.27, .24, abs(rest.x));  // not the hands
    return covered * sstep(.35, -.20, up) * .09;
}

vertex PersonOut personVertex(uint vid [[vertex_id]], uint iid [[instance_id]], const device PersonVertex* vertices [[buffer(0)]],
                              const device PersonData* people [[buffer(1)]], constant FrameUniforms& frame [[buffer(2)]], const device Bone* bones [[buffer(3)]],
                              const device BodyData* bodies [[buffer(5)]], const device Move* moves [[buffer(6)]],
                              const device ShapeData* shapes [[buffer(7)]], const device float4* flesh [[buffer(8)]]) {
    const device PersonVertex& v = vertices[vid];
    Posed q = pose(v, int(vid), people[iid], bodies[iid], bones, moves, shapes, flesh);
    PersonOut o;
    // cloth wins against skin that is less than a centimetre above it, and the outer cloth against the inner one, most of all against its own lining
    float3 shown = q.world;
    if (v.part == kWear && !isLining(v)) shown += normalize(frame.camera - q.world) * (.007 + float(v.soft[3]) * 2e-5);
    shown -= normalize(frame.camera - q.world) * yields(v, bones + people[iid].bones);
    o.position = frame.viewProjection * float4(shown, 1.);
    o.world = q.world;
    o.normal = q.normal;
    o.across = normalize(q.across);
    o.up = normalize(q.up);
    o.lean = q.lean;
    o.rest = q.rest;
    o.uv = v.part == kEye ? float2(v.position[0] < 0 ? 1. : 0., 0.) : float2(ushort2(v.uv)) / 65535.;  // an eye has no picture, but it must know which one it is
    o.occlusion = float(v.occlusion) / 127.;
    o.part = v.part;
    o.who = iid;
    return o;
}
vertex float4 personShadow(uint vid [[vertex_id]], uint iid [[instance_id]], const device PersonVertex* vertices [[buffer(0)]],
                           const device PersonData* people [[buffer(1)]], constant FrameUniforms& frame [[buffer(2)]], const device Bone* bones [[buffer(3)]],
                           constant uint& which [[buffer(4)]], const device BodyData* bodies [[buffer(5)]], const device Move* moves [[buffer(6)]],
                           const device ShapeData* shapes [[buffer(7)]], const device float4* flesh [[buffer(8)]]) {
    float3 world = pose(vertices[vid], int(vid), people[iid], bodies[iid], bones, moves, shapes, flesh).world - frame.lightDirection * yields(vertices[vid], bones + people[iid].bones);
    float4 s = frame.shadow[which] * float4(world, 1.);
    return float4(s.x * 2. - 1., 1. - s.y * 2., s.z, 1.);
}

// ---- matter and light ----
/// What a point is made of. One light falls on all of it, so skin, linen and gold are worked out by the same few lines.
struct Matter {
    float3 colour;
    float rough;
    float metal;
    float occlusion;
    float3 n;         // with every pore and thread
    float3 round_;    // smooth
    float depth;      // 1 where light wanders below the surface, as in skin
    float3 creep;     // how far it gets round the edge: red further than blue
    float3 through;   // what comes through from behind
    float film;       // sweat, oil or glaze on top
    float filmRough;
    float gleam;      // how much of what shines finds its way out: little from the hollows between muscles
    float hair;       // the light lies in stripes across the strands
    float3 strand;    // which way they run
    float3 glow;
};
struct Falling {
    float3 soft;
    Lobe gloss;
};

/// One light on it. `lit` is the share that no shadow takes, for red, green and blue.
static void fall(thread Falling& o, thread const Matter& m, thread const Finish& f, float3 l, float3 light, float3 lit, float3 v, float nv, float alpha, float3 f0) {
    float a = dot(m.n, l), b = dot(m.round_, l);
    // red light evens out pores and small folds below the surface, but not whole muscles
    float3 nl = mix(float3(a), float3(b), float3(.45, .22, .07) * m.depth), k = 1. + m.creep;
    o.soft += light * lit * saturate((nl + m.creep) / (k * k)) / M_PI_F;
    o.soft += light * lit * m.through * (saturate(.12 - .8 * b) / M_PI_F);
    if (m.hair < 1.) addLight(o.gloss, l, light * lit.b * (1. - m.hair), m.n, v, nv, alpha, f0, f);
    if (m.hair > 0.) {  // two stripes: a sharp one from the outside of the hair, and a wide one in its own colour that has been inside
        float3 h = normalize(l + v);
        float t1 = dot(normalize(m.strand + m.n * .12), h), t2 = dot(normalize(m.strand - m.n * .16), h), edge = saturate(b + .35);
        o.gloss.specular += light * lit.b * (m.hair * edge * (.022 * pow(max(1. - t1 * t1, 0.), 40.) + (m.colour * .6 + .002) * pow(max(1. - t2 * t2, 0.), 9.)));
    }
}
static float3 lightUp(thread const LightContext& c, thread const Matter& m, float3 world, float3 v, float2 pixel) {
    constant FrameUniforms& frame = c.frame;
    float nv = clamp(dot(m.n, v), 1e-3, 1.), rough = clamp(m.rough, .0525, 1.), alpha = rough * rough, ao = m.occlusion;
    float3 f0 = mix(float3(mix(.04, .028, m.depth)), m.colour, m.metal);
    Finish f;
    f.coat = m.film;
    f.coatRoughness = m.filmRough;

    Falling o = {float3(0.), {float3(0.), float3(0.), float3(0.)}};
    float lit = sunlight(c, world + frame.lightDirection * (.05 * min(m.through.r * 2., 1.) + (kLight ? .03 : 0.)), m.round_, pixel);  // ears and linen do not stand in their own light, nor on a phone a leg in that of the frame before
    fall(o, m, f, frame.lightDirection, frame.lightColour * frame.lightIntensity, mix(float3(lit), float3(lit * (1.7 - .7 * lit), lit, lit), m.depth * .6), v, nv, alpha, f0);
    fall(o, m, f, frame.rimDirection, frame.rimColour, float3(ao), v, nv, alpha, f0);
    float3 fire = float3(0.);  // the bowls together, as in shade()
    float all = 0.;
    for (int i = 0; i < 4; i++) {
        float3 d = frame.fires[i].xyz - world;
        float away = dot(d, d), r = rsqrt(max(away, .09)), strength = frame.fires[i].w * r * sqrt(r) * sq(saturate(1. - away * .0011));
        all += strength;
        fire += d * (r * strength);
    }
    if (all > .004) {
        float one = length(fire);
        fall(o, m, f, fire / max(one, 1e-4), frame.fireColour * one, float3(1.), v, nv, alpha, f0);
        o.soft += frame.fireColour * (max(all - one, 0.) * .5 / M_PI_F);
    }
    addFlares(o.gloss, frame, world, m.n, v, nv, alpha, f0, f);

    // sky and sand, and what they look like in something shiny
    float3 s = normalize(mix(m.n, m.round_, .3 * m.depth)), wide = reflected(c, s, 1.) * .8;
    float3 around = mix(frame.groundColour, frame.skyColour, .5 * s.y + .5) / M_PI_F + wide, r = reflect(-v, m.n);
    float2 e = environmentTerm(nv, rough);
    float sees = ao * ao * m.gleam * saturate(1.15 + 1.6 * dot(r, m.round_));  // nothing shines out of a fold
    float3 dim = mix(float3(ao), float3(sqrt(ao), ao, ao), m.depth);  // creases in skin are red, not grey
    if (m.through.g > 0. && m.depth == 0.) {  // in the folds and under a kilt, linen is lit by linen, skin and sand instead of blue sky
        dim = ao / (1. - min(m.colour, .85) * (1. - ao));
        around = mix(around, dot(around, float3(.30, .59, .11)) * float3(1.22, .98, .70), max(1. - ao * ao, .8 * sstep(.1, -.6, m.round_.y)));
    }
    float3 colour = (o.soft + o.gloss.diffuse) * m.colour * (1. - m.metal) * mix(float3(.45), float3(1.), dim);
    colour += o.gloss.specular * (ao * m.gleam / (1. + 2.4 * m.metal * o.gloss.specular.r));  // cloth of gold must not outshine the sun, or its glow turns the blue beside it purple
    colour += around * m.colour * (1. - m.metal) * dim * frame.ambient;
    colour += reflected(c, normalize(mix(r, m.n, alpha)), rough) * (f0 * e.x + e.y) * sees * mix(frame.ambient * (1. - .85 * m.hair), .6, m.metal);
    if (m.film > 0.) {
        float2 ce = environmentTerm(nv, m.filmRough);
        float3 coat = o.gloss.coat * (ao * m.gleam) + reflected(c, r, m.filmRough) * (.04 * ce.x + ce.y) * sees * mix(frame.ambient, 1., .5 * m.film) * (1. - .5 * m.depth);  // more sun than sky, which makes skin look cold
        colour = colour * (1. - m.film * schlick(float3(.04), nv)) + coat * m.film;
    }
    return colour + m.glow;
}

// ---- paint ----
constexpr sampler kPaint(filter::linear, mip_filter::linear, address::clamp_to_edge, max_anisotropy(4));
constexpr sampler kPaintLight(filter::linear, mip_filter::linear, address::clamp_to_edge);
static inline float4 lookPaint(texture2d_array<float> t, float2 uv, uint layer) { return kLight ? t.sample(kPaintLight, uv, layer) : t.sample(kPaint, uv, layer); }

/// A normal from a picture, which knows the rest pose, turned the way the body has turned.
static float3 turned(PersonOut in, float3 n) {
    float3 x = normalize(in.across), y = normalize(in.up);
    return normalize(x * n.x + y * n.y + cross(x, y) * n.z + in.lean);
}

/// The picture as a whole is made more vivid at the end, which skin and leather do not need.
static float3 calm(float3 c, float k) {
    return mix(float3(dot(c, float3(.2126, .7152, .0722))), c, k);
}
// ---- skin ----
// All of it is worked out in space, from where a point is on the resting body: pictures would be stretched at their seams, and
// this way it stays on the skin when a man moves. `pixel` is how many metres of him one pixel covers; whatever is finer than
// that is not painted but makes the skin duller, so that nothing shimmers and a man looks the same from near and far.

/// Two soft noises at once, 0...1, and which way each of them rises.
struct Grain {
    float2 value;
    float3 rise, riseToo;
};
static Grain grain(float3 p) {
    p = float3(p.x * .80 + p.y * .60, p.y * .64 - p.x * .48 + p.z * .60, p.z * .80 - p.y * .48 + p.x * .36);  // askew, so that no edge of a cell lies along the body
    float3 i = floor(p), f = p - i, k = f * f * (3. - 2. * f), dk = 6. * f * (1. - f);
    float4 x = fract((i.x + float4(0., 1., 0., 1.)) * .1031), y = fract((i.y + float4(0., 0., 1., 1.)) * .1130);
    float2 z = fract((i.z + float2(0., 1.)) * .0973);
    float4 a[2], b[2];
    for (int n = 0; n < 2; n++) {  // the four corners in front, then the four behind
        float4 q = x * (y + 33.33) + y * (z[n] + 33.33) + z[n] * (x + 33.33), u = x + q, v = y + q, w = z[n] + q;
        a[n] = fract((u + v) * w);
        b[n] = fract((u + w) * v);
    }
    Grain o;
    float4 c = mix(a[0], a[1], k.z), d = mix(b[0], b[1], k.z), dc = a[1] - a[0], dd = b[1] - b[0];
    float2 e = mix(c.xz, c.yw, k.x), g = mix(d.xz, d.yw, k.x), de = mix(dc.xz, dc.yw, k.x), dg = mix(dd.xz, dd.yw, k.x);
    o.value = float2(mix(e.x, e.y, k.y), mix(g.x, g.y, k.y));
    float3 s = dk * float3(mix(c.y - c.x, c.w - c.z, k.y), e.y - e.x, mix(de.x, de.y, k.y)), t = dk * float3(mix(d.y - d.x, d.w - d.z, k.y), g.y - g.x, mix(dg.x, dg.y, k.y));
    o.rise = float3(s.x * .80 - s.y * .48 + s.z * .36, s.x * .60 + s.y * .64 - s.z * .48, s.y * .60 + s.z * .80);
    o.riseToo = float3(t.x * .80 - t.y * .48 + t.z * .36, t.x * .60 + t.y * .64 - t.z * .48, t.y * .60 + t.z * .80);
    return o;
}
/// A slope of the rest pose, leaned into the normal: what the pictures say about the shape below stays as it is.
static float3 leanInto(PersonOut in, float3 n, float3 slope) {
    float3 x = normalize(in.across), y = normalize(in.up), s = x * slope.x + y * slope.y + cross(x, y) * slope.z;
    return normalize(n - (s - n * dot(n, s)));
}
/// 1 in the middle of a ball, 0 outside.
static float nearTo(float3 p, float3 middle, float size) {
    float3 d = p - middle;
    return sq(saturate(1. - dot(d, d) / (size * size)));
}

/// What work and weather have made of the skin, by where it is: 1 as brown as it gets, below 0 where the sun never comes.
struct Region {
    float tanned, worn, oily;  // worn: elbows, knees and knuckles, thick and creased; oily: shoulders and collarbones
};
static Region region(float3 p) {
    float3 q = float3(abs(p.x), p.y, p.z);
    float3 a = q - float3(.194, 1.352, -.022);
    float along = saturate(dot(a, float3(1.215, -1.599, .130)));  // from the shoulder to the wrist
    float outside = clamp(dot(a - along * float3(.300, -.395, .032), float3(16., 12., -5.)), -1., 1.), arm = sstep(.19, .25, q.x) * step(.80, q.y);
    float flank = sstep(.08, .15, q.x) * sstep(1.32, 1.18, q.y) * sstep(.80, .95, q.y);
    float body = .9 * sstep(1.24, 1.42, q.y) * sstep(1.56, 1.45, q.y) - .7 * flank;  // the face keeps the colour it has
    Region r;
    r.tanned = mix(body, .30 + .45 * outside + .35 * sstep(.45, .75, along), arm);
    r.worn = saturate(nearTo(q, float3(.360, 1.140, -.062), .060) + nearTo(q, float3(.116, .478, .055), .068) + nearTo(q, float3(.545, .885, .025), .055));
    r.oily = nearTo(q, float3(.200, 1.400, -.015), .11) + nearTo(q, float3(.085, 1.385, .040), .075);
    return r;
}

/// The fine structure of skin: a net of creases with pores where they cross, over a softer unevenness that still breaks up the
/// shine when the net is long too small to see. Adds what it cannot show to `lost`, as the spread of the slopes.
static void structure(PersonOut in, float much, float pixel, Grain uneven, float seen, thread Matter& m, thread float& lost) {
    float net = sstep(.0014, .0006, pixel);
    float3 slope = (uneven.rise * .026 + uneven.riseToo * .016) * seen;
    lost += .0004 * much * (1. - seen) + .0016 * much * much * (1. - net);
    if (net > 0.) {
        float3 p = in.rest;
        // the lines run in two slanting families, each a noise drawn out along itself
        Grain a = grain(float3(p.x + p.y * .8 + p.z * .3, (p.y - p.x * .8) * .36, (p.z - p.x * .3) * .7) * 560.);
        Grain b = grain(float3(p.x - p.y * .8 - p.z * .3, (p.y + p.x * .8) * .36, (p.z + p.x * .3) * .7) * 560. + 31.7);
        float2 e = float2(a.value.x, b.value.x) - .5, w = saturate(1. - abs(e) * 5.) * saturate(1.7 * float2(a.value.y, b.value.y));  // no line goes on for ever
        float3 da = float3(a.rise.x - .29 * a.rise.y - .21 * a.rise.z, .8 * a.rise.x + .36 * a.rise.y, .3 * a.rise.x + .7 * a.rise.z);
        float3 db = float3(b.rise.x + .29 * b.rise.y + .21 * b.rise.z, -.8 * b.rise.x + .36 * b.rise.y, -.3 * b.rise.x + .7 * b.rise.z);
        slope += (da * (sign(e.x) * w.x) + db * (sign(e.y) * w.y) + a.riseToo * .12) * (.15 * net);
        float deep = max(w.x, w.y) * .5 + w.x * w.y * .9;
        m.colour *= 1. - float3(.03, .05, .055) * (deep * net * min(much, 1.5));
        m.gleam *= 1. - .18 * saturate(deep) * net * min(much, 1.);
        // and the oil stands in drops too small to see one by one, over skin that is speckled
        m.film *= 1. - .55 * net * sstep(.62, .34, a.value.y);
        m.colour *= 1. + (b.value.y - .5) * net * min(much, 1.) * float3(.07, .13, .15);
    }
    m.n = leanInto(in, m.n, slope * much);
}

/// Sweat: a thin film where a man sweats most, never even; from close by also beads, and runs that find their way down.
static float sweat(PersonOut in, float wet, float time, float zone, float patch_, float pixel, thread Matter& m) {
    float film = sstep(.05, .85, wet * (.40 + .75 * zone) + (patch_ - .5) * .30) * sstep(0., .12, wet) * mix(.35, 1., zone);
    m.colour *= 1. - .20 * film;
    m.film = mix(m.film, max(m.film, .85), film);
    m.filmRough = mix(m.filmRough, .27, film);
    float seen = sstep(.0060, .0025, pixel) * sstep(.40, .85, wet) * saturate(zone * 1.4);
    if (seen <= 0.) return film;
    float3 p = in.rest;
    Grain way = grain(float3(p.x * 74., p.y * 8. + time * .25, p.z * 74.));
    float run = sstep(.70, .80, way.value.x) * seen;
    m.n = leanInto(in, m.n, way.rise * (-.20 * run));
    m.film = max(m.film, .95 * run);
    m.filmRough = mix(m.filmRough, .15, run);
    float close = sstep(.0030, .0012, pixel) * seen;
    if (close > 0.) {  // each cell holds one bead or none, somewhere in its middle, so that no other cell need be asked
        float3 at = p * 165., cell = floor(at);
        float2 h = h22(cell.xy + cell.z * 17.3), g = h22(cell.yx + cell.z * 5.7 + 11.);
        float3 d = at - cell - .5 - .22 * (float3(h, g.x) * 2. - 1.);
        float size = .07 + .15 * g.y * g.y, t = dot(d, d) / (size * size), is = step(t, 1.) * step(.45, fract(h.x * 7.3 + g.y * 3.1)) * close;
        m.n = leanInto(in, m.n, d * (-1.1 * is / size));
        m.film = mix(m.film, 1., is);
        m.filmRough = mix(m.filmRough, .12, is);
        m.rough = mix(m.rough, .3, is);
    }
    return max(film, run);
}

static void paintSkin(PersonOut in, const device PersonData& who, const device BodyData& body, float4 colour, float4 detail, float4 finish, float4 fold, float3 v,
                      float pixel, float3 warmth, float3 dust, thread Matter& m) {
    float skin = colour.a, crease = saturate(dot(fold.rgb, who.folds.xyz)) * skin, blood = saturate(fold.a * who.folds.w) * skin;
    float3 c = colour.rgb * mix(float3(1.), 2. * body.skin, skin);
    if (in.part == kHead) {  // at the hairline a pixel holds some of both, and only the skin is tinted
        float3 hairs = max(colour.rgb - .5 * skin, 0.) * saturate(4. - 4. * skin);
        c = (colour.rgb - hairs) * 2. * body.skin + hairs;
    }
    m.hair = finish.a;
    m.depth = skin * (1. - m.hair);
    float strain = who.sweat.z, face = sstep(1.40, 1.53, in.rest.y);  // by height, as the neck belongs to both parts
    Region place = region(in.rest);
    Grain slow = grain(in.rest * float3(15., 11., 15.)), uneven = {float2(.5), float3(0.), float3(0.)};
    float seen = sstep(.0072, .0030, pixel);
    if (seen > 0.) {
        uneven = grain(in.rest * 88.);
        uneven.value = mix(float2(.5), uneven.value, seen);
    }

    // blood, sun and age lie under the skin in patches
    m.colour = calm(c, 1. - .15 * skin);
    m.colour = mix(m.colour, m.colour * float3(1.22, .74, .70), blood * .42) * (1. - crease * float3(.34, .46, .50));
    float under = m.depth * (1. - .65 * face), tone = place.tanned - .10 + (slow.value.y - .5) * .18;
    m.colour *= 1. - under * tone * float3(.15, .235, .265);
    m.colour *= 1. + under * (slow.value.x - .5 + (uneven.value.y - .5) * .3) * float3(.04, -.04, -.05);
    m.colour *= 1. - m.depth * (place.worn * float3(.07, .15, .16) + strain * (1. - face) * float3(-.02, .045, .05));

    // the pictures know muscles, veins and sinews: they stand out as he strains. However deep they are, no slope gets steeper than a man is
    float3 n = turned(in, detail.xyz * 2. - 1.);
    float up = max(dot(n, m.round_), .2), k = 1. + .20 * strain * (1. - .7 * face) * m.depth;
    float3 slope = n / up - m.round_;
    slope *= k / sqrt(1. + .16 * k * k * dot(slope, slope));
    m.n = normalize(m.round_ + slope);
    float lost = saturate(.975 - length(detail.xyz * 2. - 1.)) * 1.2 * m.depth;  // pictures seen from afar have shorter normals: what they no longer show is roughness

    // light that has wandered through the flesh around a hollow comes out dark and red, on a ridge it is pale
    float open = min(in.occlusion, detail.a), hollow = sstep(.97, .50, open) * m.depth;
    m.occlusion = open * (1. - .22 * strain * hollow);
    m.colour *= (1. - hollow * float3(.12, .18, .21)) * (1. + .05 * m.depth * sstep(.95, 1., open));
    m.gleam = mix(1., sq(open) * (1. - .55 * hollow) * (1. - .7 * crease), m.depth);

    // it shines twice: dully from the skin itself, and sharper from the oil on it, which is nowhere spread evenly
    float oil = saturate(.44 + .5 * (slow.value.x - .5) + .25 * (uneven.value.x - .5) + .35 * finish.g + .40 * place.oily + face * (.16 * fold.r + .20 * fold.a) - .3 * place.worn);
    float glint = mix(.5, sstep(.30, .70, uneven.value.x), seen);  // it lies in islands, so a highlight breaks up instead of running over the whole chest
    m.rough = clamp(finish.r * (1. + m.depth * (.42 - .20 * oil + .12 * place.worn)), .18, .9);
    m.film = .80 * oil * mix(.40, 1., glint) * m.depth;
    m.filmRough = clamp(finish.r * (.78 - .16 * glint), .2, .6);
    m.creep = float3(.24, .09, .04) * m.depth;
    m.through = float3(1.05, .20, .07) * (finish.b * m.depth * (in.part == kHead ? 1. : .2));  // ears more than hands

    float much = m.depth * (1. + .9 * place.worn + .25 * place.oily - .68 * face);
    if (face > 0. && pixel < .0014) {  // lids and lips are the finest skin of all
        float3 eye = body.eyes[in.rest.x < 0. ? 1 : 0].xyz, mouth = float3(in.rest.x * .55, in.rest.y - eye.y + .072, in.rest.z - eye.z - .01);
        much *= 1. - .8 * saturate(1.6 * nearTo(in.rest, eye, .034) + 1.6 * nearTo(mouth, float3(0.), .026));
    }
    structure(in, much, pixel, uneven, seen, m, lost);
    float wash = 0.;
    if (who.sweat.x > .02) wash = sweat(in, who.sweat.x, who.sweat.y, finish.g * m.depth, mix(slow.value.x, uneven.value.x, .4), pixel, m);
    // dust settles on what faces up and climbs from the ground; sweat washes paths through it
    float lies = (.16 * sq(saturate(m.round_.y)) + .27 * sstep(.50, .05, in.rest.y)) * mix(.55, 1., sstep(.30, .70, slow.value.y)) * mix(.5, 1., sstep(.05, .16, in.rest.y)) * who.sweat.w * m.depth * (1. - .8 * face);  // the pictures have dusty feet already
    lies *= saturate(1. - 1.3 * wash);
    m.colour = mix(m.colour, dust, lies * .28);
    m.film *= 1. - .8 * lies;
    m.rough = mix(m.rough, .9, lies * .6);

    // slopes that are too fine for this pixel widen the highlight by as much as they are spread
    m.rough = sqrt(sqrt(sq(sq(m.rough)) + 2. * lost));
    m.filmRough = sqrt(sqrt(sq(sq(m.filmRough)) + lost));
    float turnedAway = dot(m.n, v);  // a slope behind the edge of the body cannot be seen
    if (turnedAway < .06) m.n = normalize(m.n + v * (.06 - turnedAway));
    m.strand = normalize(m.n * dot(in.up, m.n) - in.up);
    float edge = 1. - saturate(dot(m.round_, v));
    m.glow = m.colour * float3(1., .36, .20) * warmth * (m.depth * (.10 + .30 * pow(edge, 2.5)) * m.occlusion);
}
/// White, iris and pupil, shaded by the lids, and a light in it that never goes out. From afar all of it is painted a little
/// larger than it is, so that a man still looks at something when his eye is five pixels wide.
static void paintEye(PersonOut in, const device PersonData& who, const device BodyData& body, float3 v, float pixel, float3 bright, thread Matter& m) {
    int right = int(in.uv.x);
    float ball = body.eyes[right].w, afar = sstep(.0012, .0045, pixel), soft = pixel * .4;
    float r = in.rest.z > 0. ? length(in.rest.xy) : 1., iris = .0061 * (1. + .30 * afar);
    float side = abs(in.lean.x) / body.lidWidth, bow = 1. - .75 * side * side;
    float2 lids = right == 1 ? who.lids.zw : who.lids.xy;
    float above = lids.x * bow - in.lean.y, below = in.lean.y - lids.y * bow;
    float shade_ = (.15 + .85 * sstep(-.0006, .0062, above)) * (.55 + .45 * sstep(-.0004, .0030, below)) * (1. - .5 * sstep(.72, 1.1, side));
    float3 white = mix(float3(.50, .465, .41), float3(.38, .25, .20), sstep(.45, 1.05, side)) * (1. + .15 * afar - .7 * sstep(.005, .013, pixel));
    float ring = sstep(iris, iris * .55, r);
    float3 brown = mix(float3(.010, .005, .003), float3(.075, .031, .011), ring) * sstep(.0019 - soft, .0029 + soft, r);
    m.colour = mix(white, brown * (1. - .6 * afar), sstep(iris + soft + .0003, iris - soft - .0003, r));
    m.occlusion = mix(shade_, max(shade_, .75), afar);
    m.rough = .6;
    m.depth = .4;
    m.creep = float3(.35, .22, .16);
    m.film = .45 * (1. - afar);
    m.filmRough = .05 + .2 * afar;
    // the painters' light: up and to one side of where the eye looks at us, never smaller than most of a pixel
    float3 across = normalize(cross(float3(0., 1., 0.), v)), at = normalize(v + float3(0., .06, 0.) - across * .19);
    float size = max(.0011, pixel * .40), away = length(m.n - at) * ball;
    m.glow = bright * (sstep(size + soft, size - soft, away) * mix(1., .15, afar) * sstep(-.0005, .0010, above));
}
static void paintWear(PersonOut in, const device BodyData& body, float4 colour, float4 detail, float4 finish, float3 v, float pixel, float3 sky, thread Matter& m) {
    float woven = max(finish.b, detail.a) * (1. - finish.g);
    float3 c = mix(colour.rgb * mix(float3(1.), body.linen, finish.b), 2. * body.dye * dot(colour.rgb, float3(.30, .59, .11)), detail.a);
    float brown = sstep(.06, .20, min(c.r - c.g, c.g - c.b) / max(c.r, .01)) * (1. - finish.g);  // leather, rope, linen; not what is dyed, glazed or golden
    m.colour = calm(c, 1. - .42 * brown) * mix(1. - .40 * sstep(.30, .85, c.g), 1., finish.g);   // and the whitest linen is no brighter than chalk
    m.n = turned(in, detail.xyz * 2. - 1.);
    bool inside = in.uv.y > .6302 && in.uv.y < .6615;  // the lining: when he sits, most of it is no longer in the dark it was made in
    m.occlusion = inside ? max(min(in.occlusion, colour.a), .62) : min(in.occlusion, colour.a);
    m.metal = finish.g * sstep(.03, .18, (min(c.r, c.g) - c.b) / max(c.r, .01));  // that picture is coarser: blue between gold threads is not gold
    m.film = (1. - m.metal) * sstep(.30, .15, finish.r) * .6;  // glaze and polished leather
    m.filmRough = .14;
    m.rough = max(finish.r, mix(.80, mix(.30, .52, sstep(.0008, .003, pixel)), m.metal));  // dyes stay deep, and gold thread is only smooth from close by
    float edge = 1. - saturate(dot(m.n, v));
    m.creep = float3(.12) * (1. - m.metal);
    m.through = float3(1., .85, .65) * (.45 * woven);
    m.glow = m.colour * sky * (.35 * woven * edge * edge * edge * m.occlusion * m.occlusion * sstep(-.35, .35, m.n.y));  // the down on linen, where the sky can see it
}

fragment float4 personFragment(PersonOut in [[stage_in]], bool isOutside [[front_facing]], const device PersonData* people [[buffer(1)]], constant FrameUniforms& frame [[buffer(2)]],
                               const device BodyData* bodies [[buffer(5)]], texturecube<float> environment [[texture(5)]], depth2d_array<float> shadowMap [[texture(6)]],
                               texture2d_array<float> headColour [[texture(8)]], texture2d_array<float> headDetail [[texture(9)]],
                               texture2d_array<float> headFinish [[texture(10)]], texture2d_array<float> folds [[texture(11)]],
                               texture2d_array<float> bodyColour [[texture(12)]], texture2d_array<float> bodyDetail [[texture(13)]],
                               texture2d_array<float> bodyFinish [[texture(14)]], texture2d_array<float> wearColour [[texture(15)]],
                               texture2d_array<float> wearDetail [[texture(16)]], texture2d_array<float> wearFinish [[texture(17)]]) {
    const device PersonData& who = people[in.who];
    const device BodyData& body = bodies[in.who];
    float3 view = normalize(frame.camera - in.world);
    float pixel = max(length(dfdx(in.rest)), length(dfdy(in.rest)));

    Matter m;
    m.round_ = m.n = normalize(in.normal);
    m.metal = m.hair = m.film = m.depth = 0.;
    m.filmRough = .1;
    m.gleam = 1.;
    m.creep = m.through = m.strand = m.glow = float3(0.);
    if (in.part == kWear) {
        paintWear(in, body, (kLight ? wearColour.sample(kPaintLight, in.uv, body.wear, bias(-.7)) : wearColour.sample(kPaint, in.uv, body.wear, bias(-.7))), lookPaint(wearDetail, in.uv, body.wear), wearFinish.sample(kLinear, in.uv, body.wear), view,
                  pixel, frame.skyColour, m);
    } else if (in.part == kSkin) {
        paintSkin(in, who, body, lookPaint(bodyColour, in.uv, body.body), lookPaint(bodyDetail, in.uv, body.body), bodyFinish.sample(kLinear, in.uv, body.body),
                  float4(0.), view, pixel, frame.skinLight, frame.dustColour, m);
    } else if (in.part == kHead) {
        paintSkin(in, who, body, lookPaint(headColour, in.uv, body.head), lookPaint(headDetail, in.uv, body.head), headFinish.sample(kLinear, in.uv, body.head),
                  folds.sample(kLinear, in.uv, 0), view, pixel, frame.skinLight, frame.dustColour, m);
    } else if (in.part == kEye) {
        paintEye(in, who, body, view, pixel, frame.skyColour + frame.lightColour * (frame.lightIntensity * .35), m);
    } else {
        m.colour = in.part == kTeeth ? float3(.62, .53, .40) : float3(.38, .10, .085);
        m.occlusion = in.occlusion;
        m.rough = .35;
        m.film = .6;
    }
    if (in.part == kWear && in.uv.y > .6302 && in.uv.y < .6615 && dot(normalize(in.normal), view) < -.05) {  // a fold that has turned its lining out is cloth like the rest
        m.n = -m.n;
        m.round_ = -m.round_;
        m.occlusion = 1.;
        m.colour *= 1.5;
    }
    if (!isOutside) {  // of a kilt seen from far away
        m.n = -m.n;
        m.round_ = -m.round_;
        m.occlusion *= .6;
    }
    LightContext c = {frame, environment, shadowMap};
    return float4(throughAir(frame, lightUp(c, m, in.world, view, in.position.xy), in.world), 1.);
}
