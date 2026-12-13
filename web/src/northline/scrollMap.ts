export type SceneIndex = 0 | 1 | 2 | 3;

export interface ScrollState {
  progress: number; // 0..1
  activeScene: SceneIndex;
  nextScene: SceneIndex;
  transitionType: "none" | "circle" | "wipe" | "burst";
  transitionMix: number; // 0..1
  cameraZ: number;
  cameraTilt: number;
  flockSpeed: number;
}

export function clamp01(v: number): number {
  return v < 0 ? 0 : v > 1 ? 1 : v;
}

export function smoothstep(edge0: number, edge1: number, x: number): number {
  const t = clamp01((x - edge0) / (edge1 - edge0));
  return t * t * (3 - 2 * t);
}

/**
 * Maps normalized scroll progress (0..1 across 2600vh) to active scenes,
 * shader transitions, and deterministic camera markers.
 */
export function mapScrollToScene(rawProgress: number): ScrollState {
  const p = clamp01(rawProgress);

  // Scene 1: 0.00 - 0.22
  // Transition 1->2 (circle reveal): 0.22 - 0.30
  // Scene 2: 0.30 - 0.48
  // Transition 2->3 (tilted wipe): 0.48 - 0.56
  // Scene 3: 0.56 - 0.74
  // Transition 3->4 (magnifier lens burst): 0.74 - 0.82
  // Scene 4: 0.82 - 1.00

  let activeScene: SceneIndex = 0;
  let nextScene: SceneIndex = 0;
  let transitionType: ScrollState["transitionType"] = "none";
  let transitionMix = 0;

  if (p < 0.22) {
    activeScene = 0;
    nextScene = 0;
  } else if (p < 0.30) {
    activeScene = 0;
    nextScene = 1;
    transitionType = "circle";
    transitionMix = smoothstep(0.22, 0.30, p);
  } else if (p < 0.48) {
    activeScene = 1;
    nextScene = 1;
  } else if (p < 0.56) {
    activeScene = 1;
    nextScene = 2;
    transitionType = "wipe";
    transitionMix = smoothstep(0.48, 0.56, p);
  } else if (p < 0.74) {
    activeScene = 2;
    nextScene = 2;
  } else if (p < 0.82) {
    activeScene = 2;
    nextScene = 3;
    transitionType = "burst";
    transitionMix = smoothstep(0.74, 0.82, p);
  } else {
    activeScene = 3;
    nextScene = 3;
  }

  return {
    progress: p,
    activeScene,
    nextScene,
    transitionType,
    transitionMix,
    cameraZ: 4.5 - p * 2.2,
    cameraTilt: Math.sin(p * Math.PI * 2.0) * 0.08,
    flockSpeed: 0.6 + p * 0.9,
  };
}

export const SCENE_ANCHOR_PROGRESS: Record<string, number> = {
  "scene-overview": 0.0,
  "scene-principles": 0.36,
  "scene-shift": 0.63,
  "scene-tools": 0.88,
};
