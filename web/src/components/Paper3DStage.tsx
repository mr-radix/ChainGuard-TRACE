import { useEffect, useRef } from "react";

interface Paper3DStageProps {
  stage: number; // 0..9
  isPlaying: boolean;
}

interface Vec3 {
  x: number;
  y: number;
  z: number;
}

interface Projected {
  x: number;
  y: number;
  z: number;
  scale: number;
}

const AMBIENT_PARTICLES: Vec3[] = Array.from({ length: 34 }, (_, i) => ({
  x: Math.sin(i * 1.93) * 210,
  y: -90 + ((i * 37) % 160),
  z: Math.cos(i * 2.47) * 165,
}));

function project(
  p: Vec3,
  yaw: number,
  pitch: number,
  cx: number,
  cy: number,
  fov: number,
): Projected {
  const cosY = Math.cos(yaw);
  const sinY = Math.sin(yaw);
  const x1 = p.x * cosY - p.z * sinY;
  const z1 = p.x * sinY + p.z * cosY;

  const cosP = Math.cos(pitch);
  const sinP = Math.sin(pitch);
  const y2 = p.y * cosP - z1 * sinP;
  const z2 = p.y * sinP + z1 * cosP;

  const dist = fov + z2;
  const scale = dist > 40 ? fov / dist : 0.01;
  return {
    x: cx + x1 * scale,
    y: cy + y2 * scale,
    z: z2,
    scale,
  };
}

export function Paper3DStage({ stage, isPlaying }: Paper3DStageProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const cameraRef = useRef({
    yaw: -0.45,
    pitch: 0.34,
    dragging: false,
    lastX: 0,
    lastY: 0,
  });
  const stageRef = useRef(stage);
  const playingRef = useRef(isPlaying);
  const enterRef = useRef(0);

  useEffect(() => {
    stageRef.current = stage;
    enterRef.current = 0;
  }, [stage]);

  useEffect(() => {
    playingRef.current = isPlaying;
  }, [isPlaying]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    let rafId = 0;
    let t = 0;
    const reducedMotion =
      typeof window !== "undefined" &&
      window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

    const resize = () => {
      const rect = canvas.getBoundingClientRect();
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.max(1, Math.floor(rect.width * dpr));
      canvas.height = Math.max(1, Math.floor(rect.height * dpr));
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    };
    resize();
    window.addEventListener("resize", resize);

    const drawLine3D = (
      a: Vec3,
      b: Vec3,
      yaw: number,
      pitch: number,
      cx: number,
      cy: number,
      fov: number,
      color: string,
      width = 1,
      dash: number[] = [],
      glowColor?: string,
    ) => {
      const pa = project(a, yaw, pitch, cx, cy, fov);
      const pb = project(b, yaw, pitch, cx, cy, fov);
      ctx.save();
      ctx.strokeStyle = color;
      ctx.lineWidth = width;
      if (glowColor) {
        ctx.shadowColor = glowColor;
        ctx.shadowBlur = 10;
      }
      if (dash.length) ctx.setLineDash(dash);
      ctx.beginPath();
      ctx.moveTo(pa.x, pa.y);
      ctx.lineTo(pb.x, pb.y);
      ctx.stroke();
      ctx.restore();
    };

    const drawGlowOrb3D = (
      pos: Vec3,
      radius: number,
      yaw: number,
      pitch: number,
      cx: number,
      cy: number,
      fov: number,
      color: string,
      haloColor: string,
    ) => {
      const p = project(pos, yaw, pitch, cx, cy, fov);
      const r = Math.max(1.2, radius * p.scale);
      ctx.save();
      const grad = ctx.createRadialGradient(p.x, p.y, 0, p.x, p.y, r * 3.4);
      grad.addColorStop(0, haloColor);
      grad.addColorStop(1, "transparent");
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.arc(p.x, p.y, r * 3.4, 0, Math.PI * 2);
      ctx.fill();

      ctx.beginPath();
      ctx.arc(p.x, p.y, r, 0, Math.PI * 2);
      ctx.fillStyle = color;
      ctx.fill();
      ctx.restore();
      return p;
    };

    const drawRing3D = (
      center: Vec3,
      radius: number,
      tiltX: number,
      spin: number,
      yaw: number,
      pitch: number,
      cx: number,
      cy: number,
      fov: number,
      color: string,
      width = 1.5,
      dash: number[] = [],
    ) => {
      const segs = 36;
      ctx.save();
      ctx.strokeStyle = color;
      ctx.lineWidth = width;
      ctx.shadowColor = color;
      ctx.shadowBlur = 8;
      if (dash.length) ctx.setLineDash(dash);
      ctx.beginPath();
      for (let i = 0; i <= segs; i++) {
        const a = (i / segs) * Math.PI * 2 + spin;
        const rx = Math.cos(a) * radius;
        const rz = Math.sin(a) * radius;
        const ry = Math.sin(a) * Math.sin(tiltX) * radius;
        const p = project(
          { x: center.x + rx, y: center.y + ry, z: center.z + rz * Math.cos(tiltX) },
          yaw,
          pitch,
          cx,
          cy,
          fov,
        );
        if (i === 0) ctx.moveTo(p.x, p.y);
        else ctx.lineTo(p.x, p.y);
      }
      ctx.stroke();
      ctx.restore();
    };

    const drawBox3D = (
      center: Vec3,
      w: number,
      h: number,
      d: number,
      yaw: number,
      pitch: number,
      cx: number,
      cy: number,
      fov: number,
      fillTop: string,
      fillSide: string,
      strokeCol: string,
    ) => {
      const hw = w / 2;
      const hd = d / 2;
      const yTop = center.y - h;
      const yBot = center.y;
      const corners: Vec3[] = [
        { x: center.x - hw, y: yTop, z: center.z - hd },
        { x: center.x + hw, y: yTop, z: center.z - hd },
        { x: center.x + hw, y: yTop, z: center.z + hd },
        { x: center.x - hw, y: yTop, z: center.z + hd },
        { x: center.x - hw, y: yBot, z: center.z - hd },
        { x: center.x + hw, y: yBot, z: center.z - hd },
        { x: center.x + hw, y: yBot, z: center.z + hd },
        { x: center.x - hw, y: yBot, z: center.z + hd },
      ];
      const p = corners.map((c) => project(c, yaw, pitch, cx, cy, fov));
      const faces = [
        { idx: [0, 1, 2, 3], fill: fillTop },
        { idx: [3, 2, 6, 7], fill: fillSide },
        { idx: [1, 2, 6, 5], fill: fillSide },
        { idx: [0, 3, 7, 4], fill: fillSide },
        { idx: [0, 1, 5, 4], fill: fillSide },
      ];
      faces.sort((a, b) => {
        const za = a.idx.reduce((s, i) => s + p[i].z, 0) / 4;
        const zb = b.idx.reduce((s, i) => s + p[i].z, 0) / 4;
        return zb - za;
      });
      for (const f of faces) {
        ctx.beginPath();
        ctx.moveTo(p[f.idx[0]].x, p[f.idx[0]].y);
        for (let i = 1; i < 4; i++) ctx.lineTo(p[f.idx[i]].x, p[f.idx[i]].y);
        ctx.closePath();
        ctx.fillStyle = f.fill;
        ctx.fill();
        ctx.strokeStyle = strokeCol;
        ctx.lineWidth = 1;
        ctx.stroke();
      }
      return p[0];
    };

    const drawLabel3D = (
      pos: Vec3,
      text: string,
      yaw: number,
      pitch: number,
      cx: number,
      cy: number,
      fov: number,
      color: string,
      font = "500 11px ui-monospace, monospace",
    ) => {
      const p = project(pos, yaw, pitch, cx, cy, fov);
      ctx.save();
      ctx.font = font;
      ctx.fillStyle = color;
      ctx.textAlign = "center";
      ctx.fillText(text, p.x, p.y);
      ctx.restore();
    };

    const render = () => {
      const rect = canvas.getBoundingClientRect();
      const W = rect.width;
      const H = rect.height;
      const cx = W / 2;
      const cy = H / 2 + 18;
      const fov = Math.min(W, H) * 1.15;

      const styles = getComputedStyle(document.documentElement);
      const isLight = document.documentElement.classList.contains("light");
      const fg = styles.getPropertyValue("--fg").trim() || (isLight ? "#111216" : "#eeeff2");
      const muted = styles.getPropertyValue("--fg-muted").trim() || "#9a9ba7";
      const warn = styles.getPropertyValue("--warn").trim() || "#d4b483";
      const danger = styles.getPropertyValue("--danger").trim() || "#c98b8b";
      const silver = styles.getPropertyValue("--fg-silver").trim() || "#d3d5db";
      const gridCol = isLight ? "rgba(17, 18, 22, 0.08)" : "rgba(211, 213, 219, 0.09)";
      const warnHalo = "rgba(212, 180, 131, 0.32)";
      const dangerHalo = "rgba(201, 139, 139, 0.34)";
      const silverHalo = "rgba(211, 213, 219, 0.25)";

      ctx.clearRect(0, 0, W, H);

      if (!reducedMotion) {
        t += 0.022;
        enterRef.current = Math.min(1, enterRef.current + 0.045);
        if (playingRef.current && !cameraRef.current.dragging) {
          cameraRef.current.yaw += 0.0028;
        }
      } else {
        enterRef.current = 1;
      }
      const ease = 1 - Math.pow(1 - enterRef.current, 3);
      const { yaw, pitch } = cameraRef.current;

      // Ambient 3D floating depth particles
      AMBIENT_PARTICLES.forEach((pt, idx) => {
        const floatY = pt.y + Math.sin(t * 0.9 + idx) * 6;
        const p = project({ x: pt.x, y: floatY, z: pt.z }, yaw, pitch, cx, cy, fov);
        ctx.save();
        ctx.globalAlpha = 0.22 + 0.14 * Math.sin(t + idx);
        ctx.fillStyle = idx % 4 === 0 ? warn : silver;
        ctx.beginPath();
        ctx.arc(p.x, p.y, 1.5 * p.scale, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      });

      // 3D Reference Floor Grid + Sweeping Scan Line
      const floorY = 64;
      for (let g = -180; g <= 180; g += 45) {
        drawLine3D({ x: g, y: floorY, z: -150 }, { x: g, y: floorY, z: 150 }, yaw, pitch, cx, cy, fov, gridCol);
        drawLine3D({ x: -180, y: floorY, z: g * 0.83 }, { x: 180, y: floorY, z: g * 0.83 }, yaw, pitch, cx, cy, fov, gridCol);
      }
      const scanX = -180 + ((t * 48) % 360);
      drawLine3D({ x: scanX, y: floorY, z: -150 }, { x: scanX, y: floorY, z: 150 }, yaw, pitch, cx, cy, fov, "rgba(212,180,131,0.22)", 1.5);

      const activeStage = stageRef.current;

      if (activeStage === 0) {
        // STAGE 1: 3D Chronological Split & Leakage Exclusion
        const blocks = [
          { x: -115, w: 96, h: 48 * ease, colTop: "rgba(154,155,167,0.38)", colSide: "rgba(154,155,167,0.16)", lbl: "T_train 1–34" },
          { x: 0, w: 72, h: 66 * ease, colTop: "rgba(211,213,219,0.48)", colSide: "rgba(211,213,219,0.22)", lbl: "T_val 35–39" },
          { x: 115, w: 86, h: (86 + Math.sin(t * 2) * 3) * ease, colTop: "rgba(212,180,131,0.62)", colSide: "rgba(212,180,131,0.25)", lbl: "T_test 40–49" },
        ];
        blocks.forEach((b) => {
          drawBox3D({ x: b.x, y: floorY, z: 0 }, b.w, b.h, 54, yaw, pitch, cx, cy, fov, b.colTop, b.colSide, silver);
          drawLabel3D({ x: b.x, y: floorY - b.h - 14, z: 0 }, b.lbl, yaw, pitch, cx, cy, fov, fg);
        });
        drawRing3D({ x: 115, y: floorY + 2, z: 0 }, 54 + Math.sin(t * 2) * 3, 0, t * 0.5, yaw, pitch, cx, cy, fov, warn, 1.3, [4, 4]);

        for (let i = 0; i < 12; i++) {
          const u = (t * 0.38 + i / 12) % 1;
          const px = -155 + u * 310;
          const py = floorY - 30 - Math.sin(u * Math.PI) * 38;
          drawGlowOrb3D({ x: px, y: py, z: Math.sin(t * 1.4 + i) * 16 }, 3.4, yaw, pitch, cx, cy, fov, warn, warnHalo);
        }

        for (let i = 0; i < 14; i++) {
          const drift = (t * 0.28 + i * 0.07) % 1;
          const px = -120 + (i % 7) * 40;
          const pz = 68 + drift * 58;
          const py = floorY - 12 - drift * 24;
          ctx.save();
          ctx.globalAlpha = 1 - drift * 0.8;
          drawGlowOrb3D({ x: px, y: py, z: pz }, 2.8, yaw, pitch, cx, cy, fov, danger, dangerHalo);
          ctx.restore();
        }
        drawLabel3D({ x: 0, y: floorY - 4, z: 116 }, "Excluded: 77.15% Unknown + 26,789 Overlap", yaw, pitch, cx, cy, fov, danger);
      } else if (activeStage === 1) {
        // STAGE 2: 3D Model Ladder Towers + Winner Halo + GNN Noise Ring
        const bars = [
          { x: -136, h: (128 + Math.sin(t * 2.2) * 3) * ease, val: "0.6744", lbl: "XGBoost", top: "rgba(212,180,131,0.78)", side: "rgba(212,180,131,0.32)", txt: warn },
          { x: -68, h: 99 * ease, val: "0.5248", lbl: "Hybrid", top: "rgba(211,213,219,0.5)", side: "rgba(211,213,219,0.22)", txt: fg },
          { x: 0, h: 80 * ease, val: "0.4235", lbl: "GraphSAGE", top: "rgba(154,155,167,0.45)", side: "rgba(154,155,167,0.18)", txt: muted },
          { x: 68, h: 55 * ease, val: "0.2883", lbl: "GCN", top: "rgba(154,155,167,0.32)", side: "rgba(154,155,167,0.14)", txt: muted },
          { x: 136, h: 6 * ease, val: "0.0000", lbl: "Fan-out", top: "rgba(201,139,139,0.65)", side: "rgba(201,139,139,0.3)", txt: danger },
        ];
        bars.forEach((b) => {
          drawBox3D({ x: b.x, y: floorY, z: 0 }, 38, b.h, 38, yaw, pitch, cx, cy, fov, b.top, b.side, silver);
          drawLabel3D({ x: b.x, y: floorY - b.h - 16, z: 0 }, b.val, yaw, pitch, cx, cy, fov, b.txt);
          drawLabel3D({ x: b.x, y: floorY + 18, z: 26 }, b.lbl, yaw, pitch, cx, cy, fov, muted);
        });
        drawRing3D({ x: -136, y: floorY - 128 * ease - 4, z: 0 }, 28, 0.25, t * 1.4, yaw, pitch, cx, cy, fov, warn, 1.6);
        drawRing3D({ x: 0, y: floorY - 40, z: 0 }, 34, -0.3, -t * 1.1, yaw, pitch, cx, cy, fov, muted, 1.1, [3, 4]);
      } else if (activeStage === 2) {
        // STAGE 3: 3D Step-43 Regime Cliff + Expanding Shockwaves
        const steps = [40, 41, 42, 43, 44, 45, 46, 47, 48, 49];
        const pts = steps.map((s, idx) => {
          const ap = s <= 42 ? 0.887 : 0.0387;
          const x = -155 + idx * 34;
          const wave = s > 42 ? Math.sin(t * 3 - idx) * 2.5 : 0;
          const y = floorY - ap * 128 * ease + wave;
          return { f: { x, y, z: 24 }, b: { x, y, z: -24 }, s };
        });

        for (let i = 0; i < pts.length - 1; i++) {
          const p1f = project(pts[i].f, yaw, pitch, cx, cy, fov);
          const p1b = project(pts[i].b, yaw, pitch, cx, cy, fov);
          const p2f = project(pts[i + 1].f, yaw, pitch, cx, cy, fov);
          const p2b = project(pts[i + 1].b, yaw, pitch, cx, cy, fov);
          ctx.beginPath();
          ctx.moveTo(p1f.x, p1f.y);
          ctx.lineTo(p2f.x, p2f.y);
          ctx.lineTo(p2b.x, p2b.y);
          ctx.lineTo(p1b.x, p1b.y);
          ctx.closePath();
          ctx.fillStyle =
            pts[i].s === 42
              ? "rgba(201, 139, 139, 0.62)"
              : pts[i].s < 43
                ? "rgba(212, 180, 131, 0.48)"
                : "rgba(154, 155, 167, 0.25)";
          ctx.fill();
          ctx.strokeStyle = pts[i].s < 43 ? warn : danger;
          ctx.lineWidth = 1.4;
          ctx.stroke();
        }
        const x43 = -155 + 3 * 34;
        drawGlowOrb3D({ x: x43, y: floorY - 56, z: 0 }, 5.5, yaw, pitch, cx, cy, fov, danger, dangerHalo);
        const shock = ((t * 0.65) % 1);
        drawRing3D({ x: x43, y: floorY - 56, z: 0 }, 12 + shock * 44, 0.4, t, yaw, pitch, cx, cy, fov, danger, 1.8 * (1 - shock));
        drawLabel3D({ x: x43, y: floorY - 92, z: 0 }, "Step 43 Cliff (0.8870 → 0.0387)", yaw, pitch, cx, cy, fov, danger);
        drawLabel3D({ x: -120, y: floorY + 18, z: 36 }, "40–42", yaw, pitch, cx, cy, fov, warn);
        drawLabel3D({ x: 85, y: floorY + 18, z: 36 }, "43–49 (0-step drift lead)", yaw, pitch, cx, cy, fov, muted);
      } else if (activeStage === 3) {
        // STAGE 4: 3D Selective Abstention Gate g(x) + Dual Counter-Rotating Rings
        drawRing3D({ x: 0, y: floorY - 58, z: 0 }, 46, Math.PI / 2, t * 1.1, yaw, pitch, cx, cy, fov, warn, 2.2);
        drawRing3D({ x: 0, y: floorY - 58, z: 0 }, 56, Math.PI / 2, -t * 0.8, yaw, pitch, cx, cy, fov, silver, 1.2, [5, 5]);
        drawLabel3D({ x: 0, y: floorY - 122, z: 0 }, "Gate g(x) · [0.25, 0.65] & >20% miss", yaw, pitch, cx, cy, fov, warn);

        for (let i = 0; i < 18; i++) {
          const u = (t * 0.42 + i / 18) % 1;
          const isAbstain = i % 3 === 0;
          const px = -165 + u * 330;
          const py =
            isAbstain && px > 0
              ? floorY - 58 - (px / 165) * 56
              : floorY - 58 + Math.sin(i * 1.7 + t) * 14;
          const pz = Math.cos(i * 2.1 + t) * 18;
          drawGlowOrb3D(
            { x: px, y: py, z: pz },
            3.6,
            yaw,
            pitch,
            cx,
            cy,
            fov,
            isAbstain ? warn : silver,
            isAbstain ? warnHalo : silverHalo,
          );
        }
        drawLabel3D({ x: 135, y: floorY - 40, z: 0 }, "g=1 Emit (0.0073 risk)", yaw, pitch, cx, cy, fov, fg);
        drawLabel3D({ x: 135, y: floorY - 118, z: 0 }, "g=0 Abstain (Triage)", yaw, pitch, cx, cy, fov, warn);
      } else if (activeStage === 4) {
        // STAGE 5: 3D Claim Verification Prism + Scanning Laser Plane
        const stages = [
          { x: -115, h: 118 * ease, lbl: "S1: 1.0000", col: "rgba(201,139,139,0.58)", txt: danger },
          { x: 0, h: 106 * ease, lbl: "S2: 0.9056", col: "rgba(212,180,131,0.58)", txt: warn },
          { x: 115, h: 6 * ease, lbl: "S3: 0.0000 ✓", col: "rgba(211,213,219,0.75)", txt: fg },
        ];
        stages.forEach((s) => {
          drawBox3D({ x: s.x, y: floorY, z: 0 }, 52, s.h, 52, yaw, pitch, cx, cy, fov, s.col, "rgba(255,255,255,0.08)", silver);
          drawLabel3D({ x: s.x, y: floorY - s.h - 14, z: 0 }, s.lbl, yaw, pitch, cx, cy, fov, s.txt);
        });
        const laserY = floorY - 10 - ((Math.sin(t * 2.2) + 1) / 2) * 105;
        drawLine3D({ x: 58, y: laserY, z: -62 }, { x: 58, y: laserY, z: 62 }, yaw, pitch, cx, cy, fov, warn, 2.2, [], warn);
        drawLine3D({ x: 58, y: floorY, z: -62 }, { x: 58, y: floorY - 122, z: -62 }, yaw, pitch, cx, cy, fov, warn, 1.3, [4, 3]);
        drawLine3D({ x: 58, y: floorY, z: 62 }, { x: 58, y: floorY - 122, z: 62 }, yaw, pitch, cx, cy, fov, warn, 1.3, [4, 3]);
        drawLabel3D({ x: 58, y: floorY - 130, z: 0 }, "verify_report", yaw, pitch, cx, cy, fov, warn);
      } else if (activeStage === 5) {
        // STAGE 6: 3D Deletion Fidelity + Lifting Feature Particles
        const cols = [
          { x: -110, h: 116 * ease, lbl: "Local vs Rand", val: "+0.8030", top: "rgba(212,180,131,0.72)", txt: warn },
          { x: 0, h: 80 * ease, lbl: "RF vs Rand", val: "+0.5130", top: "rgba(211,213,219,0.52)", txt: fg },
          { x: 110, h: 32 * ease, lbl: "XGB vs Global", val: "+0.0988", top: "rgba(154,155,167,0.45)", txt: silver },
        ];
        cols.forEach((c) => {
          drawBox3D({ x: c.x, y: floorY, z: 0 }, 48, c.h, 48, yaw, pitch, cx, cy, fov, c.top, "rgba(255,255,255,0.08)", silver);
          drawLabel3D({ x: c.x, y: floorY - c.h - 14, z: 0 }, c.val, yaw, pitch, cx, cy, fov, c.txt);
          drawLabel3D({ x: c.x, y: floorY + 18, z: 32 }, c.lbl, yaw, pitch, cx, cy, fov, muted);
        });
        for (let i = 0; i < 8; i++) {
          const lift = (t * 0.5 + i * 0.125) % 1;
          drawGlowOrb3D(
            { x: -110 + Math.sin(i * 2) * 14, y: floorY - 116 * ease - lift * 36, z: Math.cos(i * 2) * 14 },
            2.8,
            yaw,
            pitch,
            cx,
            cy,
            fov,
            warn,
            warnHalo,
          );
        }
        drawLabel3D({ x: 0, y: floorY - 144, z: 0 }, "RF vs Global: −0.0184 (H5 Partial)", yaw, pitch, cx, cy, fov, danger);
      } else if (activeStage === 6) {
        // STAGE 7: 3D Missingness Stress Stairs + Glowing 20% Policy Cap
        const stairs = [
          { x: -140, h: 122 * ease, val: "0.6710", lbl: "0%", abstain: false },
          { x: -70, h: 110 * ease, val: "0.6042", lbl: "10%", abstain: false },
          { x: 0, h: 116 * ease, val: "0.6356", lbl: "Nbr=0", abstain: false },
          { x: 70, h: 72 * ease, val: "0.3961", lbl: "30%", abstain: true },
          { x: 140, h: 41 * ease, val: "0.2237", lbl: "50%", abstain: true },
        ];
        stairs.forEach((s) => {
          drawBox3D(
            { x: s.x, y: floorY, z: 0 },
            36,
            s.h,
            36,
            yaw,
            pitch,
            cx,
            cy,
            fov,
            s.abstain ? "rgba(201,139,139,0.58)" : "rgba(212,180,131,0.62)",
            "rgba(255,255,255,0.08)",
            silver,
          );
          drawLabel3D({ x: s.x, y: floorY - s.h - 14, z: 0 }, s.val, yaw, pitch, cx, cy, fov, s.abstain ? danger : warn);
          drawLabel3D({ x: s.x, y: floorY + 18, z: 26 }, s.lbl, yaw, pitch, cx, cy, fov, muted);
        });
        const capY = floorY - 20 - ((Math.sin(t * 2) + 1) / 2) * 95;
        drawLine3D({ x: 35, y: capY, z: -65 }, { x: 35, y: capY, z: 65 }, yaw, pitch, cx, cy, fov, danger, 2.2, [], danger);
        drawLine3D({ x: 35, y: floorY, z: -65 }, { x: 35, y: floorY - 125, z: -65 }, yaw, pitch, cx, cy, fov, danger, 1.5, [4, 3]);
        drawLine3D({ x: 35, y: floorY, z: 65 }, { x: 35, y: floorY - 125, z: 65 }, yaw, pitch, cx, cy, fov, danger, 1.5, [4, 3]);
        drawLabel3D({ x: 35, y: floorY - 134, z: 0 }, "20% Missingness Cap (g=0)", yaw, pitch, cx, cy, fov, danger);
      } else if (activeStage === 7) {
        // STAGE 8: 3D Cross-Dataset Transfer + Retired Pulse
        const ds = [
          { x: -115, h: 124 * ease, val: "0.6823", lbl: "Elliptic++ TX", top: "rgba(212,180,131,0.72)", txt: warn, retired: false },
          { x: 0, h: 49 * ease, val: "0.2693", lbl: "Elliptic++ Actor", top: "rgba(211,213,219,0.48)", txt: fg, retired: false },
          { x: 115, h: 8 * ease, val: "0.0318", lbl: "BitcoinHeist W", top: "rgba(201,139,139,0.68)", txt: danger, retired: true },
        ];
        ds.forEach((d) => {
          drawBox3D({ x: d.x, y: floorY, z: 0 }, 48, d.h, 48, yaw, pitch, cx, cy, fov, d.top, "rgba(255,255,255,0.08)", silver);
          drawLabel3D({ x: d.x, y: floorY - d.h - 14, z: 0 }, d.val, yaw, pitch, cx, cy, fov, d.txt);
          drawLabel3D({ x: d.x, y: floorY + 18, z: 32 }, d.lbl, yaw, pitch, cx, cy, fov, muted);
          if (d.retired) {
            drawRing3D({ x: d.x, y: floorY - 16, z: 0 }, 32 + Math.sin(t * 3) * 4, 0.25, t * 1.4, yaw, pitch, cx, cy, fov, danger, 1.8);
            drawLabel3D({ x: d.x, y: floorY - 50, z: 0 }, "RETIRED (0.0256 base)", yaw, pitch, cx, cy, fov, danger);
          }
        });
        drawRing3D({ x: -115, y: floorY - 124 * ease - 4, z: 0 }, 30, -0.2, -t * 1.2, yaw, pitch, cx, cy, fov, warn, 1.4);
      } else if (activeStage === 8) {
        // STAGE 9: 3D Serving Guardrails & Decision D-25
        const shields = [
          { x: -110, lbl: "HTTP 422", sub: "Schema Allowlist", col: silver },
          { x: 0, lbl: "SHA-256", sub: "Artifact Verify", col: warn },
          { x: 110, lbl: "Decision D-25", sub: "Leads Only", col: fg },
        ];
        shields.forEach((sh, idx) => {
          const pulseH = (84 + Math.sin(t * 2 + idx) * 3) * ease;
          drawBox3D({ x: sh.x, y: floorY - 16, z: 0 }, 66, pulseH, 14, yaw, pitch, cx, cy, fov, "rgba(211,213,219,0.24)", "rgba(212,180,131,0.14)", sh.col);
          drawLabel3D({ x: sh.x, y: floorY - 112, z: 0 }, sh.lbl, yaw, pitch, cx, cy, fov, sh.col);
          drawLabel3D({ x: sh.x, y: floorY + 16, z: 18 }, sh.sub, yaw, pitch, cx, cy, fov, muted);
        });
        for (let i = 0; i < 10; i++) {
          const u = (t * 0.45 + i / 10) % 1;
          const px = -165 + u * 330;
          drawGlowOrb3D({ x: px, y: floorY - 58, z: Math.sin(t * 3 + i) * 6 }, 3.5, yaw, pitch, cx, cy, fov, warn, warnHalo);
        }
      } else {
        // STAGE 10: 3D Hypothesis Constellation (H1..H6) + Dual Orbital Rings
        drawBox3D({ x: 0, y: floorY - 36, z: 0 }, 42, 42 * ease, 42, yaw, pitch, cx, cy, fov, "rgba(212,180,131,0.5)", "rgba(211,213,219,0.22)", warn);
        drawRing3D({ x: 0, y: floorY - 56, z: 0 }, 128 * ease, 0.12, t * 0.4, yaw, pitch, cx, cy, fov, "rgba(211,213,219,0.25)", 1, [4, 4]);
        drawRing3D({ x: 0, y: floorY - 56, z: 0 }, 74 * ease, -0.35, -t * 0.7, yaw, pitch, cx, cy, fov, warn, 1.1, [3, 5]);
        drawLabel3D({ x: 0, y: floorY - 92, z: 0 }, "TRACE Core", yaw, pitch, cx, cy, fov, fg);

        const hyps = [
          { id: "H1 Refuted", col: danger, halo: dangerHalo },
          { id: "H2 Not Supp.", col: danger, halo: dangerHalo },
          { id: "H3 Negative", col: danger, halo: dangerHalo },
          { id: "H4 Partial", col: warn, halo: warnHalo },
          { id: "H5 Partial", col: warn, halo: warnHalo },
          { id: "H6 Supported", col: fg, halo: silverHalo },
        ];
        const radius = 128 * ease;
        hyps.forEach((h, idx) => {
          const ang = (idx / hyps.length) * Math.PI * 2 + t * 0.35;
          const hx = Math.cos(ang) * radius;
          const hz = Math.sin(ang) * radius;
          const hy = floorY - 56 + Math.sin(t * 1.4 + idx) * 10;
          drawLine3D({ x: 0, y: floorY - 56, z: 0 }, { x: hx, y: hy, z: hz }, yaw, pitch, cx, cy, fov, "rgba(211,213,219,0.28)", 1.2, [3, 3]);
          const pulseU = (t * 0.6 + idx * 0.16) % 1;
          drawGlowOrb3D({ x: hx * pulseU, y: floorY - 56 + (hy - (floorY - 56)) * pulseU, z: hz * pulseU }, 2.2, yaw, pitch, cx, cy, fov, h.col, h.halo);
          drawGlowOrb3D({ x: hx, y: hy, z: hz }, 9.5, yaw, pitch, cx, cy, fov, h.col, h.halo);
          drawLabel3D({ x: hx, y: hy - 18, z: hz }, h.id, yaw, pitch, cx, cy, fov, h.col);
        });
      }

      rafId = requestAnimationFrame(render);
    };

    rafId = requestAnimationFrame(render);
    return () => {
      cancelAnimationFrame(rafId);
      window.removeEventListener("resize", resize);
    };
  }, []);

  return (
    <div style={{ position: "relative", width: "100%", height: "400px" }}>
      <canvas
        ref={canvasRef}
        style={{
          width: "100%",
          height: "100%",
          display: "block",
          cursor: "grab",
          touchAction: "none",
        }}
        aria-label="Interactive 3D visualization of the ChainGuard-TRACE protocol"
        onPointerDown={(e) => {
          cameraRef.current.dragging = true;
          cameraRef.current.lastX = e.clientX;
          cameraRef.current.lastY = e.clientY;
          e.currentTarget.setPointerCapture(e.pointerId);
        }}
        onPointerMove={(e) => {
          if (!cameraRef.current.dragging) return;
          const dx = e.clientX - cameraRef.current.lastX;
          const dy = e.clientY - cameraRef.current.lastY;
          cameraRef.current.lastX = e.clientX;
          cameraRef.current.lastY = e.clientY;
          cameraRef.current.yaw += dx * 0.008;
          cameraRef.current.pitch = Math.max(0.05, Math.min(0.95, cameraRef.current.pitch + dy * 0.006));
        }}
        onPointerUp={(e) => {
          cameraRef.current.dragging = false;
          e.currentTarget.releasePointerCapture(e.pointerId);
        }}
      />
      <div
        className="muted mono"
        style={{
          position: "absolute",
          bottom: 10,
          right: 12,
          fontSize: "0.72rem",
          pointerEvents: "none",
          opacity: 0.85,
        }}
      >
        Drag to orbit 3D view
      </div>
    </div>
  );
}
