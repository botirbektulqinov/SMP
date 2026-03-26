import { memo } from "react";

interface MetricCardProps {
  label: string;
  value: string;
  hint?: string;
}

export const MetricCard = memo(function MetricCard({ label, value, hint }: MetricCardProps) {
  return (
    <article className="metric-card">
      <span className="eyebrow">{label}</span>
      <strong>{value}</strong>
      {hint ? <p>{hint}</p> : null}
    </article>
  );
});
