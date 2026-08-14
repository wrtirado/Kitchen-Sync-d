import { Link } from "react-router-dom";
import { ApiError } from "../../api/client";
import { EmptyState } from "../../components/EmptyState";
import { paths } from "../../routes/paths";
import { formatMoney } from "../inventory/format";
import { useGroceryTripsQuery } from "./hooks";

export function GroceryTripListPage() {
  const listQuery = useGroceryTripsQuery();

  return (
    <section className="page catalog-page">
      <div className="page-header-row">
        <div>
          <p className="brand-kicker">Grocery trips</p>
          <h2>History</h2>
          <p className="lede">
            Household purchases recorded into FIFO lots. Open a trip to audit
            what was created.
          </p>
        </div>
        <Link className="primary-button" to={paths.groceryTripNew}>
          Record trip
        </Link>
      </div>

      {listQuery.isPending && <p className="status">Loading trips…</p>}
      {listQuery.isError && (
        <p className="status">
          <strong data-status="error">
            {listQuery.error instanceof ApiError && listQuery.error.status === 403
              ? "You cannot view trips for this household."
              : "Could not load grocery trips."}
          </strong>{" "}
          <button type="button" className="ghost-button" onClick={() => void listQuery.refetch()}>
            Retry
          </button>
        </p>
      )}
      {listQuery.isSuccess && listQuery.data.items.length === 0 && (
        <EmptyState
          title="No trips yet"
          explanation="Record a store run to create FIFO lots. Checkoff on the shopping list is not a purchase."
          actionTo={paths.groceryTripNew}
          actionLabel="Record trip"
        />
      )}
      {listQuery.isSuccess && listQuery.data.items.length > 0 && (
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th scope="col">Date</th>
                <th scope="col">Store</th>
                <th scope="col">Lines</th>
                <th scope="col">Total</th>
              </tr>
            </thead>
            <tbody>
              {listQuery.data.items.map((trip) => (
                <tr key={trip.id}>
                  <td>
                    <Link to={paths.groceryTripDetail(trip.id)}>
                      {trip.purchase_date}
                    </Link>
                  </td>
                  <td>{trip.store}</td>
                  <td>{trip.line_count}</td>
                  <td>{formatMoney(trip.total_cost)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
