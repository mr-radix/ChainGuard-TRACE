import { useEffect, useRef } from "react";

interface NodePt {
  x: number;
  y: number;
  vx: number;
  vy: number;
  r: number;
  depth: number;
}

interface Ripple {
  x: number;
  y: number;
  radius: number;
  alpha: number;
}

export function NetworkBackdrop({ lightMode }: { lightMode: boolean }) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let width = window.innerWidth;
    let height = window.innerHeight;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);

    const resize = () => {
      width = window.innerWidth;
      height = window.innerHeight;
      canvas.width = Math.floor(width * dpr);
      canvas.height = Math.floor(height * dpr);
      canvas.style.width = `${width}px`;
      canvas.style.height = `${height}px`;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    };
    resize();

    const count = width < 640 ? 24 : 44;
    const nodes: NodePt[] = Array.from({ length: count }, (_, i) => ({
      x: ((i * 197.3) % 100) * 0.01 * width,
      y: ((i * 313.7) % 100) * 0.01 * height,
      vx: (((i % 5) - 2) * 0.14) || 0.12,
      vy: ((((i + 2) % 5) - 2) * 0.14) || -0.1,
      r: 2 + (i % 3),
      depth: 0.35 + (i % 4) * 0.22,
    }));

    const pointer = { x: -9999, y: -9999, active: false };
    const ripples: Ripple[] = [];
    let scrollY = window.scrollY;
    let targetScrollY = scrollY;
    let scrollVelocity = 0;
    let tick = 0;
    let rafId = 0;

    const onMove = (e: PointerEvent) => {
      pointer.x = e.clientX;
      pointer.y = e.clientY;
      pointer.active = true;
    };
    const onLeave = () => {
      pointer.active = false;
    };
    const onClick = (e: PointerEvent) => {
      if (!reducedMotion) {
        ripples.push({ x: e.clientX, y: e.clientY, radius: 8, alpha: 0.48 });
      }
    };
    const onScroll = () => {
      targetScrollY = window.scrollY;
    };

    window.addEventListener("resize", resize);
    window.addEventListener("pointermove", onMove, { passive: true });
    window.addEventListener("pointerleave", onLeave);
    window.addEventListener("pointerdown", onClick, { passive: true });
    window.addEventListener("scroll", onScroll, { passive: true });

    const nodeColor = lightMode ? "rgba(67, 91, 65, 0.58)" : "rgba(229, 232, 206, 0.48)";
    const edgeRgb = lightMode ? "67, 91, 65" : "155, 184, 152";
    const cursorRgb = lightMode ? "120, 149, 117" : "229, 232, 206";

    const drawFrame = () => {
      ctx.clearRect(0, 0, width, height);
      const prevScroll = scrollY;
      scrollY += (targetScrollY - scrollY) * 0.12;
      scrollVelocity = Math.min(Math.abs(scrollY - prevScroll) * 0.08, 3.0);
      tick += 0.012 + scrollVelocity * 0.015;

      const maxDist = width < 640 ? 120 : 170;
      const cursorDist = 185;

      const projected = nodes.map((n, idx) => {
        if (!reducedMotion) {
          n.x += n.vx * (1 + scrollVelocity * 0.45);
          n.y += n.vy * (1 + scrollVelocity * 0.45);
          if (n.x < 0 || n.x > width) n.vx *= -1;
          if (n.y < 0 || n.y > height) n.vy *= -1;
        }
        const swayX = Math.sin(scrollY * 0.002 + idx * 0.5) * 14 * n.depth;
        const px = ((n.x + swayX) % width + width) % width;
        const py = ((n.y - scrollY * n.depth * 0.28) % height + height) % height;
        return { x: px, y: py, r: n.r };
      });

      // Spiderweb edges + scroll-driven transaction flow pulses
      for (let i = 0; i < projected.length; i++) {
        const a = projected[i];
        for (let j = i + 1; j < projected.length; j++) {
          const b = projected[j];
          const d = Math.hypot(a.x - b.x, a.y - b.y);
          if (d < maxDist) {
            const alpha = (1 - d / maxDist) * (lightMode ? 0.28 : 0.22);
            ctx.strokeStyle = `rgba(${edgeRgb}, ${alpha.toFixed(3)})`;
            ctx.lineWidth = 1;
            ctx.beginPath();
            ctx.moveTo(a.x, a.y);
            ctx.lineTo(b.x, b.y);
            ctx.stroke();

            // Subtle directed flow pulse on select edges when scrolling or moving
            if (!reducedMotion && (i + j) % 7 === 0) {
              const t = (tick + (i * 0.17)) % 1;
              const px = a.x + (b.x - a.x) * t;
              const py = a.y + (b.y - a.y) * t;
              ctx.fillStyle = `rgba(${cursorRgb}, ${(alpha * 2.1).toFixed(3)})`;
              ctx.beginPath();
              ctx.arc(px, py, 1.7, 0, Math.PI * 2);
              ctx.fill();
            }
          }
        }

        if (pointer.active && !reducedMotion) {
          const cd = Math.hypot(a.x - pointer.x, a.y - pointer.y);
          if (cd < cursorDist) {
            const alpha = (1 - cd / cursorDist) * 0.58;
            ctx.strokeStyle = `rgba(${cursorRgb}, ${alpha.toFixed(3)})`;
            ctx.lineWidth = 1.3;
            ctx.beginPath();
            ctx.moveTo(pointer.x, pointer.y);
            ctx.lineTo(a.x, a.y);
            ctx.stroke();
          }
        }
      }

      // Click ripple rings
      for (let k = ripples.length - 1; k >= 0; k--) {
        const rp = ripples[k];
        rp.radius += 4.2;
        rp.alpha *= 0.94;
        if (rp.alpha < 0.02) {
          ripples.splice(k, 1);
          continue;
        }
        ctx.strokeStyle = `rgba(${cursorRgb}, ${rp.alpha.toFixed(3)})`;
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.arc(rp.x, rp.y, rp.radius, 0, Math.PI * 2);
        ctx.stroke();
      }

      // Graph nodes
      ctx.fillStyle = nodeColor;
      for (const p of projected) {
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
        ctx.fill();
      }

      if (!reducedMotion) {
        rafId = window.requestAnimationFrame(drawFrame);
      }
    };

    drawFrame();

    return () => {
      window.cancelAnimationFrame(rafId);
      window.removeEventListener("resize", resize);
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerleave", onLeave);
      window.removeEventListener("pointerdown", onClick);
      window.removeEventListener("scroll", onScroll);
    };
  }, [lightMode]);

  return (
    <canvas
      ref={canvasRef}
      aria-hidden="true"
      style={{
        position: "fixed",
        inset: 0,
        zIndex: -1,
        pointerEvents: "none",
      }}
    />
  );
}
