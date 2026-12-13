// Procedural GLSL ES 3.00 Shaders for ChainGuard-TRACE Northline WebGL2 Engine
// Features: Cinematic Black Hole (Dark Mode) / White Hole (Light Mode) with Einstein ring
// and tilted accretion disk, full-screen animated transaction-network graph, and flow particles.

export const FULLSCREEN_VERT = `#version 300 es
precision highp float;
out vec2 vUv;
void main() {
  vec2 pos = vec2((gl_VertexID == 1) ? 3.0 : -1.0, (gl_VertexID == 2) ? 3.0 : -1.0);
  vUv = pos * 0.5 + 0.5;
  gl_Position = vec4(pos, 0.0, 1.0);
}
`;

export const COMPOSITE_FRAG = `#version 300 es
precision highp float;
in vec2 vUv;
out vec4 fragColor;

uniform float uTime;
uniform float uProgress;
uniform int uSceneA;
uniform int uSceneB;
uniform int uTransitionType; // 0=none, 1=circle, 2=wipe, 3=burst
uniform float uTransitionMix;
uniform vec2 uResolution;
uniform vec2 uPointer;
uniform float uParallax;
uniform int uChromaticTaps;
uniform float uGrainEnabled;
uniform float uReducedContrast;
uniform float uLightMode;

float hash(vec2 p) {
  p = fract(p * vec2(123.34, 456.21));
  p += dot(p, p + 45.32);
  return fract(p.x * p.y);
}

float noise(vec2 p) {
  vec2 i = floor(p);
  vec2 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  float a = hash(i);
  float b = hash(i + vec2(1.0, 0.0));
  float c = hash(i + vec2(0.0, 1.0));
  float d = hash(i + vec2(1.0, 1.0));
  return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

float fbm(vec2 p) {
  float v = 0.0;
  float a = 0.5;
  mat2 rot = mat2(0.8, 0.6, -0.6, 0.8);
  for (int i = 0; i < 3; i++) {
    v += a * noise(p);
    p = rot * p * 2.02;
    a *= 0.5;
  }
  return v;
}

vec3 renderSingularity(vec2 centered, vec2 center, float scale, float isLight) {
  vec2 rel = (centered - center) / scale;
  float d = length(rel);
  float horizonR = 0.145;

  // Gravitational lensing coordinate warp
  float bend = 0.022 / max(0.035, d * d + 0.02);
  vec2 lensed = rel * (1.0 - bend);
  float bgMist = fbm(lensed * 3.2 + vec2(uTime * 0.02, -uTime * 0.015));

  if (isLight > 0.5) {
    // Light Mode: Spiral Galaxy & Stars strictly in the Light Mode palette
    vec3 canvas = mix(vec3(0.925, 0.935, 0.96), vec3(0.978, 0.982, 0.992), bgMist);
    vec3 col = canvas;

    // Tilted spiral galaxy (-18 deg)
    float gc = 0.95, gs = -0.31;
    vec2 gRel = vec2(rel.x * gc - rel.y * gs, rel.x * gs + rel.y * gc);
    vec2 gUv = vec2(gRel.x, gRel.y * 2.1);
    float gR = length(gUv);
    float gAng = atan(gUv.y, gUv.x);

    float armWave = 0.5 + 0.5 * cos(gAng * 2.0 - log(max(0.02, gR)) * 5.2 - uTime * 0.28);
    float dust = fbm(gUv * 7.5 + vec2(uTime * 0.03, -uTime * 0.02));
    float galaxyDisk = exp(-gR * 3.6) * (0.28 + 0.72 * pow(armWave, 1.8)) * (0.55 + 0.45 * dust);
    float galaxyCore = exp(-gR * 12.0);

    vec3 slateDust = vec3(0.42, 0.44, 0.50);
    vec3 inkArm = vec3(0.16, 0.17, 0.22);
    vec3 sandCore = vec3(0.76, 0.65, 0.46);

    col = mix(col, slateDust, clamp(galaxyDisk * 0.42, 0.0, 0.48));
    col = mix(col, inkArm, clamp(galaxyDisk * armWave * 0.24, 0.0, 0.30));
    col = mix(col, sandCore, clamp(galaxyCore * 0.35, 0.0, 0.35));

    // Crisp monochrome stars in Light Mode ink/slate
    vec2 starGrid1 = centered * 26.0;
    vec2 id1 = floor(starGrid1);
    vec2 f1 = fract(starGrid1) - 0.5;
    float h1 = hash(id1);
    if (h1 > 0.84) {
      vec2 offset = vec2(hash(id1 + 11.3), hash(id1 + 27.9)) - 0.5;
      float sd = length(f1 - offset * 0.65);
      float twinkle = 0.65 + 0.35 * sin(uTime * 1.8 + h1 * 40.0);
      float star = smoothstep(0.11, 0.015, sd) * twinkle;
      col = mix(col, inkArm, clamp(star * 0.65, 0.0, 0.70));
    }

    vec2 starGrid2 = centered * 48.0 + 13.7;
    vec2 id2 = floor(starGrid2);
    vec2 f2 = fract(starGrid2) - 0.5;
    float h2 = hash(id2);
    if (h2 > 0.88) {
      float sd2 = length(f2);
      float star2 = smoothstep(0.10, 0.01, sd2);
      col = mix(col, slateDust, clamp(star2 * 0.55, 0.0, 0.60));
    }

    return clamp(col, 0.0, 1.0);
  }

  // Dark Mode: Black Hole with tilted accretion disk (-14 deg)
  float ca = 0.97, sa = -0.24;
  vec2 rotRel = vec2(rel.x * ca - rel.y * sa, rel.x * sa + rel.y * ca);
  vec2 diskUv = vec2(rotRel.x, rotRel.y * 3.6);
  float diskR = length(diskUv);
  float ang = atan(diskUv.y, diskUv.x);

  float spiral = fbm(vec2(diskR * 12.0 - uTime * 0.45, ang * 3.0 + uTime * 0.9));
  float streaks = 0.5 + 0.5 * sin(diskR * 42.0 - uTime * 2.2 + spiral * 4.5);
  float doppler = 0.72 + 0.35 * clamp(-rotRel.x * 2.5, -1.0, 1.0);
  float diskMask = exp(-pow((diskR - 0.30) / 0.14, 2.0)) * (0.45 + 0.55 * streaks) * doppler;

  float haloR = abs(d - horizonR * 1.18);
  float einsteinHalo = exp(-haloR * 22.0) * (0.55 + 0.45 * spiral);
  float photonRing = exp(-abs(d - horizonR * 1.02) * 65.0);
  float outerGlow = exp(-max(0.0, d - horizonR) * 5.0) * 0.32;

  float behindMask = smoothstep(horizonR - 0.01, horizonR + 0.02, d);
  float frontDisk = (rotRel.y < 0.0) ? 1.0 : behindMask;
  float diskIntensity = diskMask * frontDisk;

  vec3 canvas = mix(vec3(0.042, 0.040, 0.048), vec3(0.12, 0.125, 0.145), bgMist * 0.7);
  vec3 silverGlow = vec3(0.88, 0.90, 0.95) * diskIntensity + vec3(0.83, 0.71, 0.51) * diskIntensity * 0.25;
  vec3 haloCol = vec3(0.76, 0.79, 0.85) * einsteinHalo * 0.65;
  vec3 ringCol = vec3(0.97, 0.98, 1.0) * photonRing * 1.25;
  vec3 col = canvas + silverGlow + haloCol + ringCol + vec3(0.35, 0.37, 0.42) * outerGlow;
  float core = smoothstep(horizonR + 0.004, horizonR - 0.004, d);
  col = mix(col, vec3(0.004, 0.004, 0.006), core);
  return clamp(col, 0.0, 1.0);
}

vec3 renderScene(int idx, vec2 uv, vec2 pOffset) {
  vec2 centered = (uv - 0.5) * vec2(uResolution.x / max(1.0, uResolution.y), 1.0);
  centered += pOffset * 0.04;

  if (idx == 0) {
    float clouds = fbm(centered * 2.4 + vec2(uTime * 0.025, uProgress * 0.5));
    float mist = fbm(centered * 5.0 - vec2(uTime * 0.04, 0.0));
    vec3 base = mix(vec3(0.055, 0.051, 0.059), vec3(0.16, 0.165, 0.185), clouds);
    base += vec3(0.10, 0.105, 0.12) * smoothstep(0.45, 0.9, mist);
    float horizonGlow = exp(-abs(centered.y + 0.12) * 5.5);
    base += vec3(0.14, 0.145, 0.16) * horizonGlow;
    if (uLightMode > 0.5) {
      vec3 lightSky = mix(vec3(0.915, 0.928, 0.955), vec3(0.98, 0.985, 0.994), clouds * 0.65 + mist * 0.25);
      // Subtle stars & emerging galaxy hint on scroll
      vec2 sg = centered * 26.0;
      vec2 sid = floor(sg);
      float sh = hash(sid);
      if (sh > 0.87) {
        float sd = length(fract(sg) - 0.5);
        float star = smoothstep(0.10, 0.015, sd) * (0.65 + 0.35 * sin(uTime * 1.6 + sh * 30.0));
        lightSky = mix(lightSky, vec3(0.18, 0.20, 0.26), star * 0.5);
      }
      vec3 gal = renderSingularity(centered, vec2(0.32, 0.02), 0.72 + uProgress * 0.9, uLightMode);
      return mix(lightSky, gal, smoothstep(0.02, 0.24, uProgress) * 0.65);
    }
    vec3 bh = renderSingularity(centered, vec2(0.32, 0.02), 0.72 + uProgress * 0.9, uLightMode);
    return mix(base, bh, smoothstep(0.02, 0.24, uProgress) * 0.65);
  }

  if (idx == 1) {
    vec2 orbitCenter = vec2(0.28 - (uProgress - 0.35) * 0.18, 0.02 + sin(uProgress * 4.0) * 0.04);
    return renderSingularity(centered, orbitCenter, 0.95 + uProgress * 0.35, uLightMode);
  }

  if (idx == 2) {
    float horizonY = 0.02;
    vec3 col;
    if (centered.y > horizonY) {
      float sky = fbm(centered * 3.0 + vec2(uTime * 0.02, 0.0));
      float dawnBand = exp(-abs(centered.y - horizonY) * 9.0);
      col = mix(vec3(0.06, 0.058, 0.068), vec3(0.22, 0.225, 0.25), sky * 0.6 + dawnBand * 0.55);
    } else {
      float depth = max(0.02, horizonY - centered.y);
      vec2 iceUv = vec2(centered.x / depth, 1.0 / depth) * 0.35;
      float iceNoise = fbm(iceUv + vec2(0.0, uTime * 0.05));
      float spec = exp(-abs(centered.x) * 3.2) * (0.4 + 0.6 * iceNoise) * exp(-depth * 3.5);
      col = mix(vec3(0.065, 0.065, 0.075), vec3(0.26, 0.27, 0.30), iceNoise * 0.55);
      col += vec3(0.55, 0.57, 0.62) * spec;
    }
    if (uLightMode > 0.5) {
      float luma = dot(col, vec3(0.299, 0.587, 0.114));
      return mix(vec3(0.88, 0.89, 0.92), vec3(0.98, 0.985, 0.992), clamp(luma * 2.2, 0.0, 1.0));
    }
    return col;
  }

  float twilight = fbm(centered * 2.2 - vec2(0.0, uTime * 0.03));
  vec3 col = mix(vec3(0.05, 0.048, 0.058), vec3(0.14, 0.145, 0.17), twilight);
  vec2 grid = fract(centered * 7.0 + vec2(uTime * 0.08, uProgress * 2.0)) - 0.5;
  float crystal = smoothstep(0.06, 0.0, length(grid)) * hash(floor(centered * 7.0));
  col += vec3(0.65, 0.68, 0.74) * crystal * 0.35;
  if (uLightMode > 0.5) {
    float luma = dot(col, vec3(0.299, 0.587, 0.114));
    return mix(vec3(0.89, 0.90, 0.93), vec3(0.975, 0.98, 0.99), clamp(luma * 2.4, 0.0, 1.0));
  }
  return col;
}

vec3 sampleTransition(vec2 uv, vec2 pOffset) {
  vec3 colA = renderScene(uSceneA, uv, pOffset);
  if (uTransitionType == 0 || uTransitionMix <= 0.001) {
    return colA;
  }
  vec3 colB = renderScene(uSceneB, uv, pOffset);

  if (uTransitionType == 1) {
    vec2 centered = (uv - 0.5) * vec2(uResolution.x / max(1.0, uResolution.y), 1.0);
    float r = length(centered);
    float threshold = uTransitionMix * 1.35;
    float mask = smoothstep(threshold, threshold - 0.08, r);
    return mix(colA, colB, mask);
  }

  if (uTransitionType == 2) {
    float diag = uv.x * 0.75 + uv.y * 0.45;
    float threshold = uTransitionMix * 1.28 - 0.04;
    float mask = smoothstep(threshold + 0.05, threshold - 0.05, diag);
    return mix(colA, colB, mask);
  }

  vec2 centered = (uv - 0.5) * vec2(uResolution.x / max(1.0, uResolution.y), 1.0);
  float r = length(centered);
  float burstR = uTransitionMix * 1.4;
  vec2 refractedUv = uv - normalize(centered + 1e-4) * exp(-abs(r - burstR) * 14.0) * 0.035 * (1.0 - uTransitionMix);
  vec3 colARef = renderScene(uSceneA, refractedUv, pOffset);
  float mask = smoothstep(burstR, burstR - 0.09, r);
  return mix(colARef, colB, mask);
}

void main() {
  vec2 pOffset = (uPointer - 0.5) * uParallax;
  // Single-pass scene evaluation (zero 3x chromatic re-evaluation stalls during scroll)
  vec3 col = sampleTransition(vUv, pOffset);

  if (uChromaticTaps >= 2) {
    float edge = length(vUv - 0.5);
    col.r += edge * 0.018;
    col.b -= edge * 0.012;
  }

  float vig = smoothstep(0.98, 0.25, length(vUv - 0.5));
  vec3 vigColor = uLightMode > 0.5 ? vec3(0.89, 0.90, 0.93) : vec3(0.055, 0.051, 0.059);
  col = mix(vigColor, col, 0.70 + 0.30 * vig);

  if (uGrainEnabled > 0.5 && uReducedContrast < 0.5) {
    float g = (hash(vUv * uResolution + fract(uTime) * 100.0) - 0.5) * 0.02;
    col += g;
  }

  fragColor = vec4(clamp(col, 0.0, 1.0), 1.0);
}
`;

// Full-screen animated transaction-network constellation (lines + glowing nodes)
export const NETWORK_EDGE_VERT = `#version 300 es
precision highp float;
layout(location = 0) in vec2 aPos;
layout(location = 1) in float aEdgeAlpha;

out float vAlpha;

void main() {
  vAlpha = aEdgeAlpha;
  gl_Position = vec4(aPos, 0.0, 1.0);
}
`;

export const NETWORK_EDGE_FRAG = `#version 300 es
precision highp float;
in float vAlpha;
uniform float uLightMode;
out vec4 fragColor;
void main() {
  vec3 col = uLightMode > 0.5 ? vec3(0.14, 0.15, 0.20) : vec3(0.84, 0.86, 0.90);
  fragColor = vec4(col, vAlpha);
}
`;

export const NETWORK_NODE_VERT = `#version 300 es
precision highp float;
layout(location = 0) in vec2 aNodePos;
uniform float uDpr;
void main() {
  gl_PointSize = 4.2 * uDpr;
  gl_Position = vec4(aNodePos, 0.0, 1.0);
}
`;

export const NETWORK_NODE_FRAG = `#version 300 es
precision highp float;
uniform float uLightMode;
out vec4 fragColor;
void main() {
  float d = length(gl_PointCoord - 0.5);
  if (d > 0.5) discard;
  float soft = smoothstep(0.5, 0.05, d);
  vec3 col = uLightMode > 0.5 ? vec3(0.12, 0.13, 0.18) : vec3(0.92, 0.93, 0.96);
  fragColor = vec4(col, soft * 0.65);
}
`;

// GPU-driven instanced silver flow particles
export const FLOW_PARTICLE_VERT = `#version 300 es
precision highp float;

layout(location = 0) in vec4 aParticle;

uniform sampler2D uPathTex;
uniform float uTime;
uniform float uProgress;
uniform float uAspect;
uniform float uDpr;

out float vAlpha;

void main() {
  float t = fract(aParticle.x + uTime * 0.032 * aParticle.y + uProgress * 0.55);
  vec4 pathSample = texture(uPathTex, vec2(t, 0.5));

  float angle = t * 6.2831853 + aParticle.x * 6.2831853;
  vec2 swirl = vec2(cos(angle), sin(angle) * 0.45) * aParticle.z;
  vec3 worldCenter = (pathSample.xyz - 0.5) * 2.3 + vec3(swirl, (aParticle.x - 0.5) * 0.65);

  float depth = 2.4 - worldCenter.z;
  vec2 ndc = worldCenter.xy / max(0.6, depth);
  ndc.x /= max(0.5, uAspect);

  vAlpha = clamp(1.0 - (depth - 1.2) * 0.38, 0.12, 0.72);
  gl_PointSize = clamp((3.2 * aParticle.w * uDpr) / max(0.7, depth), 1.5, 8.0);
  gl_Position = vec4(ndc, clamp(worldCenter.z * 0.1, -0.9, 0.9), 1.0);
}
`;

export const FLOW_PARTICLE_FRAG = `#version 300 es
precision highp float;
in float vAlpha;
uniform float uLightMode;
out vec4 fragColor;
void main() {
  float d = length(gl_PointCoord - 0.5);
  if (d > 0.5) discard;
  float soft = smoothstep(0.5, 0.05, d);
  vec3 tint = uLightMode > 0.5 ? vec3(0.16, 0.17, 0.21) : vec3(0.86, 0.87, 0.90);
  fragColor = vec4(tint, soft * vAlpha * 0.60);
}
`;
