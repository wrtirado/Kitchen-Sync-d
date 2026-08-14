import { Link } from "react-router-dom";
import { ApiError } from "../../api/client";
import { EmptyState } from "../../components/EmptyState";
import { paths } from "../../routes/paths";
import { formatQty } from "../inventory/format";
import { useCookedMealsQuery } from "./hooks";

export function CookedMealsPage() {
  const query = useCookedMealsQuery();
  const items = query.data?.items ?? [];

  return (
    <section className="page catalog-page">
      <div className="page-header-row">
        <div>
          <p className="brand-kicker">History</p>
          <h2>Cooked meals</h2>
          <p className="lede">
            Read-only actual quantities, FIFO lots, and finalized cost. Planned
            estimates are not actual cash.
          </p>
        </div>
        <Link className="ghost-button" to={paths.mealPlan}>
          Back to planner
        </Link>
      </div>
      {query.isPending && <p className="status">Loading cooked meals…</p>}
      {query.isError && (
        <p className="status">
          <strong data-status="error">
            {query.error instanceof ApiError
              ? "Could not load cooked meal history."
              : "Could not load cooked meal history."}
          </strong>
        </p>
      )}
      {!query.isPending && items.length === 0 && (
        <EmptyState
          title="No cooked meals yet"
          explanation="Mark a planned meal cooked to issue FIFO lots and store Actual cost."
          actionTo={paths.mealPlan}
          actionLabel="Plan meal"
        />
      )}
      <ul className="setup-grid">
        {items.map((row) => (
          <li key={row.id}>
            <Link className="setup-card" to={paths.cookedMealDetail(row.id)}>
              <h3>{row.name_snapshot}</h3>
              <p>
                {row.cooked_at
                  ? new Date(row.cooked_at).toLocaleString()
                  : row.planned_date}
              </p>
              <p>
                {row.ingredient_count} item
                {row.ingredient_count === 1 ? "" : "s"}
                {row.total_actual_cost
                  ? ` · actual $${formatQty(row.total_actual_cost)}`
                  : ""}
              </p>
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
