import { FormEvent, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { ApiError } from "../../api/client";
import { EmptyState } from "../../components/EmptyState";
import { paths } from "../../routes/paths";
import { copy } from "../../utils/copy";
import type { ShoppingListItem } from "../../types/api";
import { useFoodItemsQuery } from "../food-items/hooks";
import { formatQty } from "../inventory/format";
import {
  useCreateManualShoppingItemMutation,
  useDeleteShoppingListItemMutation,
  useShoppingListQuery,
  useUpdateShoppingListItemMutation,
} from "./hooks";

export function ShoppingListPage() {
  const listQuery = useShoppingListQuery();
  const itemsQuery = useFoodItemsQuery(false);
  const createMutation = useCreateManualShoppingItemMutation();
  const updateMutation = useUpdateShoppingListItemMutation();
  const deleteMutation = useDeleteShoppingListItemMutation();

  const [foodItemId, setFoodItemId] = useState("");
  const [qty, setQty] = useState("");
  const [unit, setUnit] = useState("");
  const [notes, setNotes] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editQty, setEditQty] = useState("");
  const [editNotes, setEditNotes] = useState("");

  const catalog = itemsQuery.data ?? [];
  const items = listQuery.data?.items ?? [];
  const selected = useMemo(
    () => catalog.find((row) => row.id === foodItemId),
    [catalog, foodItemId],
  );

  async function onAdd(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    if (!foodItemId) {
      setError(copy.pickFoodItem);
      return;
    }
    if (!qty.trim() || Number(qty) <= 0) {
      setError(copy.qtyPositive);
      return;
    }
    try {
      await createMutation.mutateAsync({
        food_item_id: foodItemId,
        required_quantity: qty.trim(),
        unit: unit || selected?.canonical_unit || "",
        notes: notes.trim() || null,
      });
      setFoodItemId("");
      setQty("");
      setUnit("");
      setNotes("");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not add item");
    }
  }

  async function onToggle(item: ShoppingListItem) {
    setError(null);
    try {
      await updateMutation.mutateAsync({
        id: item.id,
        payload: { checked: !item.checked },
      });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not update checked");
    }
  }

  async function onSaveEdit(item: ShoppingListItem) {
    setError(null);
    try {
      await updateMutation.mutateAsync({
        id: item.id,
        payload: {
          required_quantity: editQty.trim(),
          notes: editNotes.trim() || null,
        },
      });
      setEditingId(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not update item");
    }
  }

  async function onDelete(id: string) {
    setError(null);
    try {
      await deleteMutation.mutateAsync(id);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not delete item");
    }
  }

  return (
    <section className="page catalog-page">
      <div className="page-header-row">
        <div>
          <p className="brand-kicker">Shopping</p>
          <h2>Active list</h2>
          <p className="lede">
            Meal-plan shortfalls land here automatically. Checkoff is UX only —
            recording a grocery trip is what creates inventory.
          </p>
        </div>
        <Link
          className="primary-button"
          to={`${paths.groceryTripNew}?from=shopping`}
        >
          Record trip from list
        </Link>
      </div>

      {listQuery.isPending && <p className="status">Loading shopping list…</p>}
      {listQuery.isError && (
        <p className="status">
          <strong data-status="error">Could not load shopping list.</strong>
        </p>
      )}

      <form className="catalog-form inline-add-form" onSubmit={onAdd}>
        <h3>Add manual item</h3>
        <div className="inline-add-row">
          <label>
            Food item
            <select
              value={foodItemId}
              onChange={(event) => {
                const id = event.target.value;
                const item = catalog.find((row) => row.id === id);
                setFoodItemId(id);
                setUnit(item?.canonical_unit ?? "");
              }}
            >
              <option value="">Select…</option>
              {catalog.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.name}
                </option>
              ))}
            </select>
          </label>
          <label>
            Qty
            <input
              inputMode="decimal"
              value={qty}
              onChange={(event) => setQty(event.target.value)}
            />
          </label>
          <label>
            Unit
            <input
              value={unit}
              onChange={(event) => setUnit(event.target.value)}
              placeholder="canonical if blank"
            />
          </label>
          <label>
            Notes
            <input
              value={notes}
              onChange={(event) => setNotes(event.target.value)}
            />
          </label>
          <button
            type="submit"
            className="primary-button"
            disabled={createMutation.isPending}
          >
            Add
          </button>
        </div>
      </form>

      {error && <p className="form-error">{error}</p>}

      {listQuery.isSuccess && items.length === 0 && (
        <EmptyState
          title="Nothing to buy"
          explanation={copy.shoppingHint}
          actionTo={paths.mealPlan}
          actionLabel="Plan meal"
        />
      )}

      {listQuery.isSuccess && items.length > 0 && (
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th scope="col">Got it</th>
                <th scope="col">Item</th>
                <th scope="col">Need</th>
                <th scope="col">Source</th>
                <th scope="col">Notes</th>
                <th scope="col">Actions</th>
              </tr>
            </thead>
            <tbody>
              {items.map((item) => (
                <tr
                  key={item.id}
                  className={item.checked ? "shopping-row-checked" : undefined}
                >
                  <td>
                    <label className="checkbox-row">
                      <input
                        type="checkbox"
                        checked={item.checked}
                        onChange={() => void onToggle(item)}
                      />
                    </label>
                  </td>
                  <td>{item.food_item_name}</td>
                  <td>
                    {editingId === item.id &&
                    item.source_type === "MANUAL" ? (
                      <input
                        inputMode="decimal"
                        value={editQty}
                        onChange={(event) => setEditQty(event.target.value)}
                      />
                    ) : (
                      <>
                        {formatQty(item.required_quantity)}{" "}
                        <code>{item.unit}</code>
                      </>
                    )}
                  </td>
                  <td>
                    <span
                      className={
                        item.source_type === "MEAL_PLAN_DERIVED"
                          ? "pill pill-ok"
                          : "pill pill-muted"
                      }
                    >
                      {item.source_type === "MEAL_PLAN_DERIVED"
                        ? "Shortfall"
                        : "Manual"}
                    </span>
                  </td>
                  <td>
                    {editingId === item.id &&
                    item.source_type === "MANUAL" ? (
                      <input
                        value={editNotes}
                        onChange={(event) => setEditNotes(event.target.value)}
                      />
                    ) : (
                      item.notes ?? "—"
                    )}
                  </td>
                  <td>
                    {item.source_type === "MANUAL" &&
                      (editingId === item.id ? (
                        <div className="action-row">
                          <button
                            type="button"
                            className="primary-button"
                            onClick={() => void onSaveEdit(item)}
                          >
                            Save
                          </button>
                          <button
                            type="button"
                            className="ghost-button"
                            onClick={() => setEditingId(null)}
                          >
                            Cancel
                          </button>
                        </div>
                      ) : (
                        <div className="action-row">
                          <button
                            type="button"
                            className="ghost-button"
                            onClick={() => {
                              setEditingId(item.id);
                              setEditQty(item.required_quantity);
                              setEditNotes(item.notes ?? "");
                            }}
                          >
                            Edit
                          </button>
                          <button
                            type="button"
                            className="ghost-button"
                            onClick={() => void onDelete(item.id)}
                          >
                            Delete
                          </button>
                        </div>
                      ))}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
