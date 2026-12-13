import { useEffect, useRef } from "react";
import { AdaptiveQualityController, TIER_CONFIGS, type QualityTier } from "./quality";
import { mapScrollToScene } from "./scrollMap";
import {
  COMPOSITE_FRAG,
  FLOW_PARTICLE_FRAG,
  FLOW_PARTICLE_VERT,
  FULLSCREEN_VERT,
  NETWORK_EDGE_FRAG,
  NETWORK_EDGE_VERT,
  NETWORK_NODE_FRAG,
  NETWORK_NODE_VERT,
} from "./shaders";

interface Props {
  tier: QualityTier;
  lightMode: boolean;
  progressRef: React.MutableRefObject<number>;
  onAdaptiveDowngrade: (nextTier: QualityTier) => void;
  onContextLostFallback: (reason: string) => void;
}

function compileShader(gl: WebGL2RenderingContext, type: number, src: string): WebGLShader {
  const shader = gl.createShader(type);
  if (!shader) throw new Error("Failed to allocate WebGLShader");
  gl.shaderSource(shader, src);
  gl.compileShader(shader);
  if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
    const log = gl.getShaderInfoLog(shader) ?? "Unknown shader error";
    gl.deleteShader(shader);
    throw new Error(log);
  }
  return shader;
}

function linkProgram(gl: WebGL2RenderingContext, vertSrc: string, fragSrc: string): WebGLProgram {
  const vs = compileShader(gl, gl.VERTEX_SHADER, vertSrc);
  const fs = compileShader(gl, gl.FRAGMENT_SHADER, fragSrc);
  const prog = gl.createProgram();
  if (!prog) throw new Error("Failed to allocate WebGLProgram");
  gl.attachShader(prog, vs);
  gl.attachShader(prog, fs);
  gl.linkProgram(prog);
  gl.deleteShader(vs);
  gl.deleteShader(fs);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) {
    const log = gl.getProgramInfoLog(prog) ?? "Unknown link error";
    gl.deleteProgram(prog);
    throw new Error(log);
  }
  return prog;
}

export default function NorthlineCanvas({
  tier,
  lightMode,
  progressRef,
  onAdaptiveDowngrade,
  onContextLostFallback,
}: Props) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const tierRef = useRef<QualityTier>(tier);
  const lightRef = useRef<boolean>(lightMode);
  tierRef.current = tier;
  lightRef.current = lightMode;

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || tier === "simple") return;

    const gl = canvas.getContext("webgl2", {
      alpha: false,
      antialias: false,
      depth: false,
      powerPreference: "high-performance",
    });

    if (!gl) {
      onContextLostFallback("WebGL2 context unavailable; switched to Simple view.");
      return;
    }

    let disposed = false;
    let rafId = 0;
    let isVisible = true;
    let isHidden = document.hidden;
    let contextLost = false;

    let bgProg: WebGLProgram;
    let particleProg: WebGLProgram;
    let netEdgeProg: WebGLProgram;
    let netNodeProg: WebGLProgram;
    try {
      bgProg = linkProgram(gl, FULLSCREEN_VERT, COMPOSITE_FRAG);
      particleProg = linkProgram(gl, FLOW_PARTICLE_VERT, FLOW_PARTICLE_FRAG);
      netEdgeProg = linkProgram(gl, NETWORK_EDGE_VERT, NETWORK_EDGE_FRAG);
      netNodeProg = linkProgram(gl, NETWORK_NODE_VERT, NETWORK_NODE_FRAG);
    } catch {
      onContextLostFallback("Shader compilation failed; switched to Simple view.");
      return;
    }

    const bgVao = gl.createVertexArray();

    // GPU-driven soft silver flow particles
    const maxParticles = TIER_CONFIGS.high.particleCount;
    const particleData = new Float32Array(maxParticles * 4);
    for (let i = 0; i < maxParticles; i++) {
      const s1 = ((i * 2654435761) >>> 0) / 4294967295;
      const s2 = (((i + 17) * 2246822519) >>> 0) / 4294967295;
      const s3 = (((i + 53) * 3266489917) >>> 0) / 4294967295;
      particleData[i * 4 + 0] = s1;
      particleData[i * 4 + 1] = 0.55 + s2 * 0.75;
      particleData[i * 4 + 2] = 0.18 + s3 * 0.85;
      particleData[i * 4 + 3] = 0.7 + s2 * 0.9;
    }

    const particleVao = gl.createVertexArray();
    gl.bindVertexArray(particleVao);
    const particleVbo = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, particleVbo);
    gl.bufferData(gl.ARRAY_BUFFER, particleData, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 4, gl.FLOAT, false, 0, 0);
    gl.bindVertexArray(null);

    // Full-screen animated transaction-network constellation (64 nodes across [-1.08, 1.08] x [-1.05, 1.05])
    const nodeCount = 64;
    const nodeSeeds = new Float32Array(nodeCount * 4); // baseX, baseY, freqX, freqY
    const nodePositions = new Float32Array(nodeCount * 2);
    for (let i = 0; i < nodeCount; i++) {
      // Stratified 8x8 jittered grid so the entire screen is covered evenly
      const gx = (i % 8) / 7.0;
      const gy = Math.floor(i / 8) / 7.0;
      const jx = (((i * 2654435761) >>> 0) / 4294967295 - 0.5) * 0.22;
      const jy = ((((i + 31) * 2246822519) >>> 0) / 4294967295 - 0.5) * 0.22;
      nodeSeeds[i * 4 + 0] = (gx * 2.16 - 1.08) + jx;
      nodeSeeds[i * 4 + 1] = (gy * 2.10 - 1.05) + jy;
      nodeSeeds[i * 4 + 2] = 0.25 + ((i * 7) % 5) * 0.09;
      nodeSeeds[i * 4 + 3] = 0.22 + ((i * 11) % 5) * 0.10;
    }

    const maxEdgeVerts = 256 * 2;
    const edgeBufferData = new Float32Array(maxEdgeVerts * 3); // x, y, alpha

    const netEdgeVao = gl.createVertexArray();
    gl.bindVertexArray(netEdgeVao);
    const netEdgeVbo = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, netEdgeVbo);
    gl.bufferData(gl.ARRAY_BUFFER, edgeBufferData.byteLength, gl.DYNAMIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 12, 0);
    gl.enableVertexAttribArray(1);
    gl.vertexAttribPointer(1, 1, gl.FLOAT, false, 12, 8);
    gl.bindVertexArray(null);

    const netNodeVao = gl.createVertexArray();
    gl.bindVertexArray(netNodeVao);
    const netNodeVbo = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, netNodeVbo);
    gl.bufferData(gl.ARRAY_BUFFER, nodePositions.byteLength, gl.DYNAMIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    gl.bindVertexArray(null);

    // 1D DataTexture (128x1 RGBA8) encoding the figure-eight flow path
    const pathLen = 128;
    const pathPixels = new Uint8Array(pathLen * 4);
    for (let i = 0; i < pathLen; i++) {
      const a = (i / pathLen) * Math.PI * 2;
      const x = Math.sin(a) * 0.42 + 0.5;
      const y = Math.sin(a * 2) * 0.18 + 0.5;
      const z = Math.cos(a) * 0.35 + 0.5;
      pathPixels[i * 4 + 0] = Math.round(x * 255);
      pathPixels[i * 4 + 1] = Math.round(y * 255);
      pathPixels[i * 4 + 2] = Math.round(z * 255);
      pathPixels[i * 4 + 3] = 255;
    }
    const pathTex = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, pathTex);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, pathLen, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, pathPixels);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);

    const uBg = {
      time: gl.getUniformLocation(bgProg, "uTime"),
      progress: gl.getUniformLocation(bgProg, "uProgress"),
      sceneA: gl.getUniformLocation(bgProg, "uSceneA"),
      sceneB: gl.getUniformLocation(bgProg, "uSceneB"),
      transitionType: gl.getUniformLocation(bgProg, "uTransitionType"),
      transitionMix: gl.getUniformLocation(bgProg, "uTransitionMix"),
      resolution: gl.getUniformLocation(bgProg, "uResolution"),
      pointer: gl.getUniformLocation(bgProg, "uPointer"),
      parallax: gl.getUniformLocation(bgProg, "uParallax"),
      chromaticTaps: gl.getUniformLocation(bgProg, "uChromaticTaps"),
      grainEnabled: gl.getUniformLocation(bgProg, "uGrainEnabled"),
      reducedContrast: gl.getUniformLocation(bgProg, "uReducedContrast"),
      lightMode: gl.getUniformLocation(bgProg, "uLightMode"),
    };
    const uPart = {
      pathTex: gl.getUniformLocation(particleProg, "uPathTex"),
      time: gl.getUniformLocation(particleProg, "uTime"),
      progress: gl.getUniformLocation(particleProg, "uProgress"),
      aspect: gl.getUniformLocation(particleProg, "uAspect"),
      dpr: gl.getUniformLocation(particleProg, "uDpr"),
      lightMode: gl.getUniformLocation(particleProg, "uLightMode"),
    };
    const uNetEdge = {
      lightMode: gl.getUniformLocation(netEdgeProg, "uLightMode"),
    };
    const uNetNode = {
      dpr: gl.getUniformLocation(netNodeProg, "uDpr"),
      lightMode: gl.getUniformLocation(netNodeProg, "uLightMode"),
    };

    const pointer = { x: 0.5, y: 0.5 };
    const prefersHighContrast = window.matchMedia?.("(prefers-contrast: more)")?.matches ?? false;
    const adaptive = new AdaptiveQualityController();

    let width = 1;
    let height = 1;
    let currentDpr = 1;

    const resize = () => {
      const cfg = TIER_CONFIGS[tierRef.current];
      currentDpr = Math.min(window.devicePixelRatio || 1, cfg.dprCap);
      const rect = canvas.getBoundingClientRect();
      width = Math.max(1, Math.floor(rect.width * currentDpr * cfg.renderScale));
      height = Math.max(1, Math.floor(rect.height * currentDpr * cfg.renderScale));
      if (canvas.width !== width || canvas.height !== height) {
        canvas.width = width;
        canvas.height = height;
      }
      gl.viewport(0, 0, width, height);
    };
    resize();

    const onPointerMove = (e: PointerEvent) => {
      pointer.x = e.clientX / Math.max(1, window.innerWidth);
      pointer.y = 1.0 - e.clientY / Math.max(1, window.innerHeight);
    };

    const onVisibility = () => {
      isHidden = document.hidden;
      if (!isHidden && isVisible && !contextLost && !rafId) {
        lastTs = performance.now();
        rafId = requestAnimationFrame(render);
      }
    };

    const io = new IntersectionObserver(
      (entries) => {
        isVisible = entries[0]?.isIntersecting ?? true;
        if (isVisible && !isHidden && !contextLost && !rafId) {
          lastTs = performance.now();
          rafId = requestAnimationFrame(render);
        }
      },
      { threshold: 0.01 },
    );
    io.observe(canvas);

    let restoreTimer: number | undefined;
    const onContextLost = (e: Event) => {
      e.preventDefault();
      contextLost = true;
      if (rafId) {
        cancelAnimationFrame(rafId);
        rafId = 0;
      }
      restoreTimer = window.setTimeout(() => {
        if (contextLost && !disposed) {
          onContextLostFallback("WebGL context lost; switched to Simple view.");
        }
      }, 2500);
    };

    const onContextRestored = () => {
      contextLost = false;
      if (restoreTimer) clearTimeout(restoreTimer);
      if (!isHidden && isVisible && !disposed) {
        lastTs = performance.now();
        rafId = requestAnimationFrame(render);
      }
    };

    window.addEventListener("resize", resize);
    window.visualViewport?.addEventListener("resize", resize);
    window.addEventListener("pointermove", onPointerMove, { passive: true });
    document.addEventListener("visibilitychange", onVisibility);
    canvas.addEventListener("webglcontextlost", onContextLost);
    canvas.addEventListener("webglcontextrestored", onContextRestored);

    let lastTs = performance.now();
    let elapsed = 0;

    const render = (now: number) => {
      rafId = 0;
      if (disposed || isHidden || !isVisible || contextLost || tierRef.current === "simple") {
        return;
      }

      const dt = now - lastTs;
      if (dt < 15.5) {
        rafId = requestAnimationFrame(render);
        return;
      }
      lastTs = now;
      elapsed += Math.min(dt, 50) * 0.001;

      const cfg = TIER_CONFIGS[tierRef.current];
      const nextDowngrade = adaptive.recordFrame(dt, tierRef.current);
      if (nextDowngrade) {
        onAdaptiveDowngrade(nextDowngrade);
      }

      const scrollState = mapScrollToScene(progressRef.current);
      const tType =
        scrollState.transitionType === "none"
          ? 0
          : scrollState.transitionType === "circle"
            ? 1
            : scrollState.transitionType === "wipe"
              ? (!cfg.fullTransitions ? 1 : 2)
              : (!cfg.fullTransitions ? 1 : 3);
      const isLight = lightRef.current ? 1.0 : 0.0;
      const aspect = width / Math.max(1, height);

      gl.useProgram(bgProg);
      gl.uniform1f(uBg.time, elapsed);
      gl.uniform1f(uBg.progress, scrollState.progress);
      gl.uniform1i(uBg.sceneA, scrollState.activeScene);
      gl.uniform1i(uBg.sceneB, scrollState.nextScene);
      gl.uniform1i(uBg.transitionType, tType);
      gl.uniform1f(uBg.transitionMix, scrollState.transitionMix);
      gl.uniform2f(uBg.resolution, width, height);
      gl.uniform2f(uBg.pointer, pointer.x, pointer.y);
      gl.uniform1f(uBg.parallax, cfg.pointerParallax ? 1.0 : 0.0);
      gl.uniform1i(uBg.chromaticTaps, cfg.chromaticTaps);
      gl.uniform1f(uBg.grainEnabled, cfg.grainEnabled ? 1.0 : 0.0);
      gl.uniform1f(uBg.reducedContrast, prefersHighContrast ? 1.0 : 0.0);
      gl.uniform1f(uBg.lightMode, isLight);

      gl.bindVertexArray(bgVao);
      gl.drawArrays(gl.TRIANGLES, 0, 3);

      gl.enable(gl.BLEND);
      gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);

      // Update full-screen transaction-network nodes & edges (tier-scaled, zero allocations)
      const activeNodes = tierRef.current === "low" ? 32 : tierRef.current === "balanced" ? 48 : nodeCount;
      const px = cfg.pointerParallax ? (pointer.x - 0.5) * 0.06 : 0;
      const py = cfg.pointerParallax ? (pointer.y - 0.5) * 0.06 : 0;
      for (let i = 0; i < activeNodes; i++) {
        const bx = nodeSeeds[i * 4 + 0];
        const by = nodeSeeds[i * 4 + 1];
        const fx = nodeSeeds[i * 4 + 2];
        const fy = nodeSeeds[i * 4 + 3];
        nodePositions[i * 2 + 0] = bx + Math.sin(elapsed * fx + i + scrollState.progress * 3.0) * 0.09 + px;
        nodePositions[i * 2 + 1] = by + Math.cos(elapsed * fy + i * 1.3 + scrollState.progress * 2.2) * 0.09 + py;
      }

      let vertCount = 0;
      const maxDistSq = 0.20;
      for (let i = 0; i < activeNodes && vertCount + 2 <= maxEdgeVerts; i++) {
        const ax = nodePositions[i * 2 + 0];
        const ay = nodePositions[i * 2 + 1];
        for (let j = i + 1; j < activeNodes && vertCount + 2 <= maxEdgeVerts; j++) {
          const bx = nodePositions[j * 2 + 0];
          const by = nodePositions[j * 2 + 1];
          const dx = (ax - bx) * aspect;
          const dy = ay - by;
          const d2 = dx * dx + dy * dy;
          if (d2 < maxDistSq) {
            const alpha = (1.0 - d2 / maxDistSq) * 0.34;
            const o = vertCount * 3;
            edgeBufferData[o + 0] = ax;
            edgeBufferData[o + 1] = ay;
            edgeBufferData[o + 2] = alpha;
            edgeBufferData[o + 3] = bx;
            edgeBufferData[o + 4] = by;
            edgeBufferData[o + 5] = alpha;
            vertCount += 2;
          }
        }
      }

      if (vertCount > 0) {
        gl.useProgram(netEdgeProg);
        gl.uniform1f(uNetEdge.lightMode, isLight);
        gl.bindVertexArray(netEdgeVao);
        gl.bindBuffer(gl.ARRAY_BUFFER, netEdgeVbo);
        gl.bufferSubData(gl.ARRAY_BUFFER, 0, edgeBufferData.subarray(0, vertCount * 3));
        gl.drawArrays(gl.LINES, 0, vertCount);
      }

      gl.useProgram(netNodeProg);
      gl.uniform1f(uNetNode.dpr, currentDpr);
      gl.uniform1f(uNetNode.lightMode, isLight);
      gl.bindVertexArray(netNodeVao);
      gl.bindBuffer(gl.ARRAY_BUFFER, netNodeVbo);
      gl.bufferSubData(gl.ARRAY_BUFFER, 0, nodePositions.subarray(0, activeNodes * 2));
      gl.drawArrays(gl.POINTS, 0, activeNodes);

      if (cfg.particleCount > 0) {
        gl.useProgram(particleProg);
        gl.activeTexture(gl.TEXTURE0);
        gl.bindTexture(gl.TEXTURE_2D, pathTex);
        gl.uniform1i(uPart.pathTex, 0);
        gl.uniform1f(uPart.time, elapsed);
        gl.uniform1f(uPart.progress, scrollState.progress);
        gl.uniform1f(uPart.aspect, aspect);
        gl.uniform1f(uPart.dpr, currentDpr);
        gl.uniform1f(uPart.lightMode, isLight);

        gl.bindVertexArray(particleVao);
        gl.drawArrays(gl.POINTS, 0, cfg.particleCount);
      }

      gl.disable(gl.BLEND);
      rafId = requestAnimationFrame(render);
    };

    rafId = requestAnimationFrame(render);

    return () => {
      disposed = true;
      if (rafId) cancelAnimationFrame(rafId);
      if (restoreTimer) clearTimeout(restoreTimer);
      io.disconnect();
      window.removeEventListener("resize", resize);
      window.visualViewport?.removeEventListener("resize", resize);
      window.removeEventListener("pointermove", onPointerMove);
      document.removeEventListener("visibilitychange", onVisibility);
      canvas.removeEventListener("webglcontextlost", onContextLost);
      canvas.removeEventListener("webglcontextrestored", onContextRestored);

      gl.deleteBuffer(particleVbo);
      gl.deleteBuffer(netEdgeVbo);
      gl.deleteBuffer(netNodeVbo);
      gl.deleteTexture(pathTex);
      gl.deleteVertexArray(bgVao);
      gl.deleteVertexArray(particleVao);
      gl.deleteVertexArray(netEdgeVao);
      gl.deleteVertexArray(netNodeVao);
      gl.deleteProgram(bgProg);
      gl.deleteProgram(particleProg);
      gl.deleteProgram(netEdgeProg);
      gl.deleteProgram(netNodeProg);
    };
  }, [tier, progressRef, onAdaptiveDowngrade, onContextLostFallback]);

  return (
    <canvas
      ref={canvasRef}
      className="nl-webgl-canvas"
      data-testid="northline-canvas"
      aria-hidden="true"
    />
  );
}
