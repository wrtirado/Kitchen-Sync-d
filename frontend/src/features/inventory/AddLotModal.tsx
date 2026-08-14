import { FormEvent, useEffect, useMemo, useState } from "react";
import { ApiError } from "../../api/client";
import { flattenLocationTree } from "../locations/treeUtils";
import { useFoodItemsQuery } from "../food-items/hooks";
import { useLocationTreeQuery } from "../locations/hooks";
import { Modal } from "./Modal";
import { todayIso } from "./format";
import { useCreateLotMutation } from "./hooks";

export function AddLotModal({
  defaultFoodItemId,
  defaultUnit,
  onClose,
}: {
  defaultFoodItemId?: string;
  defaultUnit?: string;
  onClose: () => void;
}) {
  const itemsQuery = useFoodItemsQuery(false);
  const locationsQuery = useLocationTreeQuery(false);
  const mutation = useCreateLotMutation();
  const locationOptions = useMemo(
    () => flattenLocationTree(locationsQuery.data ?? []).filter((row) => row.active),
    [locationsQuery.data],
  );

  const [foodItemId, setFoodItemId] = useState(defaultFoodItemId ?? "");
  const [quantity, setQuantity] = useState("");
  const [cost, setCost] = useState("");
  const [unit, setUnit] = useState(defaultUnit ?? "");
  const [purchaseDate, setPurchaseDate] = useState(todayIso());
  const [expirationDate, setExpirationDate] = useState("");
  const [locationId, setLocationId] = useState("");
  const [store, setStore] = useState("");
  const [notes, setNotes] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (foodItemId || !itemsQuery.data?.length) return;
    setFoodItemId(itemsQuery.data[0].id);
    setUnit(itemsQuery.data[0].canonical_unit);
  }, [foodItemId, itemsQuery.data]);

  useEffect(() => {
    const selected = itemsQuery.data?.find((item) => item.id === foodItemId);
    if (selected) setUnit(selected.canonical_unit);
  }, [foodItemId, itemsQuery.data]);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    if (!foodItemId) {
      setError("Choose a food item");
      return;
    }
    try {
      await mutation.mutateAsync({
        food_item_id: foodItemId,
        original_quantity: quantity.trim(),
        total_purchase_cost: cost.trim() || "0",
        canonical_unit: unit,
        purchase_date: purchaseDate,
        expiration_date: expirationDate || null,
        storage_location_id: locationId || null,
        store: store.trim() || null,
        notes: notes.trim() || null,
      });
      onClose();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not add lot");
    }
  }

  return (
    <Modal title="Add purchase lot" onClose={onClose}>
      <form className="catalog-form" onSubmit={(event) => void onSubmit(event)}>
        <label>
          Food item
          <select
            value={foodItemId}
            onChange={(event) => setFoodItemId(event.target.value)}
            disabled={Boolean(defaultFoodItemId)}
          >
            {(itemsQuery.data ?? []).map((item) => (
              <option key={item.id} value={item.id}>
                {item.name} ({item.canonical_unit})
              </option>
            ))}
          </select>
        </label>
        <label>
          Quantity
          <input
            value={quantity}
            onChange={(event) => setQuantity(event.target.value)}
            inputMode="decimal"
            required
          />
        </label>
        <label>
          Total cost
          <input
            value={cost}
            onChange={(event) => setCost(event.target.value)}
            inputMode="decimal"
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
          Expiration date
          <input
            type="date"
            value={expirationDate}
            onChange={(event) => setExpirationDate(event.target.value)}
          />
        </label>
        <label>
          Location
          <select
            value={locationId}
            onChange={(event) => setLocationId(event.target.value)}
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
          Store
          <input
            value={store}
            onChange={(event) => setStore(event.target.value)}
          />
        </label>
        <label>
          Notes
          <textarea
            value={notes}
            onChange={(event) => setNotes(event.target.value)}
          />
        </label>
        {error && <p className="form-error">{error}</p>}
        <button
          type="submit"
          className="primary-button"
          disabled={mutation.isPending}
        >
          {mutation.isPending ? "Saving…" : "Add lot"}
        </button>
      </form>
    </Modal>
  );
}
