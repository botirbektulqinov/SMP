import type { CSSProperties } from "react";
import { memo } from "react";

interface CircularStatProps {
  label: string;
  value: number;
  suffix?: string;
  caption?: string;
  tone?: "primary" | "accent" | "success";
}

export const CircularStat = memo(function CircularStat({
  label,
  value,
  suffix = "%",
  caption,
  tone = "primary",
}: CircularStatProps) {
  const clamped = Math.max(0, Math.min(100, value));
  const style = {
    "--progress": `${clamped}%`,
  } as CSSProperties;

  return (
    <article className={`orbit-card orbit-card--${tone}`}>
      <div className="orbit-ring" style={style}>
        <div className="orbit-core">
          <strong>
            {Math.round(value * 10) / 10}
            {suffix}
          </strong>
        </div>
      </div>
      <p className="orbit-label">{label}</p>
      {caption ? <span className="inline-note">{caption}</span> : null}
    </article>
  );
});
