import { Link, useParams } from "react-router-dom";
import { ApiError } from "../../api/client";
import { paths } from "../../routes/paths";
import { formatQty } from "../inventory/format";
import { useCookedMealQuery } from "./hooks";

export function CookedMealDetailPage() {
  const { instanceId } = useParams<{ instanceId: string }>();
  const query = useCookedMealQuery(instanceId);
  const detail = query.data;

  return (
    <section className="page catalog-page">
      <p className="brand-kicker">History</p>
      {query.isPending && <p className="status">Loading cooked meal…</p>}
      {query.isError && (
        <p className="status">
          <strong data-status="error">
            {query.error instanceof ApiError && query.error.status === 404
              ? "Cooked meal not found."
              : "Could not load cooked meal."}
          </strong>
        </p>
      )}
      {detail && (
        <>
          <div className="page-header-row">
            <div>
              <h2>{detail.instance.name_snapshot}</h2>
              <p className="lede">
                Immutable cook history. Actual cost is FIFO; planned quantities
                are shown only as context.
              </p>
            </div>
            <div className="action-row">
              <Link className="ghost-button" to={paths.cookedMeals}>
                All cooked meals
              </Link>
              <Link
                className="ghost-button"
                to={paths.mealPlanDetail(detail.instance.id)}
              >
                Instance
              </Link>
            </div>
          </div>
          <dl className="detail-grid">
            <div>
              <dt>Cooked at</dt>
              <dd>
                {detail.instance.cooked_at
                  ? new Date(detail.instance.cooked_at).toLocaleString()
                  : "—"}
              </dd>
            </div>
            <div>
              <dt>Actual cost</dt>
              <dd>
                {detail.total_actual_cost
                  ? `$${formatQty(detail.total_actual_cost)}`
                  : "—"}
              </dd>
            </div>
          </dl>
          <div className="manage-section">
            <h3>Planned snapshot</h3>
            {detail.instance.ingredients.map((row) => (
              <p key={row.id} className="status">
                {formatQty(row.quantity)} {row.unit} {row.food_item_name}
                {detail.actual_quantities[row.food_item_id]
                  ? ` · actual ${formatQty(detail.actual_quantities[row.food_item_id])} ${row.canonical_unit}`
                  : ""}
              </p>
            ))}
          </div>
          <div className="manage-section">
            <h3>FIFO lot events</h3>
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th scope="col">When</th>
                    <th scope="col">Item</th>
                    <th scope="col">Type</th>
                    <th scope="col">Qty</th>
                    <th scope="col">Cost</th>
                  </tr>
                </thead>
                <tbody>
                  {detail.lot_events.map((row) => (
                    <tr key={row.transaction_id}>
                      <td>{new Date(row.created_at).toLocaleString()}</td>
                      <td>{row.food_item_name}</td>
                      <td>{row.transaction_type}</td>
                      <td>{formatQty(row.quantity_delta)}</td>
                      <td>{formatQty(row.cost_delta)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </section>
  );
}
