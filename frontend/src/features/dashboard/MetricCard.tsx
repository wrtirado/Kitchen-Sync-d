import { Link } from "react-router-dom";
import type { MetricLabel } from "../../types/api";

export function MetricCard({
  name,
  value,
  label,
  helpText,
  to,
  secondary,
}: {
  name: string;
  value: string;
  label: MetricLabel;
  helpText?: string | null;
  to: string;
  secondary?: string;
}) {
  return (
    <Link className="metric-card" to={to}>
      <p className="brand-kicker">{label}</p>
      <h3>{name}</h3>
      <p className="metric-value">{value}</p>
      {secondary ? <p className="manage-meta">{secondary}</p> : null}
      {helpText ? <p className="manage-meta">{helpText}</p> : null}
    </Link>
  );
}
