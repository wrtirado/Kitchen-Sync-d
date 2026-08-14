import { FormEvent, useState } from "react";
import { ApiError } from "../../api/client";
import { copy } from "../../utils/copy";
import type { InventoryAdjustment } from "../../types/api";
import { FifoBreakdownTable, Modal } from "./Modal";
import { usePostAdjustmentMutation } from "./hooks";

export function AdjustModal({
  foodItemId,
  canonicalUnit,
  onClose,
}: {
  foodItemId: string;
  canonicalUnit: string;
  onClose: () => void;
}) {
  const mutation = usePostAdjustmentMutation();
  const [quantity, setQuantity] = useState("");
  const [direction, setDirection] = useState<"increase" | "decrease">("increase");
  const [reason, setReason] = useState("Correction");
  const [notes, setNotes] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<InventoryAdjustment | null>(null);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    const abs = quantity.trim();
    if (!abs || Number(abs) === 0) {
      setError(copy.nonzeroQty);
      return;
    }
    const signed = direction === "increase" ? abs : `-${abs.replace(/^-/, "")}`;
    try {
      const payload = await mutation.mutateAsync({
        food_item_id: foodItemId,
        quantity_delta: signed,
        canonical_unit: canonicalUnit,
        reason: reason.trim() || "Correction",
        notes: notes.trim() || null,
      });
      setResult(payload);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Adjustment failed");
    }
  }

  return (
    <Modal title="Adjust inventory" onClose={onClose}>
      {result ? (
        <div>
          <p className="status">
            Updated. Actual is now {result.actual} {canonicalUnit}.
          </p>
          {result.quantity_delta.startsWith("-") && (
            <FifoBreakdownTable rows={result.fifo_breakdown} />
          )}
          <button type="button" className="primary-button" onClick={onClose}>
            Done
          </button>
        </div>
      ) : (
        <form className="catalog-form" onSubmit={(event) => void onSubmit(event)}>
          <label>
            Direction
            <select
              value={direction}
              onChange={(event) =>
                setDirection(event.target.value as "increase" | "decrease")
              }
            >
              <option value="increase">Increase</option>
              <option value="decrease">Decrease</option>
            </select>
          </label>
          <label>
            Quantity ({canonicalUnit})
            <input
              value={quantity}
              onChange={(event) => setQuantity(event.target.value)}
              inputMode="decimal"
              required
            />
          </label>
          <label>
            Reason
            <input
              value={reason}
              onChange={(event) => setReason(event.target.value)}
              required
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
            {mutation.isPending ? "Saving…" : "Save adjustment"}
          </button>
        </form>
      )}
    </Modal>
  );
}
