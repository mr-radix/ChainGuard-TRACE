import { useEffect, useRef } from "react";

interface NodePt {
  x: number;
  y: number;
  vx: number;
  vy: number;
  r: number;
  depth: number;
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

    const count = width < 640 ? 24 : 42;
    const nodes: NodePt[] = Array.from({ length: count }, (_, i) => ({
      x: ((i * 197.3) % 100) * 0.01 * width,
      y: ((i * 313.7) % 100) * 0.01 * height,
      vx: (((i % 5) - 2) * 0.14) || 0.12,
      vy: ((((i + 2) % 5) - 2) * 0.14) || -0.1,
      r: 2 + (i % 3),
      depth: 0.35 + (i % 4) * 0.2,
    }));

    const pointer = { x: -9999, y: -9999, active: false };
    let scrollY = window.scrollY;
    let targetScrollY = scrollY;
    let rafId = 0;

    const onMove = (e: PointerEvent) => {
      pointer.x = e.clientX;
      pointer.y = e.clientY;
      pointer.active = true;
    };
    const onLeave = () => {
      pointer.active = false;
    };
    const onScroll = () => {
      targetScrollY = window.scrollY;
    };

    window.addEventListener("resize", resize);
    window.addEventListener("pointermove", onMove, { passive: true });
    window.addEventListener("pointerleave", onLeave);
    window.addEventListener("scroll", onScroll, { passive: true });

    const nodeColor = lightMode ? "rgba(67, 91, 65, 0.55)" : "rgba(229, 232, 206, 0.45)";
    const edgeRgb = lightMode ? "67, 91, 65" : "155, 184, 152";
    const cursorRgb = lightMode ? "120, 149, 117" : "229, 232, 206";

    const drawFrame = () => {
      ctx.clearRect(0, 0, width, height);
      scrollY += (targetScrollY - scrollY) * 0.12;
      const maxDist = width < 640 ? 120 : 165;
      const cursorDist = 180;

      const projected = nodes.map((n) => {
        if (!reducedMotion) {
          n.x += n.vx;
          n.y += n.vy;
          if (n.x < 0 || n.x > width) n.vx *= -1;
          if (n.y < 0 || n.y > height) n.vy *= -1;
        }
        const py = ((n.y - scrollY * n.depth * 0.25) % height + height) % height;
        return { x: n.x, y: py, r: n.r };
      });

      // Spiderweb / transaction-graph edges between nearby nodes
      for (let i = 0; i < projected.length; i++) {
        const a = projected[i];
        for (let j = i + 1; j < projected.length; j++) {
          const b = projected[j];
          const dx = a.x - b.x;
          const dy = a.y - b.y;
          const d = Math.hypot(dx, dy);
          if (d < maxDist) {
            const alpha = (1 - d / maxDist) * (lightMode ? 0.28 : 0.22);
            ctx.strokeStyle = `rgba(${edgeRgb}, ${alpha.toFixed(3)})`;
            ctx.lineWidth = 1;
            ctx.beginPath();
            ctx.moveTo(a.x, a.y);
            ctx.lineTo(b.x, b.y);
            ctx.stroke();
          }
        }

        // Cursor spiderweb links
        if (pointer.active && !reducedMotion) {
          const cd = Math.hypot(a.x - pointer.x, a.y - pointer.y);
          if (cd < cursorDist) {
            const alpha = (1 - cd / cursorDist) * 0.55;
            ctx.strokeStyle = `rgba(${cursorRgb}, ${alpha.toFixed(3)})`;
            ctx.lineWidth = 1.25;
            ctx.beginPath();
            ctx.moveTo(pointer.x, pointer.y);
            ctx.lineTo(a.x, a.y);
            ctx.stroke();
          }
        }
      }

      // Draw graph nodes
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
