import assert from "node:assert/strict";
import fs from "node:fs";
import test from "node:test";
import { AdaptiveQualityController, selectQualityTier } from "../src/northline/quality.ts";
import { mapScrollToScene, SCENE_ANCHOR_PROGRESS } from "../src/northline/scrollMap.ts";

test("selectQualityTier enforces simple on reduced motion, saveData, or missing WebGL2", () => {
  assert.equal(
    selectQualityTier({ hasWebGL2: true, prefersReducedMotion: true, saveData: false, isTouchPointer: false }),
    "simple",
  );
  assert.equal(
    selectQualityTier({ hasWebGL2: true, prefersReducedMotion: false, saveData: true, isTouchPointer: false }),
    "simple",
  );
  assert.equal(
    selectQualityTier({ hasWebGL2: false, prefersReducedMotion: false, saveData: false, isTouchPointer: false }),
    "simple",
  );
});

test("selectQualityTier selects low, balanced, and high appropriately", () => {
  assert.equal(
    selectQualityTier({
      hasWebGL2: true,
      prefersReducedMotion: false,
      saveData: false,
      isTouchPointer: false,
      rendererString: "SwiftShader",
    }),
    "low",
  );
  assert.equal(
    selectQualityTier({
      hasWebGL2: true,
      prefersReducedMotion: false,
      saveData: false,
      isTouchPointer: true,
      deviceMemoryGb: 8,
      hardwareConcurrency: 8,
    }),
    "balanced",
  );
  assert.equal(
    selectQualityTier({
      hasWebGL2: true,
      prefersReducedMotion: false,
      saveData: false,
      isTouchPointer: false,
      deviceMemoryGb: 16,
      hardwareConcurrency: 12,
      rendererString: "NVIDIA GeForce RTX 2050",
    }),
    "high",
  );
});

test("AdaptiveQualityController steps down once on sustained slow p95 and never upgrades", () => {
  const ctrl = new AdaptiveQualityController();
  let downgraded: string | null = null;
  for (let i = 0; i < 60; i++) {
    const res = ctrl.recordFrame(30, "high");
    if (res) downgraded = res;
  }
  assert.equal(downgraded, "balanced");

  // Cooldown prevents immediate thrashing
  for (let i = 0; i < 60; i++) {
    assert.equal(ctrl.recordFrame(10, "balanced"), null);
  }
});

test("mapScrollToScene maps all 4 scenes and 3 transitions deterministically", () => {
  const s1 = mapScrollToScene(0.0);
  assert.equal(s1.activeScene, 0);
  assert.equal(s1.transitionType, "none");

  const t12 = mapScrollToScene(0.26);
  assert.equal(t12.activeScene, 0);
  assert.equal(t12.nextScene, 1);
  assert.equal(t12.transitionType, "circle");
  assert.ok(t12.transitionMix > 0 && t12.transitionMix < 1);

  const s2 = mapScrollToScene(SCENE_ANCHOR_PROGRESS["scene-principles"]);
  assert.equal(s2.activeScene, 1);

  const t23 = mapScrollToScene(0.52);
  assert.equal(t23.transitionType, "wipe");

  const s3 = mapScrollToScene(SCENE_ANCHOR_PROGRESS["scene-shift"]);
  assert.equal(s3.activeScene, 2);

  const t34 = mapScrollToScene(0.78);
  assert.equal(t34.transitionType, "burst");

  const s4 = mapScrollToScene(SCENE_ANCHOR_PROGRESS["scene-tools"]);
  assert.equal(s4.activeScene, 3);
});

test("scroll performance & GPU anti-hang guards", () => {
  const css = fs.readFileSync(new URL("../src/styles/global.css", import.meta.url), "utf8");
  assert.equal(css.includes("backdrop-filter"), false, "backdrop-filter over WebGL canvas causes scroll jank");

  const shaders = fs.readFileSync(new URL("../src/northline/shaders.ts", import.meta.url), "utf8");
  const compStart = shaders.indexOf("export const COMPOSITE_FRAG");
  const compEnd = shaders.indexOf("`;", compStart);
  const compBlock = shaders.slice(compStart, compEnd);
  const compMain = compBlock.slice(compBlock.indexOf("void main()"));
  const calls = compMain.match(/sampleTransition\(/g) ?? [];
  assert.ok(calls.length === 1, `Expected single-pass sampleTransition in COMPOSITE_FRAG main(), found ${calls.length}`);

  const t0 = performance.now();
  for (let i = 0; i <= 10000; i++) {
    mapScrollToScene(i / 10000);
  }
  const dt = performance.now() - t0;
  assert.ok(dt < 25, `10,000 scroll steps took ${dt.toFixed(2)}ms (expected < 25ms)`);
});
