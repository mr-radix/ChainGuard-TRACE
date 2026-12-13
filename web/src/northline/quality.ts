export type QualityTier = "high" | "balanced" | "low" | "simple";
export type QualityPreference = "auto" | QualityTier;

export interface TierConfig {
  tier: QualityTier;
  dprCap: number;
  renderScale: number;
  birdCount: number;
  particleCount: number;
  fluidSize: number;
  chromaticTaps: 0 | 1 | 2 | 3;
  grainEnabled: boolean;
  pointerParallax: boolean;
  fullTransitions: boolean;
}

export const TIER_CONFIGS: Record<QualityTier, TierConfig> = {
  high: {
    tier: "high",
    dprCap: 1.5,
    renderScale: 0.85,
    birdCount: 2000,
    particleCount: 260,
    fluidSize: 256,
    chromaticTaps: 3,
    grainEnabled: true,
    pointerParallax: true,
    fullTransitions: true,
  },
  balanced: {
    tier: "balanced",
    dprCap: 1.25,
    renderScale: 0.75,
    birdCount: 1200,
    particleCount: 220,
    fluidSize: 128,
    chromaticTaps: 2,
    grainEnabled: true,
    pointerParallax: true,
    fullTransitions: true,
  },
  low: {
    tier: "low",
    dprCap: 1.0,
    renderScale: 0.65,
    birdCount: 600,
    particleCount: 100,
    fluidSize: 0,
    chromaticTaps: 1,
    grainEnabled: false,
    pointerParallax: false,
    fullTransitions: false,
  },
  simple: {
    tier: "simple",
    dprCap: 1.0,
    renderScale: 1.0,
    birdCount: 0,
    particleCount: 0,
    fluidSize: 0,
    chromaticTaps: 0,
    grainEnabled: false,
    pointerParallax: false,
    fullTransitions: false,
  },
};

export interface CapabilityHints {
  hasWebGL2: boolean;
  prefersReducedMotion: boolean;
  saveData: boolean;
  isTouchPointer: boolean;
  deviceMemoryGb?: number;
  hardwareConcurrency?: number;
  maxTextureSize?: number;
  rendererString?: string;
}

export function selectQualityTier(hints: CapabilityHints): QualityTier {
  if (hints.prefersReducedMotion || hints.saveData || !hints.hasWebGL2) {
    return "simple";
  }

  const mem = hints.deviceMemoryGb ?? 8;
  const cores = hints.hardwareConcurrency ?? 8;
  const maxTex = hints.maxTextureSize ?? 4096;
  const renderer = (hints.rendererString ?? "").toLowerCase();

  const isSoftware =
    renderer.includes("swiftshader") ||
    renderer.includes("llvmpipe") ||
    renderer.includes("software");

  if (isSoftware || mem <= 2 || cores <= 2 || maxTex < 2048) {
    return "low";
  }

  const isIntegratedOrMobile =
    hints.isTouchPointer ||
    mem <= 4 ||
    cores <= 4 ||
    renderer.includes("intel") ||
    renderer.includes("mali") ||
    renderer.includes("adreno") ||
    renderer.includes("apple gpu");

  if (isIntegratedOrMobile) {
    return "balanced";
  }

  return "high";
}

export function detectCapabilities(): CapabilityHints {
  if (typeof window === "undefined") {
    return {
      hasWebGL2: false,
      prefersReducedMotion: true,
      saveData: false,
      isTouchPointer: false,
    };
  }

  const prefersReducedMotion =
    window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches ?? false;
  const isTouchPointer =
    window.matchMedia?.("(pointer: coarse)")?.matches ?? false;
  const nav = navigator as Navigator & {
    deviceMemory?: number;
    connection?: { saveData?: boolean };
  };
  const saveData = nav.connection?.saveData ?? false;

  let hasWebGL2 = false;
  let maxTextureSize: number | undefined;
  let rendererString: string | undefined;

  if (!prefersReducedMotion && !saveData) {
    try {
      const probe = document.createElement("canvas");
      const gl = probe.getContext("webgl2", {
        powerPreference: "high-performance",
        failIfMajorPerformanceCaveat: false,
      });
      if (gl) {
        hasWebGL2 = true;
        maxTextureSize = gl.getParameter(gl.MAX_TEXTURE_SIZE) as number;
        const dbg = gl.getExtension("WEBGL_debug_renderer_info");
        if (dbg) {
          rendererString = String(gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) ?? "");
        }
        gl.getExtension("WEBGL_lose_context")?.loseContext();
      }
    } catch {
      hasWebGL2 = false;
    }
  }

  return {
    hasWebGL2,
    prefersReducedMotion,
    saveData,
    isTouchPointer,
    deviceMemoryGb: nav.deviceMemory,
    hardwareConcurrency: nav.hardwareConcurrency,
    maxTextureSize,
    rendererString,
  };
}

/**
 * One-way adaptive downscaler: tracks frame times over a 60-frame window
 * and steps down if p95 exceeds budget, never upgrading back in-session.
 */
export class AdaptiveQualityController {
  private samples: number[] = [];
  private readonly windowSize = 60;
  private cooldown = 0;

  recordFrame(dtMs: number, currentTier: QualityTier): QualityTier | null {
    if (currentTier === "simple" || currentTier === "low") return null;
    if (this.cooldown > 0) {
      this.cooldown -= 1;
      return null;
    }

    this.samples.push(dtMs);
    if (this.samples.length < this.windowSize) return null;

    const sorted = [...this.samples].sort((a, b) => a - b);
    const p95 = sorted[Math.floor(sorted.length * 0.95)];
    this.samples.length = 0;

    const budgetMs = currentTier === "high" ? 22 : 28;
    if (p95 > budgetMs) {
      this.cooldown = 90;
      return currentTier === "high" ? "balanced" : "low";
    }
    return null;
  }
}
