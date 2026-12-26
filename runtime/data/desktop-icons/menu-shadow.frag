#version 440

layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;

layout(std140, binding = 0) uniform Params {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec2 pixels;
    float strength;
    vec4 falloff;
    float tail;
    float outermost;
    vec2 nearStart;
    vec2 farStart;
};

// The share of the shadow that the pixel whose centre lies this far inside an edge receives.
float share(float depth)
{
    float pixel = depth - 1.5;
    float reached = mix(outermost, falloff.x, clamp(pixel + 1.0, 0.0, 1.0));
    reached = mix(reached, falloff.y, clamp(pixel, 0.0, 1.0));
    reached = mix(reached, falloff.z, clamp(pixel - 1.0, 0.0, 1.0));
    reached = mix(reached, falloff.w, clamp(pixel - 2.0, 0.0, 1.0));
    reached = mix(reached, tail, clamp(pixel - 3.0, 0.0, 1.0));
    return mix(reached, 1.0, clamp(pixel - 4.0, 0.0, 1.0));
}

void main()
{
    vec2 position = qt_TexCoord0 * pixels;
    vec2 depth = min(position + nearStart, pixels - position + farStart);
    fragColor = vec4(0.0, 0.0, 0.0, strength * share(depth.x) * share(depth.y) * qt_Opacity);
}
