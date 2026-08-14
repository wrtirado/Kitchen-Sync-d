import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { paths } from "../../routes/paths";
import { AddLotModal } from "./AddLotModal";
import { AdjustModal } from "./AdjustModal";
import { WasteModal } from "./WasteModal";
import { formatMoney, formatQty } from "./format";
import { useInventoryDetailQuery } from "./hooks";

function expirationPill(status: string | null) {
  if (status === "expired") return "pill pill-danger";
  if (status === "expiring_soon") return "pill pill-warn";
  if (status === "ok") return "pill pill-ok";
  return "pill pill-muted";
}

export function InventoryDetailPage() {
  const { foodItemId } = useParams<{ foodItemId: string }>();
  const detailQuery = useInventoryDetailQuery(foodItemId);
  const [adjustOpen, setAdjustOpen] = useState(false);
  const [wasteOpen, setWasteOpen] = useState(false);
  const [addOpen, setAddOpen] = useState(false);

  return (
    <section className="page catalog-page">
      <p className="brand-kicker">Inventory</p>
      <div className="page-header-row">
        <div>
          <h2>{detailQuery.data?.name ?? "Item"}</h2>
          <p className="lede">
            Lot-level remaining quantity, unit cost, expiration, and history.
          </p>
        </div>
        <div className="action-row">
          <Link className="ghost-button" to={paths.inventory}>
            Back to inventory
          </Link>
          {detailQuery.isSuccess && (
            <>
              <button
                type="button"
                className="ghost-button"
                onClick={() => setAddOpen(true)}
              >
                Add lot
              </button>
              <button
                type="button"
                className="ghost-button"
                onClick={() => setAdjustOpen(true)}
              >
                Adjust
              </button>
              <button
                type="button"
                className="primary-button"
                onClick={() => setWasteOpen(true)}
              >
                Waste
              </button>
            </>
          )}
        </div>
      </div>

      {detailQuery.isPending && <p className="status">Loading…</p>}
      {detailQuery.isError && (
        <p className="status">
          <strong data-status="error">Inventory item not found.</strong>
        </p>
      )}

      {detailQuery.isSuccess && (
        <>
          <dl className="detail-grid">
            <div>
              <dt>Actual</dt>
              <dd>
                {formatQty(detailQuery.data.actual)}{" "}
                {detailQuery.data.canonical_unit}
              </dd>
            </div>
            <div>
              <dt>Allocated</dt>
              <dd>{formatQty(detailQuery.data.allocated)}</dd>
            </div>
            <div>
              <dt>Available</dt>
              <dd>{formatQty(detailQuery.data.available)}</dd>
            </div>
            <div>
              <dt>Shortfall</dt>
              <dd>{formatQty(detailQuery.data.shortfall)}</dd>
            </div>
            <div>
              <dt>Value</dt>
              <dd>{formatMoney(detailQuery.data.value)}</dd>
            </div>
            <div>
              <dt>Locations</dt>
              <dd>
                {detailQuery.data.locations.length
                  ? detailQuery.data.locations.map((loc) => loc.name).join(", ")
                  : "—"}
              </dd>
            </div>
          </dl>

          <div className="manage-section">
            <h3>Lots</h3>
            {detailQuery.data.lots.length === 0 ? (
              <p className="status">No lots recorded.</p>
            ) : (
              <div className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th scope="col">Purchased</th>
                      <th scope="col">Remaining</th>
                      <th scope="col">Unit cost</th>
                      <th scope="col">Expires</th>
                      <th scope="col">Location</th>
                    </tr>
                  </thead>
                  <tbody>
                    {detailQuery.data.lots.map((lot) => (
                      <tr key={lot.id}>
                        <td>{lot.purchase_date}</td>
                        <td>
                          {formatQty(lot.remaining_quantity)} /{" "}
                          {formatQty(lot.original_quantity)}{" "}
                          {lot.canonical_unit}
                        </td>
                        <td>{formatMoney(lot.unit_cost)}</td>
                        <td>
                          <span className={expirationPill(lot.expiration_status)}>
                            {lot.expiration_date ?? "None"}
                          </span>
                          {lot.days_until_expiration != null && (
                            <p className="manage-meta">
                              {lot.days_until_expiration}d
                            </p>
                          )}
                        </td>
                        <td>{lot.storage_location?.name ?? "—"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          <div className="manage-section">
            <h3>Transactions</h3>
            {detailQuery.data.recent_transactions.length === 0 ? (
              <p className="status">No history yet.</p>
            ) : (
              <div className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th scope="col">When</th>
                      <th scope="col">Type</th>
                      <th scope="col">Qty</th>
                      <th scope="col">Cost</th>
                      <th scope="col">Reason</th>
                    </tr>
                  </thead>
                  <tbody>
                    {detailQuery.data.recent_transactions.map((txn) => (
                      <tr key={txn.id}>
                        <td>{new Date(txn.created_at).toLocaleString()}</td>
                        <td>{txn.transaction_type}</td>
                        <td>{txn.quantity_delta}</td>
                        <td>{formatMoney(txn.cost_delta)}</td>
                        <td>{txn.reason ?? "—"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      )}

      {adjustOpen && foodItemId && detailQuery.data && (
        <AdjustModal
          foodItemId={foodItemId}
          canonicalUnit={detailQuery.data.canonical_unit}
          onClose={() => setAdjustOpen(false)}
        />
      )}
      {wasteOpen && foodItemId && detailQuery.data && (
        <WasteModal
          foodItemId={foodItemId}
          canonicalUnit={detailQuery.data.canonical_unit}
          onClose={() => setWasteOpen(false)}
        />
      )}
      {addOpen && foodItemId && detailQuery.data && (
        <AddLotModal
          defaultFoodItemId={foodItemId}
          defaultUnit={detailQuery.data.canonical_unit}
          onClose={() => setAddOpen(false)}
        />
      )}
    </section>
  );
}
