import { Link } from "react-router-dom";

export function EmptyState({
  title,
  explanation,
  actionTo,
  actionLabel,
}: {
  title: string;
  explanation: string;
  actionTo: string;
  actionLabel: string;
}) {
  return (
    <div className="empty-state" role="status">
      <h3>{title}</h3>
      <p>{explanation}</p>
      <Link className="primary-button" to={actionTo}>
        {actionLabel}
      </Link>
    </div>
  );
}
