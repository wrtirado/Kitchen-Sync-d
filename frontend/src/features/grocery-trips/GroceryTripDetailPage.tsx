import { Link, useParams } from "react-router-dom";
import { ApiError } from "../../api/client";
import { paths } from "../../routes/paths";
import { formatMoney, formatQty } from "../inventory/format";
import { useGroceryTripQuery } from "./hooks";

export function GroceryTripDetailPage() {
  const { tripId } = useParams<{ tripId: string }>();
  const detailQuery = useGroceryTripQuery(tripId);

  if (detailQuery.isPending) {
    return (
      <section className="page">
        <p className="status">Loading trip…</p>
      </section>
    );
  }

  if (detailQuery.isError) {
    const forbidden =
      detailQuery.error instanceof ApiError &&
      (detailQuery.error.status === 403 || detailQuery.error.status === 404);
    return (
      <section className="page">
        <p className="status">
          <strong data-status="error">
            {forbidden
              ? "Grocery trip not found for this household."
              : "Could not load this grocery trip."}
          </strong>
        </p>
        <button
          type="button"
          className="ghost-button"
          onClick={() => void detailQuery.refetch()}
        >
          Retry
        </button>{" "}
        <Link className="ghost-button" to={paths.groceryTrips}>
          Back to history
        </Link>
      </section>
    );
  }

  const trip = detailQuery.data;

  return (
    <section className="page catalog-page">
      <p className="brand-kicker">Grocery trips</p>
      <div className="page-header-row">
        <div>
          <h2>{trip.store}</h2>
          <p className="lede">
            {trip.purchase_date} · {trip.line_count} lots ·{" "}
            {formatMoney(trip.total_cost)}
          </p>
          {trip.notes && <p>{trip.notes}</p>}
        </div>
        <Link className="ghost-button" to={paths.groceryTrips}>
          Back to history
        </Link>
      </div>

      <div className="table-wrap">
        <table className="data-table">
          <thead>
            <tr>
              <th scope="col">Lot</th>
              <th scope="col">Qty remaining</th>
              <th scope="col">Unit cost</th>
              <th scope="col">Total</th>
              <th scope="col">Inventory</th>
            </tr>
          </thead>
          <tbody>
            {trip.lots.map((lot) => (
              <tr key={lot.id}>
                <td>
                  <code>{lot.id.slice(0, 8)}</code>
                </td>
                <td>
                  {formatQty(lot.remaining_quantity)} {lot.canonical_unit}
                </td>
                <td>{formatMoney(lot.unit_cost)}</td>
                <td>{formatMoney(lot.total_purchase_cost)}</td>
                <td>
                  <Link to={paths.inventoryDetail(lot.food_item_id)}>
                    View item
                  </Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
