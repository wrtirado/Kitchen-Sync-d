import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { EmptyState } from "../../components/EmptyState";
import { paths } from "../../routes/paths";
import { flattenLocationTree } from "../locations/treeUtils";
import { useLocationTreeQuery } from "../locations/hooks";
import { AddLotModal } from "./AddLotModal";
import { formatMoney, formatQty } from "./format";
import { useExpiringSoonQuery, useInventoryQuery } from "./hooks";

export function InventoryListPage() {
  const [locationId, setLocationId] = useState("");
  const [sort, setSort] = useState("name");
  const [addOpen, setAddOpen] = useState(false);
  const listQuery = useInventoryQuery({
    sort,
    storageLocationId: locationId || undefined,
  });
  const expiringQuery = useExpiringSoonQuery();
  const locationsQuery = useLocationTreeQuery(false);
  const locationOptions = useMemo(
    () => flattenLocationTree(locationsQuery.data ?? []).filter((row) => row.active),
    [locationsQuery.data],
  );

  return (
    <section className="page catalog-page">
      <div className="page-header-row">
        <div>
          <p className="brand-kicker">Inventory</p>
          <h2>Stock</h2>
          <p className="lede">
            Aggregate actual, allocated, available, and value. Drill into lots
            for FIFO cost and expiration.
          </p>
          {listQuery.isSuccess && (
            <p className="status">
              Current Inventory Value:{" "}
              <strong>{formatMoney(listQuery.data.total_value)}</strong>
            </p>
          )}
        </div>
        <div className="action-row">
          <button
            type="button"
            className="primary-button"
            onClick={() => setAddOpen(true)}
          >
            Add lot
          </button>
        </div>
      </div>

      <div className="action-row inventory-filters">
        <label className="inline-select-label">
          Location
          <select
            value={locationId}
            onChange={(event) => setLocationId(event.target.value)}
          >
            <option value="">All locations</option>
            {locationOptions.map((location) => (
              <option key={location.id} value={location.id}>
                {location.label}
              </option>
            ))}
          </select>
        </label>
        <label className="inline-select-label">
          Sort
          <select value={sort} onChange={(event) => setSort(event.target.value)}>
            <option value="name">Name</option>
            <option value="actual">Actual</option>
            <option value="value">Value</option>
            <option value="last_purchase_date">Last purchase</option>
          </select>
        </label>
      </div>

      {expiringQuery.isSuccess && expiringQuery.data.items.length > 0 && (
        <div className="manage-section">
          <h3>Use soon</h3>
          <ul className="manage-list">
            {expiringQuery.data.items.map((group) => (
              <li key={group.food_item_id} className="manage-row">
                <div className="manage-row-main">
                  <Link to={paths.inventoryDetail(group.food_item_id)}>
                    {group.food_item_name}
                  </Link>
                  <p className="manage-meta">
                    {group.lots.length} lot
                    {group.lots.length === 1 ? "" : "s"} expiring
                    {group.lots[0]?.expiration_date
                      ? ` from ${group.lots[0].expiration_date}`
                      : ""}
                  </p>
                </div>
              </li>
            ))}
          </ul>
        </div>
      )}

      {listQuery.isPending && <p className="status">Loading inventory…</p>}
      {listQuery.isError && (
        <p className="status">
          <strong data-status="error">Could not load inventory.</strong>
        </p>
      )}
      {listQuery.isSuccess && listQuery.data.items.length === 0 && (
        <EmptyState
          title="No stock yet"
          explanation="Actual remaining lots show up here after a grocery trip or added purchase."
          actionTo={paths.groceryTripNew}
          actionLabel="Add purchase"
        />
      )}

      {listQuery.isSuccess && listQuery.data.items.length > 0 && (
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th scope="col">Item</th>
                <th scope="col">Actual</th>
                <th scope="col">Allocated</th>
                <th scope="col">Available</th>
                <th scope="col">Shortfall</th>
                <th scope="col">Value</th>
                <th scope="col">Locations</th>
              </tr>
            </thead>
            <tbody>
              {listQuery.data.items.map((row) => (
                <tr key={row.food_item_id}>
                  <td>
                    <Link to={paths.inventoryDetail(row.food_item_id)}>
                      {row.name}
                    </Link>
                    <p className="manage-meta">
                      {row.category_name} · {row.canonical_unit}
                    </p>
                  </td>
                  <td>
                    {formatQty(row.actual)} {row.canonical_unit}
                  </td>
                  <td>{formatQty(row.allocated)}</td>
                  <td>{formatQty(row.available)}</td>
                  <td>{formatQty(row.shortfall)}</td>
                  <td>{formatMoney(row.value)}</td>
                  <td>
                    {row.locations.length
                      ? row.locations.map((loc) => loc.name).join(", ")
                      : "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {addOpen && <AddLotModal onClose={() => setAddOpen(false)} />}
    </section>
  );
}
