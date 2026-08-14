import { FormEvent, useEffect, useMemo, useRef, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { ApiError } from "../../api/client";
import { paths } from "../../routes/paths";
import type { FoodItem, PurchaseLineCreate } from "../../types/api";
import { useFoodItemsQuery } from "../food-items/hooks";
import { flattenLocationTree } from "../locations/treeUtils";
import { useLocationTreeQuery } from "../locations/hooks";
import { formatMoney } from "../inventory/format";
import { todayIso } from "../inventory/format";
import { InlineFoodItemPanel } from "./InlineFoodItemPanel";
import { useCreateGroceryTripMutation } from "./hooks";
import { useShoppingPrefillTripQuery } from "../shopping/hooks";

type DraftLine = {
  key: string;
  foodItemId: string;
  qty: string;
  price: string;
  unit: string;
  locationId: string;
  expiration: string;
};

function emptyLine(): DraftLine {
  return {
    key: crypto.randomUUID(),
    foodItemId: "",
    qty: "",
    price: "",
    unit: "",
    locationId: "",
    expiration: "",
  };
}

function isStub(line: DraftLine): boolean {
  return (
    !line.foodItemId &&
    !line.qty.trim() &&
    !line.price.trim() &&
    !line.expiration &&
    !line.locationId
  );
}

export function GroceryTripEntryPage() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const fromShopping = searchParams.get("from") === "shopping";
  const itemsQuery = useFoodItemsQuery(false);
  const locationsQuery = useLocationTreeQuery(false);
  const mutation = useCreateGroceryTripMutation();
  const prefillQuery = useShoppingPrefillTripQuery(fromShopping);
  const locationOptions = useMemo(
    () => flattenLocationTree(locationsQuery.data ?? []).filter((row) => row.active),
    [locationsQuery.data],
  );

  const [store, setStore] = useState("");
  const [purchaseDate, setPurchaseDate] = useState(todayIso());
  const [notes, setNotes] = useState("");
  const [lines, setLines] = useState<DraftLine[]>([emptyLine()]);
  const [reviewing, setReviewing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [creatingForKey, setCreatingForKey] = useState<string | null>(null);
  const [prefilled, setPrefilled] = useState(false);
  const lineRefs = useRef<Record<string, HTMLSelectElement | null>>({});

  const items = itemsQuery.data ?? [];

  useEffect(() => {
    if (!fromShopping || prefilled || !prefillQuery.data) return;
    const mapped = prefillQuery.data.items.map((row) => ({
      key: crypto.randomUUID(),
      foodItemId: row.food_item_id,
      qty: row.planned_qty,
      price: "",
      unit: row.unit,
      locationId: "",
      expiration: "",
    }));
    setLines(mapped.length > 0 ? mapped : [emptyLine()]);
    setPrefilled(true);
  }, [fromShopping, prefillQuery.data, prefilled]);

  function patchLine(key: string, patch: Partial<DraftLine>) {
    setLines((current) =>
      current.map((line) => (line.key === key ? { ...line, ...patch } : line)),
    );
  }

  function onFoodItemChange(key: string, foodItemId: string) {
    const item = items.find((row) => row.id === foodItemId);
    patchLine(key, {
      foodItemId,
      unit: item?.canonical_unit ?? "",
    });
  }

  const filledLines = lines.filter((line) => !isStub(line));
  const displayTotal = filledLines.reduce((sum, line) => {
    const n = Number(line.price);
    return sum + (Number.isFinite(n) ? n : 0);
  }, 0);

  function toPayloadLines(): PurchaseLineCreate[] {
    return [
      {},
      ...filledLines.map((line) => ({
        food_item_id: line.foodItemId || null,
        actual_qty: line.qty.trim(),
        actual_total_price: line.price.trim(),
        quantity_unit: line.unit || null,
        storage_location_id: line.locationId || null,
        expiration_date: line.expiration || null,
      })),
    ];
  }

  function onReview(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    if (!store.trim()) {
      setError("Store is required");
      return;
    }
    if (!purchaseDate) {
      setError("Purchase date is required");
      return;
    }
    if (filledLines.length === 0) {
      setError("Add at least one purchase line");
      return;
    }
    for (const line of filledLines) {
      if (!line.foodItemId) {
        setError("Every line needs a food item (create one inline if needed)");
        return;
      }
      if (!line.qty.trim() || Number(line.qty) <= 0) {
        setError("Quantities must be greater than zero");
        return;
      }
      if (!line.price.trim() || Number(line.price) <= 0) {
        setError("Totals must be greater than zero");
        return;
      }
    }
    setReviewing(true);
  }

  async function onConfirm() {
    setError(null);
    try {
      const trip = await mutation.mutateAsync({
        store: store.trim(),
        purchase_date: purchaseDate,
        notes: notes.trim() || null,
        purchase_lines: toPayloadLines(),
        prefill_source: fromShopping ? "shopping_list" : null,
      });
      navigate(paths.groceryTripDetail(trip.id));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not record trip");
      setReviewing(false);
    }
  }

  function onCreatedItem(key: string, item: FoodItem) {
    patchLine(key, { foodItemId: item.id, unit: item.canonical_unit });
    setCreatingForKey(null);
    queueMicrotask(() => lineRefs.current[key]?.focus());
  }

  return (
    <section className="page catalog-page grocery-trip-page">
      <p className="brand-kicker">Grocery trips</p>
      <h2>Record grocery trip</h2>
      <p className="lede">
        {fromShopping
          ? "Seeded from the active shopping list. Enter actual qty, price, and location — prefill is not a purchase."
          : "Fast in-store entry. Add lines, review totals, then commit lots in one shot."}
      </p>

      {!reviewing ? (
        <form className="catalog-form" onSubmit={onReview}>
          <label>
            Store
            <input
              value={store}
              onChange={(event) => setStore(event.target.value)}
              autoComplete="off"
              required
            />
          </label>
          <label>
            Purchase date
            <input
              type="date"
              value={purchaseDate}
              onChange={(event) => setPurchaseDate(event.target.value)}
              required
            />
          </label>
          <label>
            Notes
            <textarea
              rows={2}
              value={notes}
              onChange={(event) => setNotes(event.target.value)}
              placeholder="Optional"
            />
          </label>

          <div className="manage-section">
            <h3>Purchases</h3>
            {lines.map((line, index) => (
              <fieldset key={line.key} className="trip-line">
                <legend>Line {index + 1}</legend>
                <label>
                  Food item
                  <select
                    ref={(node) => {
                      lineRefs.current[line.key] = node;
                    }}
                    value={line.foodItemId}
                    onChange={(event) =>
                      onFoodItemChange(line.key, event.target.value)
                    }
                  >
                    <option value="">Select…</option>
                    {items.map((item) => (
                      <option key={item.id} value={item.id}>
                        {item.name}
                      </option>
                    ))}
                  </select>
                </label>
                <button
                  type="button"
                  className="ghost-button"
                  onClick={() => setCreatingForKey(line.key)}
                >
                  Create new food item
                </button>
                <label>
                  Qty
                  <input
                    inputMode="decimal"
                    value={line.qty}
                    onChange={(event) =>
                      patchLine(line.key, { qty: event.target.value })
                    }
                  />
                </label>
                <label>
                  Unit
                  <input
                    value={line.unit}
                    onChange={(event) =>
                      patchLine(line.key, { unit: event.target.value })
                    }
                    placeholder="canonical if blank"
                  />
                </label>
                <label>
                  Total price
                  <input
                    inputMode="decimal"
                    value={line.price}
                    onChange={(event) =>
                      patchLine(line.key, { price: event.target.value })
                    }
                  />
                </label>
                <label>
                  Storage
                  <select
                    value={line.locationId}
                    onChange={(event) =>
                      patchLine(line.key, { locationId: event.target.value })
                    }
                  >
                    <option value="">None</option>
                    {locationOptions.map((location) => (
                      <option key={location.id} value={location.id}>
                        {location.label}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Expiration
                  <input
                    type="date"
                    value={line.expiration}
                    onChange={(event) =>
                      patchLine(line.key, { expiration: event.target.value })
                    }
                  />
                </label>
                {lines.length > 1 && (
                  <button
                    type="button"
                    className="ghost-button"
                    onClick={() =>
                      setLines((current) =>
                        current.filter((row) => row.key !== line.key),
                      )
                    }
                  >
                    Remove line
                  </button>
                )}
              </fieldset>
            ))}
            <button
              type="button"
              className="ghost-button"
              onClick={() => setLines((current) => [...current, emptyLine()])}
            >
              Add purchase
            </button>
          </div>

          <p className="manage-meta">
            Running total: {formatMoney(String(displayTotal))}
          </p>
          {error && <p className="form-error">{error}</p>}
          <div className="action-row">
            <Link className="ghost-button" to={paths.groceryTrips}>
              Cancel
            </Link>
            <button type="submit" className="primary-button">
              Review trip
            </button>
          </div>
        </form>
      ) : (
        <div className="trip-summary">
          <h3>Confirm trip</h3>
          <p>
            {store} · {purchaseDate}
            {notes.trim() ? ` · ${notes.trim()}` : ""}
          </p>
          <ul className="manage-list">
            {filledLines.map((line) => {
              const item = items.find((row) => row.id === line.foodItemId);
              return (
                <li key={line.key} className="manage-row">
                  <div className="manage-row-main">
                    <strong>{item?.name ?? "Item"}</strong>
                    <p className="manage-meta">
                      {line.qty} {line.unit || item?.canonical_unit} ·{" "}
                      {formatMoney(line.price)}
                    </p>
                  </div>
                </li>
              );
            })}
          </ul>
          <p>
            <strong>Total {formatMoney(String(displayTotal))}</strong>
          </p>
          {error && <p className="form-error">{error}</p>}
          <div className="action-row">
            <button
              type="button"
              className="ghost-button"
              onClick={() => setReviewing(false)}
              disabled={mutation.isPending}
            >
              Back to edit
            </button>
            <button
              type="button"
              className="primary-button"
              onClick={() => void onConfirm()}
              disabled={mutation.isPending}
            >
              {mutation.isPending ? "Recording…" : "Record trip"}
            </button>
          </div>
        </div>
      )}

      {creatingForKey && (
        <InlineFoodItemPanel
          onClose={() => setCreatingForKey(null)}
          onCreated={(item) => onCreatedItem(creatingForKey, item)}
        />
      )}
    </section>
  );
}
