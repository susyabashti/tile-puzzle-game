// Runes, tiles, floor and frame: flat outlines lifted to their carved height, lit as real gold, stone and gems.
#include "Lighting.h"

constant bool kGround [[function_constant(0)]];  // the forecourt, with sand blown over its paving

struct CarvedVertex {
    packed_float3 position;
    packed_float3 normal;
    float wall;  // 1 on the side walls
};
struct CarvedOut {
    float4 position [[position]];
    float3 world;
    float2 uv;
    float2 local;
    float height;
    float wall;
    float3 effect [[flat]];
    float opacity [[flat]];
    float3 axisX [[flat]];
    float3 axisY [[flat]];
    float3 axisZ [[flat]];
    float3 wallNormal;
};


vertex CarvedOut carvedVertex(uint vid [[vertex_id]], uint iid [[instance_id]], const device CarvedVertex* vertices [[buffer(0)]],
                              const device InstanceData* instances [[buffer(1)]], constant FrameUniforms& frame [[buffer(2)]],
                              constant CarvedMaterial& m [[buffer(3)]], texture2d<float> relief [[texture(0)]]) {
    CarvedVertex v = vertices[vid];
    const device InstanceData& inst = instances[iid];
    float3 p = float3(v.position), n = float3(v.normal);
    CarvedOut o;
    o.uv = p.xy / m.domain + .5;
    o.local = p.xy;
    if (m.displaced) p.z = mix(m.base, relief.sample(kLinear, o.uv, level(m.displacementLod)).z, p.z);
    o.height = p.z;
    o.wall = v.wall;
    float4 w = inst.model * float4(p, 1.);
    o.world = w.xyz;
    o.position = frame.viewProjection * w;
    o.effect = inst.effect.xyz;
    o.opacity = inst.effect.w;
    o.axisX = normalize(inst.model[0].xyz);
    o.axisY = normalize(inst.model[1].xyz);
    o.axisZ = normalize(inst.model[2].xyz);
    o.wallNormal = o.axisX * n.x + o.axisY * n.y + o.axisZ * n.z;
    return o;
}

vertex float4 carvedShadow(uint vid [[vertex_id]], uint iid [[instance_id]], const device CarvedVertex* vertices [[buffer(0)]],
                           const device InstanceData* instances [[buffer(1)]], constant FrameUniforms& frame [[buffer(2)]],
                           constant CarvedMaterial& m [[buffer(3)]], constant uint& which [[buffer(4)]], texture2d<float> relief [[texture(0)]]) {
    CarvedVertex v = vertices[vid];
    float3 p = float3(v.position);
    if (m.displaced) p.z = mix(m.base, relief.sample(kLinear, p.xy / m.domain + .5, level(m.displacementLod)).z, p.z);
    float4 s = frame.shadow[which] * (instances[iid].model * float4(p, 1.));
    return float4(s.x * 2. - 1., 1. - s.y * 2., s.z, 1.);
}

fragment float4 carvedFragment(CarvedOut in [[stage_in]], constant FrameUniforms& frame [[buffer(2)]], constant CarvedMaterial& m [[buffer(3)]],
                               texture2d<float> relief [[texture(0)]], texture2d<float> colourMap [[texture(1)]],
                               texture2d<float> finishMap [[texture(2)]], texture2d<float> stoneGrain [[texture(3)]],
                               texture2d<float> metalGrain [[texture(4)]], texturecube<float> environment [[texture(5)]],
                               depth2d_array<float> shadowMap [[texture(6)]], texture2d<float> drifts [[texture(7), function_constant(kGround)]]) {
    bool onWall = in.wall > .5;
    float4 carving = kGround ? lookRepeat(relief, in.uv) : lookSharp(relief, in.uv);
    float ao = mix(carving.w, .75, in.wall);
    float3 n = float3(carving.xy, sqrt(max(0., 1. - dot(carving.xy, carving.xy))));
    float3 colour = onWall ? colourMap.sample(kLinear, in.uv, level(4. - m.dropped)).rgb : (kGround ? lookRepeat(colourMap, in.uv) : lookSharp(colourMap, in.uv)).rgb;
    float4 finish = onWall ? finishMap.sample(kLinear, in.uv, level(4. - m.dropped)) : (kGround ? lookRepeat(finishMap, in.uv) : lookSharp(finishMap, in.uv));  // rough, metal, glass
    // the sides of a keystone and its worn edges: too steep for a picture that was painted from the front
    float3 facet = cross(dfdx(in.world), dfdy(in.world));
    bool isSteep = m.glow == 3 && (onWall || abs(dot(facet, in.axisZ)) < .55 * length(facet));
    if (isSteep) colour = colourMap.sample(kLinear, in.uv, level(7. - m.dropped)).rgb;  // plain stone, or every speck at the edge would run down the side
    colour *= colour * m.tint;
    float deep = 0., embers = 0.;
    if (m.glow == 4) {  // what shines through the cracks of a tile, not a gem
        embers = onWall ? 0. : finish.z;
        finish.z = 0.;
        if (onWall) {  // the glaze is only skin deep
            colour = float3(.86, .72, .50);
            finish.x = .85;
        } else if (in.effect.y > 1.5) {  // takes two hits: the first breaks a cover of red enamel, held by a line of gold
            float2 q = abs(in.local);
            float ring = max(q.x, q.y), line = sstep(.011, .005, abs(ring - .470));
            colour = mix(float3(.80, .010, .018) * (.55 + 1.1 * colour.g), kGold, line);
            finish.x = mix(.13, .24, line);
            finish.y = line;
            embers = 0.;
        }
    }

    float3x3 frameOf = float3x3(in.axisX, in.axisY, in.axisZ);
    float3 view = normalize(frame.camera - in.world);

    if (m.fineFrequency > 0.) {  // grain you only see up close
        float vary = in.effect.z;
        bool onSide = (onWall && dot(in.wallNormal, in.axisZ) > -.5) || (isSteep && !onWall);  // and not on the back
        float2 dq = ((onSide ? float2(in.local.x + in.local.y, in.height * (m.glow == 3 ? 3. : 1.3)) : in.local) +
                     (vary > 0. ? .5 + fract(float2(vary * .713, vary * .371)) : float2(0.))) * .5 * m.fineFrequency;
        float4 ds = float4(.5, .5, .5, 1.), dm = float4(.5);
        if (kFewLooks) {  // a point is stone or metal, hardly ever both
            float2 dx = dfdx(dq), dy = dfdy(dq);
            if (finish.y > .5) dm = metalGrain.sample(kMirrorPlain, dq, gradient2d(dx, dy));
            else ds = stoneGrain.sample(kMirrorPlain, dq, gradient2d(dx, dy));
        } else {
            ds = lookMirror(stoneGrain, dq);
            dm = lookMirror(metalGrain, dq);
        }
        float gem = (1. - finish.y) * sstep(.1, .5, finish.z), stone = (1. - finish.y) * (1. - sstep(.0, .3, finish.z));
        float2 dn = (ds.xy - .5) * 2. * stone * m.fineStone + (dm.xy - .5) * 2. * finish.y * m.fineMetal;
        if (!onWall) n = normalize(float3(n.xy + dn, n.z));
        colour *= mix(1., (.58 + .84 * ds.z) * mix(.62, 1., ds.w), stone * m.fineTone);
        finish.x = clamp(finish.x + (dm.z - .5) * m.finePolish * finish.y, .06, 1.);
        colour *= mix(float3(1.), mix(float3(.40, .22, .10), float3(1.), sstep(.10, .74, ao)), finish.y * m.finePatina);
        if (m.depth > 0.) {  // clouds that hang below the polished face of a gem
            float3 vt = view * frameOf;
            float2 off = -vt.xy / max(vt.z, .4);
            float c1 = lookMirror(metalGrain, (in.local + off * m.depth) * .65 + vary * 3.1).a;
            float c2 = kLight ? c1 : lookMirror(metalGrain, (in.local + off * m.depth * 2.4) * 1.45 + .31 + vary * 5.7).a;
            deep = gem * (c1 * .62 + c2 * .38);
            colour *= mix(1., .52 + .95 * c1 * .7 + .55 * c2, gem);
        }
    }

    float cover = 1.;
    if (kGround) {
        float2 q = in.local;
#define DRIFT(p) (kFewLooks ? drifts.sample(kMirrorPlain, (p) / 32.) : lookMirror(drifts, (p) / 32.)).r
        float wide = DRIFT(q * .42), drift = wide * 5. + DRIFT(q * 2.1) * 1.2;
        float sand = max(sstep(6.4, 9.4, q.y + drift), .85 * sstep(.56, .70, DRIFT(q * .33 + 3.)) * sstep(.02, .12, .4 - carving.z + .2 * (kFewLooks ? .5 : DRIFT(q * 3.))));
        float phase = q.y * 14. + q.x * 3.4 + 15. * wide, ripple = pow(.5 + .5 * sin(phase), 2.2);
        float ripples = (kLight ? sstep(3., 1., fwidth(phase)) : sstep(2.2, .5, fwidth(phase))) * (.35 + .65 * sstep(.35, .62, DRIFT(q * .23 + 9.))) * frame.ripples;
        float near_ = sstep(1.2, .3, fwidth(q.x * 34.) + fwidth(q.y * 34.));
        float3 dune = frame.dustColour * (.70 + .46 * DRIFT(q * .9)) * (1. - .16 * ripples + .34 * ripple * ripples);
        if (near_ > 0.) {  // single grains and pebbles
            dune *= 1. + near_ * .30 * (vn(q * 34.) - .5);
            dune = mix(dune, dune * float3(.52, .48, .46) * (1. + .8 * vn(q * 2.)), sstep(.87, .91, vn(q * 7.3 + 4.)) * sstep(.45, .7, vn(q * .6 + 2.)) * near_);
        }
        // where it rains, grass grows up to the building site
        if (frame.meadow.w > 0.) {
            float turf = frame.meadow.w * sstep(9., 19., q.y + 7. * (wide - .5) + 3. * vn(q * .5)) * sstep(.10, .55, vn(q * .9 + 5.) * .6 + vn(q * 3.1) * .4 + .25 * frame.meadow.w);
            dune = mix(dune, frame.meadow.rgb * (.45 + .75 * vn(q * float2(5., 3.))) * (.75 + .5 * vn(q * float2(19., 11.))), turf);
        }
        colour = mix(colour, dune, sand);
        n = normalize(mix(n, float3(-.10 * cos(phase) * ripples, -.40 * cos(phase) * ripples, 1.), sand));
        finish.x = mix(finish.x, .96, sand);
        ao = mix(ao, 1., sand);
        cover = sstep(34., 20., q.y + 1.5 * sin(q.x * .5));
    }

    float3 normal = onWall ? normalize(in.wallNormal) : normalize(frameOf * n);
    float3 dx = dfdx(normal), dy = dfdy(normal);
    float rough = min(1., sqrt(finish.x * finish.x + min(.12, .35 * (dot(dx, dx) + dot(dy, dy)))));

    float3 emission = float3(0.);
    float2 p = in.uv - .5;
    float glow = in.effect.x;
    if (m.glow == 1 || m.glow == 2) {  // stone lights up on the side away from the sun, the way a cabochon does
        float w = finish.z * (1. - finish.y);
        float2 sun = -normalize((float3(frame.lightDirection) * frameOf).xy + 1e-5);
        float side = sstep(-.35, .42, dot(p, sun) * 1.6), fresnel = sq(1. - clamp(dot(normal, view), 0., 1.));
        emission += colour * w * (.22 + .85 * side * side * side + .60 * max(0., dot(n.xy, sun)) + .45 * fresnel + .55 * deep * deep);
        if (m.glow == 2) {
            float a = atan2(p.y, p.x + 1e-5);
            float3 iris = .5 + .5 * cos(6.283 * (float3(0., .33, .67) + length(p) * 1.6 - frame.time * .25 + .12 * sin(a * 8. + frame.time)));
            emission += iris * (1. - finish.y) * (.55 + .45 * sin(a * 8. - frame.time * 2.)) * 1.1 * sstep(.40, .1, length(p));
        }
        emission += (colour * .95 + float3(1., .66, .26) * finish.y * .22) * glow;
        if (in.world.z > -2.) {  // now and then a gleam runs over the whole board
            float at = dot(in.world.xy, float2(.84, .54)) - (fract(frame.time * .13) * 32. - 11.);
            float gleam = exp(-sq(at * 1.5)) + .55 * exp(-sq((at + 1.25) * 4.5));
            emission += (colour * .8 * w + float3(1., .72, .34) * finish.y * .8 * (.25 + .75 * sq(saturate(n.x * .6 + n.y * .8 + .35)))) * gleam;
        }
        if (in.effect.y > .5) {  // a line rune pulses along its row and column
            float dim = 1. - .6 * dot(colour, float3(.33)), cross_ = max(exp(-sq(p.x * 13.)), exp(-sq(p.y * 13.))), f = fract(frame.time * .9);
            float pulse = exp(-sq((max(abs(p.x), abs(p.y)) - f * .5) * 12.));
            emission += float3(1.6, 1.0, .45) * dim * (cross_ * cross_ * pulse * 1.1 + .22 * finish.y * (.6 + .4 * sin(frame.time * 5.)));
        }
    } else if (m.glow == 3) {
        emission += float3(1., .7, .3) * glow * .25;
    } else if (m.glow == 4) {
        // light wells up in the tiles that still have to go, in slow waves from corner to corner
        float wave = .5 + .5 * sin(frame.time * 1.6 - (in.world.x - in.world.y) * .62);
        wave *= wave;
        float2 q = abs(in.local);
        float rim = sstep(.36, .42, max(q.x, q.y));
        emission += float3(1., .62, .25) * max(glow - .45, 0.) * 1.6 + colour * min(glow, .45) * 2.2;  // the call of the last ones, and the heat before it breaks
        emission += float3(2.0, 1.45, .55) * embers * (.55 + 1.3 * wave + 1.4 * glow);
        emission += colour * rim * (onWall ? 0. : .42 + .55 * wave);
    }

    Finish f;
    f.albedo = colour;
    f.roughness = rough;
    f.metallic = finish.y;
    f.coat = m.coat * (1. - finish.y) * sstep(.75, .40, finish.x);
    f.coatRoughness = m.coatRoughness;
    f.environment = m.environment;
    f.occlusion = ao;
    f.glass = step(.02, finish.z);
    f.emission = emission;
    LightContext c = {frame, environment, shadowMap};
    float3 lit = shade(c, f, in.world, normal, view, in.position.xy);
    if (kGround) lit = throughAir(frame, lit, in.world);
    return float4(lit, 1.) * in.opacity * cover;
}

// ---- soft contact shadow under each rune ----
struct ContactOut {
    float4 position [[position]];
    float2 p;
    float strength;
};
vertex ContactOut contactVertex(uint vid [[vertex_id]], uint iid [[instance_id]], const device float4* spots [[buffer(0)]],
                                constant FrameUniforms& frame [[buffer(2)]]) {
    float2 q = float2(vid & 1, vid >> 1) - .5;
    float4 s = spots[iid];
    ContactOut o;
    o.p = q * 1.5;
    o.strength = s.w;
    o.position = frame.viewProjection * float4(s.xy + q * 1.5 * s.w, s.z, 1.);
    return o;
}
// The same, lying flat under blocks and people.
vertex ContactOut groundContactVertex(uint vid [[vertex_id]], uint iid [[instance_id]], const device float4* spots [[buffer(0)]],
                                      constant FrameUniforms& frame [[buffer(2)]]) {
    float2 q = float2(vid & 1, vid >> 1) - .5;
    float4 s = spots[iid];
    ContactOut o;
    o.p = q * 1.5;
    o.strength = s.w;
    o.position = frame.viewProjection * float4(s.x + q.x * 3. * s.z, frame.groundHeight + .012, s.y - q.y * 3. * s.z, 1.);
    return o;
}
fragment float4 contactFragment(ContactOut in [[stage_in]]) {
    float d = length(max(abs(in.p) - .3, 0.));
    return float4(0., 0., 0., .80 * in.strength * pow(max(0., 1. - d / .38), 2.));
}

// ---- the glass tube of golden sand that measures the workers' patience ----
struct TubeOut {
    float4 position [[position]];
    float3 world;
    float3 normal;
    float3 local;
};
struct PlainVertex {
    packed_float3 position;
    packed_float3 normal;
};
vertex TubeOut plainVertex(uint vid [[vertex_id]], uint iid [[instance_id]], const device PlainVertex* v [[buffer(0)]],
                           const device InstanceData* instances [[buffer(1)]], constant FrameUniforms& frame [[buffer(2)]]) {
    float4x4 m = instances[iid].model;
    TubeOut o;
    o.local = float3(v[vid].position);
    float4 w = m * float4(o.local, 1.);
    float3 sx = m[0].xyz, sy = m[1].xyz, sz = m[2].xyz, n = float3(v[vid].normal);
    o.world = w.xyz;
    o.normal = sx * (n.x / dot(sx, sx)) + sy * (n.y / dot(sy, sy)) + sz * (n.z / dot(sz, sz));
    o.position = frame.viewProjection * w;
    return o;
}
fragment float4 tubeFragment(TubeOut in [[stage_in]], constant FrameUniforms& frame [[buffer(2)]], constant float4& state [[buffer(3)]],
                             texturecube<float> environment [[texture(5)]], depth2d_array<float> shadowMap [[texture(6)]]) {
    float fill = state.x, low = state.y, halfLength = state.z, t = frame.time;
    float along = in.local.x / halfLength * .5 + .5, across = in.local.y;
    float edge = fill + .010 * sin(across * 30. + t * .7) + .02 * across;
    float full = sstep(edge + .004, edge - .004, along);
    const float fine = kLight ? 58. : 95.;
    float2 cell = float2(in.local.x + t * .04, across) * fine;  // fine sand, creeping along together
    cell.x += h11(floor(cell.y)) * 7.;
    float grain = mix(.5, h21(floor(cell)), sstep(1.2, .4, fwidth(in.local.x) * fine));
    float3 sand = float3(1., .36, .035);
    float wave = .5 + .5 * sin(in.local.x * 3. - t * 2.2 + sin(in.local.x * 7. + t) * .8);
    float3 hot = mix(sand, float3(1., .12, .03), low * (.6 + .4 * sin(t * 9.)));
    Finish f;
    f.albedo = mix(float3(.02, .015, .01), sand * (.10 + .2 * grain), full);
    f.roughness = .05;
    f.metallic = 0.;
    f.coat = 1.;
    f.coatRoughness = .03;
    f.environment = 1.3;
    f.occlusion = 1.;
    f.glass = 1.;
    f.emission = hot * full * (.34 + .22 * wave + .45 * grain * grain + 1.6 * sstep(.02, 0., abs(along - edge)));
    LightContext c = {frame, environment, shadowMap};
    return float4(shade(c, f, in.world, normalize(in.normal), normalize(frame.camera - in.world), in.position.xy), 1.);
}
fragment float4 gemFragment(TubeOut in [[stage_in]], constant FrameUniforms& frame [[buffer(2)]], constant float4& lit [[buffer(3)]],
                            texturecube<float> environment [[texture(5)]], depth2d_array<float> shadowMap [[texture(6)]]) {
    int i = clamp(int(floor(in.world.x / .92 + 2.)), 0, 3);
    Finish f;
    f.albedo = float3(.10, .012, .012);
    f.roughness = .08;
    f.metallic = 0.;
    f.coat = 1.;
    f.coatRoughness = .03;
    f.environment = 1.;
    f.occlusion = 1.;
    f.glass = 1.;
    f.emission = float3(1., .045, .02) * lit[i] * (.75 + .3 * sin(frame.time * 3. + float(i)));
    LightContext c = {frame, environment, shadowMap};
    return float4(shade(c, f, in.world, normalize(in.normal), normalize(frame.camera - in.world), in.position.xy), 1.);
}
