// What polished things reflect: a painted room of light for every hour, so gold has something to look at.
#include "Common.h"

struct Room {
    float3 light = float3(0.);
    float3 d;

    void spot(float3 at, float width, float soft, float3 c) { light += c * sstep(width, width + soft, dot(d, normalize(at))); }

    void window_(float3 at, float2 half_, float3 c, float nx = 2., float ny = 2.) {  // a tall window with bars
        float3 D = normalize(at), R = normalize(float3(D.z, 0., -D.x)), U = cross(D, R);
        float t = dot(d, D);
        if (t < .2) return;
        float2 q = float2(dot(d, R), dot(d, U)) / t / half_;
        if (abs(q.x) > 1.08 || abs(q.y) > 1.08) return;
        float edge = sstep(1.06, .92, abs(q.x)) * sstep(1.06, .92, abs(q.y));
        float a = abs(fract((q.x + 1.) / 2. * nx) - .5), b = abs(fract((q.y + 1.) / 2. * ny) - .5);
        light += c * edge * (nx > 1. ? sstep(.49, .44, a) : 1.) * (ny > 1. ? sstep(.49, .45, b) : 1.) * (.75 + .25 * q.y);
    }

    void ground(float3 base) {  // low hills around the horizon
        float az = atan2(d.z, d.x), hill = .05 + .05 * sin(az * 3. + 1.) + .025 * sin(az * 11.) + .02 * sin(az * 23. + 2.);
        if (d.y < hill && d.y > -.35) base *= 1. - sstep(-.35, -.05, d.y) * .55;
        light += base;
    }
};

static float3 goldenRoom(float3 d) {
    Room r;
    r.d = d;
    float u = max(0., d.y), w = max(0., -d.y), h = exp(-abs(d.y) * 5.);
    r.ground(float3(.055, .048, .07) + float3(.15, .16, .23) * u + float3(.40, .20, .085) * h + float3(.06, .035, .02) * w);
    r.window_(float3(-.27, .34, 1.), float2(.115, .15), float3(7.5, 6.4, 5.2));
    r.spot(float3(-.5, .75, .55), .86, .05, float3(9., 6.6, 4.2));
    r.window_(float3(.75, .35, .5), float2(.20, .5), float3(1.3, 2.0, 3.0), 3., 1.);
    r.spot(float3(-.8, .05, .6), .93, .04, float3(5., 2.6, 1.));
    r.spot(float3(.1, .95, -.2), .8, .12, float3(3.2, 2.5, 1.9));
    r.spot(float3(-.05, .10, 1.), .70, .29, float3(1.15, .92, .66));
    r.spot(float3(.25, -.55, .8), .92, .06, float3(.9, .5, .25));
    return r.light;
}
static float3 nightRoom(float3 d) {
    Room r;
    r.d = d;
    float u = max(0., d.y), w = max(0., -d.y), h = exp(-abs(d.y) * 5.);
    r.ground(float3(.030, .036, .065) + float3(.05, .08, .19) * u + float3(.07, .085, .15) * h + float3(.035, .025, .03) * w);
    r.window_(float3(-.27, .36, 1.), float2(.10, .14), float3(5.2, 5.8, 7.0));
    r.spot(float3(-.45, .78, .5), .87, .05, float3(4.6, 5.4, 7.2));
    r.spot(float3(-.85, -.12, .55), .90, .06, float3(9., 4.0, 1.2));
    r.spot(float3(.85, -.12, .55), .90, .06, float3(9., 4.0, 1.2));
    r.window_(float3(.62, .30, .75), float2(.10, .42), float3(2.6, 1.7, .9), 1., 3.);
    r.spot(float3(.1, .95, -.2), .82, .12, float3(1.6, 2.0, 3.0));
    r.spot(float3(-.05, .10, 1.), .70, .29, float3(.62, .52, .44));
    r.spot(float3(0., -.62, .8), .90, .08, float3(1.6, .7, .2));
    return r.light;
}
static float3 dayRoom(float3 d) {
    Room r;
    r.d = d;
    float u = max(0., d.y), w = max(0., -d.y), h = exp(-abs(d.y) * 5.);
    r.ground(float3(.16, .18, .22) + float3(.10, .22, .52) * u + float3(.34, .34, .32) * h + float3(.26, .21, .13) * w);
    r.window_(float3(-.27, .36, 1.), float2(.12, .15), float3(7.4, 7.1, 6.6));
    r.spot(float3(-.5, .78, .5), .88, .05, float3(11., 9.8, 7.8));
    r.window_(float3(.78, .30, .5), float2(.20, .5), float3(1.8, 2.6, 3.6), 3., 1.);
    r.spot(float3(.1, .95, -.2), .8, .12, float3(2.4, 2.8, 3.4));
    r.spot(float3(-.05, .10, 1.), .70, .29, float3(.75, .68, .56));
    r.spot(float3(-.8, .1, .6), .92, .05, float3(2.8, 2.5, 2.0));
    return r.light;
}

// One room per hour of the day table, unrolled onto a flat map.
kernel void paintRoom(texture2d<float, access::write> out [[texture(0)]], constant uint& hour [[buffer(0)]], uint2 id [[thread_position_in_grid]]) {
    float2 uv = (float2(id) + .5) / float2(out.get_width(), out.get_height());
    float el = (uv.y - .5) * M_PI_F, az = (uv.x - .5) * 2. * M_PI_F;
    float3 d = float3(cos(az) * cos(el), sin(el), sin(az) * cos(el)), c;
    switch (hour) {
        case 0: c = goldenRoom(d) * float3(1.02, 1.02, 1.30); break;
        case 1: c = dayRoom(d); break;
        case 2: c = dayRoom(d) * float3(1.08, 1.0, .90); break;
        case 3: c = goldenRoom(d); break;
        case 4: c = goldenRoom(d) * float3(.30, .27, .42) + nightRoom(d) * float3(.72, .74, .86); break;
        default: c = nightRoom(d);
    }
    out.write(float4(c, 1.), id);
}
