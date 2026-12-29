// Data layouts shared by Swift and Metal.
#ifndef SHADER_TYPES_H
#define SHADER_TYPES_H
#ifdef __METAL_VERSION__
#include <metal_stdlib>
#endif
#include <simd/simd.h>

struct BakeUniforms {
    int32_t kind;
    float domain;      // world units across the texture
    float seed;
    float pixel;       // 1 / texture size
    float glyphSize;
    float inkSize;
};

// One part of the interface, measured in units of a hundred points.
struct KitUniforms {
    vector_float2 size;      // of the whole picture
    vector_float2 halfSize;  // of the part in it
    float pixel;
    float rim;
    float tone;
    float glow;
    float seed;
    float glyphSize;
    int32_t kind;
    int32_t pad;
};

// One flat thing in the interface.
struct FlatData {
    vector_float4 place;     // left, top, width, height in pixels
    vector_float4 window;    // the part of its picture that shows
    vector_float4 colour;    // not yet multiplied by its opacity
    vector_float4 colour2;   // where a gradient ends
    vector_float4 shape;     // see FlatKind
    int32_t kind;
    int32_t pad0;
    int32_t pad1;
    int32_t pad2;
};

// Everything that is the same for a whole frame.
struct FrameUniforms {
    matrix_float4x4 viewProjection;
    matrix_float4x4 view;
    matrix_float4x4 projection;
    matrix_float4x4 inverseViewProjection;
    matrix_float4x4 shadow[2];    // world to shadow map, 0..1: around the board, and the whole site
    vector_float3 camera;
    float time;
    vector_float3 lightDirection; // towards the sun or the moon
    float lightIntensity;
    vector_float3 lightColour;
    float ambient;
    vector_float3 skyColour;      // hemisphere light, already scaled
    float night;
    vector_float3 groundColour;
    float shadowTexel;
    vector_float3 rimDirection;
    float ripples;                // how much the wind has combed the sand of the forecourt
    vector_float3 rimColour;      // already scaled
    float pad1;
    vector_float2 shadowSoftness;
    vector_float2 pad2;
    vector_float3 fogColour;
    float fogDensity;
    vector_float3 fogSunColour;
    float groundHeight;
    vector_float3 sunDirection;
    float dust;
    vector_float3 dustColour;
    float exposure;
    vector_float2 viewport;
    float near;
    float far;
    vector_float4 fires[4];       // place and strength of the fire bowls
    vector_float3 fireColour;
    float pad3;
    vector_float3 skinLight;      // the light that glows through skin
    float pad4;
    vector_float4 meadow;         // the grass on the far side of the forecourt, and how much of it there is
    vector_float4 nearAcross;     // where the shadow map around the board counts, the light way: from 0 to 1 in both
    vector_float4 nearDown;
    // lights that burn for a moment, where a rune bursts or a beam runs along the board
    vector_float4 flareCount;     // x: how many there are
    vector_float4 flarePlaces[8]; // their middle, and how far they reach
    vector_float4 flareBars[8];   // half the length of a bar of light, and one over its square; nothing for a point
    vector_float4 flareColours[8]; // already scaled
};

// The land beyond the forecourt has its own, simpler light.
struct FarUniforms {
    matrix_float4x4 shadow;       // world to its shadow map, 0..1
    vector_float3 light;          // towards the sun or the moon
    float fog;
    vector_float3 sun;            // already scaled
    float environment;
    vector_float3 sky;
    float lamp;                   // how bright the windows of the village are
    vector_float3 ground;
    float shadowTexel;
    vector_float3 water;
    float river;                  // where the middle of the Nile runs, along z
    vector_float4 sea;            // where the water lies: left, right, back, front
    vector_float3 waterTint;
    float waterLevel;
};

// What the ground is made of around the wonders after the pyramid.
struct CountryUniforms {
    vector_float3 soil;
    float level;                  // of the water
    vector_float3 darkGrass;
    float surf;                   // how much the water breaks on the shore
    vector_float3 lightGrass;
    float pad0;
    vector_float3 rock;
    float pad1;
    vector_float3 sand;
    float pad2;
};

struct InstanceData {
    matrix_float4x4 model;
    vector_float4 effect;   // x glow, y line rune, z variation, w opacity
    vector_float4 tint;
};

// One carved surface: which bake it uses and how it takes the light.
struct CarvedMaterial {
    vector_float3 tint;
    float domain;
    float base;             // height of the walls' foot
    float displacementLod;
    float coat;
    float coatRoughness;
    float environment;
    float fineFrequency;
    float fineStone;
    float fineMetal;
    float fineTone;
    float finePolish;
    float finePatina;
    float depth;            // inner clouding of the gems
    int32_t glow;           // 0 none, 1 rune, 2 star rune, 3 keystone, 4 slab
    int32_t displaced;
    float dropped;          // how many of the finest levels its textures do without
};

struct ParticleData {
    vector_float4 positionSize;
    vector_float4 colour;
    vector_float4 shape;    // kind and, as its fraction, how much of its life is over; rotation, aspect, seed
};

struct GradeUniforms {
    vector_float3 lift;
    float bloom;
    vector_float3 gain;
    float threshold;
    vector_float3 rayColour;
    float rays;
    vector_float2 sunOnScreen;
    float vignette;
    float exposure;
    float saturation;
    float contrast;
    float occlusion;
    float time;
    float fade;
    float headroom;         // how far past white the display can go right now
    float soften;           // 1 when the picture lies out of focus behind a menu
    float span;             // when it still has to be made larger: the brightest light in it, and it is kept as square roots of shares of that
};

struct SkyUniforms {
    vector_float3 sun;       // directions in the world
    float sunElevation;      // the one the light is scattered for
    vector_float3 moon;
    float moonStrength;
    vector_float3 disc;
    float discRadius;
    vector_float3 glow;
    float exposure;
    vector_float3 warmth;
    float night;
    vector_float3 belt;
    float cover;
    vector_float3 zenith;
    float time;
    vector_float3 horizon;
    float halfWidth;         // the window of sky the camera can see, in radians
    vector_float3 horizonSun;
    float bottom;
    vector_float3 cloudSun;
    float top;
    vector_float3 cloudAmbient;
    float squeeze;
    vector_float3 cloudLow;
    uint32_t firstRow;
    float cloudShare;        // how far the older clouds have given way to the newer ones, 0...1
    float pad0;
    float pad1;
    float pad2;
};

// Limestone on any shape: one baked quarry face, projected from three sides.
struct StoneMaterial {
    float scale;
    float bump;
    float roughness;
    float environment;
    float dust;
    float tone;
    float pits;
    int32_t worn;            // 1 for unit blocks with worn edges
    float cut;               // casing: everything below this height is still missing
    float pad0;
    float pad1;
    float pad2;
};

// What stays the same about one person, read from People.pack.
struct BodyData {
    vector_float4 legPlaces[4];  // thigh: height of its upper and lower end, its middle (x, z) at the upper one; the middle at the lower one; then the shin
    vector_float4 legShape[48];  // how far the skin is from there: 8 heights of 12 directions for the thigh, then for the shin
    vector_float4 eyes[2];       // middle of each eyeball, its size
    vector_float3 skin;
    float kiltStep;              // rows of the hanging cloth to the metre
    vector_float3 dye;
    float lidWidth;              // half of it
    vector_float3 linen;
    int32_t head;                // slices of the pictures
    int32_t body;
    int32_t wear;
    int32_t pad0;
};

// How one person is at this moment.
struct PersonData {
    vector_float4 gaze;      // where the left and the right eye turn: down and to the person's left, in radians
    vector_float4 lids;      // edges above and below the left and the right eye, from the middle of the eyeball
    vector_float4 folds;     // forehead, between the brows, smile lines, blood in the cheeks
    vector_float4 sweat;     // how wet, how far it has run, how hard the muscles work, how much dust lies on the skin
    int32_t bones;           // where this person's bones, and soft points with the cloth behind them, start
    int32_t flesh;
    int32_t shapeStarts[16]; // the shapes that touch each section of the body, one list after the other: where they begin, and in the end where the last one ends
};

// One shape of face or body at work: a run of points that it moves.
struct ShapeData {
    int32_t first;
    int32_t count;
    int32_t entry;           // of its first point in the list of moves
    float amount;            // metres to the step
    float turn;              // the same for normals
    int32_t pad0;
    int32_t pad1;
    int32_t pad2;
};
#endif
