import { FormEvent, useState } from "react";
import { copy } from "../../utils/copy";
import { ApiError } from "../../api/client";
import type { InventoryWaste, WasteReason } from "../../types/api";
import { FifoBreakdownTable, Modal } from "./Modal";
import { usePostWasteMutation } from "./hooks";

const REASONS: WasteReason[] = [
  "Spoiled",
  "Discarded",
  "Giveaway",
  "Correction",
];

export function WasteModal({
  foodItemId,
  canonicalUnit,
  onClose,
}: {
  foodItemId: string;
  canonicalUnit: string;
  onClose: () => void;
}) {
  const mutation = usePostWasteMutation();
  const [quantity, setQuantity] = useState("");
  const [reason, setReason] = useState<WasteReason>("Spoiled");
  const [notes, setNotes] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<InventoryWaste | null>(null);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    if (!quantity.trim() || Number(quantity) <= 0) {
      setError(copy.qtyPositive);
      return;
    }
    try {
      const payload = await mutation.mutateAsync({
        food_item_id: foodItemId,
        quantity: quantity.trim(),
        canonical_unit: canonicalUnit,
        reason,
        notes: notes.trim() || null,
      });
      setResult(payload);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Waste recording failed");
    }
  }

  return (
    <Modal title="Record waste" onClose={onClose}>
      {result ? (
        <div>
          <p className="status">
            Removed {result.quantity} {canonicalUnit}. Cost wasted{" "}
            {result.cost_wasted}.
          </p>
          <FifoBreakdownTable rows={result.fifo_breakdown} />
          <button type="button" className="primary-button" onClick={onClose}>
            Done
          </button>
        </div>
      ) : (
        <form className="catalog-form" onSubmit={(event) => void onSubmit(event)}>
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
            <select
              value={reason}
              onChange={(event) => setReason(event.target.value as WasteReason)}
            >
              {REASONS.map((value) => (
                <option key={value} value={value}>
                  {value}
                </option>
              ))}
            </select>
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
            {mutation.isPending ? "Saving…" : "Record waste"}
          </button>
        </form>
      )}
    </Modal>
  );
}
