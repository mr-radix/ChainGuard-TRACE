import { useEffect, useState } from "react";
import { useInViewOnce } from "../hooks/useRevealOnScroll";

interface Props {
  value: number;
  decimals?: number;
  durationMs?: number;
}

export function AnimatedNumber({ value, decimals = 4, durationMs = 650 }: Props) {
  const { ref, visible } = useInViewOnce<HTMLSpanElement>(0.1);
  const [display, setDisplay] = useState<number>(value);

  useEffect(() => {
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (!visible || reduced) {
      setDisplay(value);
      return;
    }
    let raf = 0;
    const start = performance.now();
    const tick = (now: number) => {
      const t = Math.min(1, (now - start) / durationMs);
      const eased = 1 - Math.pow(1 - t, 3);
      setDisplay(value * eased);
      if (t < 1) {
        raf = requestAnimationFrame(tick);
      } else {
        setDisplay(value);
      }
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [visible, value, durationMs]);

  return <span ref={ref}>{display.toFixed(decimals)}</span>;
}
