import { useEffect, useRef } from "react";
import { Icon } from "./icons";
import { voiceLevel } from "./voice";

export function SiriOrb({ active, compact = false }: { active: boolean; compact?: boolean }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!active) return;
    let frame = 0;
    const tick = () => {
      ref.current?.style.setProperty("--amp", (0.72 + voiceLevel() * 0.55).toFixed(3));
      frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [active]);
  return (
    <div ref={ref} className={compact ? "siri compact" : "siri"} aria-hidden="true">
      <span />
      <span />
      <span />
      <span />
      <Icon name="mic" />
    </div>
  );
}
