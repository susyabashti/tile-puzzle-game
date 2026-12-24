// Data layouts shared by Swift and Metal.
#pragma once
#include <simd/simd.h>

#ifdef __METAL_VERSION__
#define SHADER_CONST constant
#else
#define SHADER_CONST static const
#endif

struct BakeUniforms {
    int32_t kind;
    float domain;      // world units across the texture
    float seed;
    float pixel;       // 1 / texture size
    float glyphSize;
    float inkSize;
    vector_float2 halfSize;  // interface parts only
    float rim;
    float tone;
    float unit;
    float pad;
};

// Everything that is the same for a whole frame.
struct FrameUniforms {
    matrix_float4x4 viewProjection;
    matrix_float4x4 view;
    matrix_float4x4 projection;
    matrix_float4x4 inverseViewProjection;
    matrix_float4x4 shadow;       // world to shadow map, 0..1
    vector_float3 camera;
    float time;
    vector_float3 lightDirection; // towards the sun or the moon
    float lightIntensity;
    vector_float3 lightColour;
    float ambient;
    vector_float3 skyColour;      // hemisphere light, already scaled
    float night;
    vector_float3 groundColour;
    float environmentMix;
    vector_float3 rimDirection;
    float environmentA;           // which two hours of reflections to blend
    vector_float3 rimColour;      // already scaled
    float environmentB;
    vector_float3 floorColour;
    float shadowTexel;
    vector_float3 fogColour;
    float fogDensity;
    vector_float3 fogSunColour;
    float shadowSoftness;
    vector_float3 sunDirection;
    float dust;
    vector_float3 dustColour;
    float exposure;
    vector_float2 viewport;
    float near;
    float far;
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
};

struct CarvedVertex {
    packed_vector_float3 position;
    packed_vector_float3 normal;
    float wall;             // 1 on the side walls
};

struct ParticleData {
    vector_float4 positionSize;
    vector_float4 colour;
    vector_float4 shape;    // kind, rotation, aspect, seed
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
    float pad0;
    float pad1;
};
