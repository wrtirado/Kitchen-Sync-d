import { FormEvent, useEffect, useState } from "react";
import { ApiError } from "../../api/client";
import {
  useHouseholdBudgetQuery,
  useUpdateHouseholdBudgetMutation,
} from "./hooks";

export function BudgetPage() {
  const query = useHouseholdBudgetQuery();
  const updateMutation = useUpdateHouseholdBudgetMutation();
  const [amount, setAmount] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    if (!query.data) return;
    setAmount(
      query.data.weekly_food_budget == null ? "" : query.data.weekly_food_budget,
    );
  }, [query.data]);

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setSaved(false);
    const trimmed = amount.trim();
    const weekly_food_budget = trimmed === "" ? null : trimmed;
    void updateMutation
      .mutateAsync({ weekly_food_budget })
      .then(() => setSaved(true))
      .catch((err: unknown) => {
        setError(
          err instanceof ApiError
            ? err.message
            : "Could not save the weekly budget.",
        );
      });
  }

  return (
    <section className="page catalog-page">
      <div className="page-header-row">
        <div>
          <p className="brand-kicker">Budget</p>
          <h2>Weekly food budget</h2>
          <p className="lede">
            This amount is spent by meals you plan and cook — not by grocery
            trips. Leave blank if you have not set a target yet.
          </p>
        </div>
      </div>

      {query.isPending && <p className="status">Loading budget…</p>}
      {query.isError && (
        <p className="status">
          <strong data-status="error">Could not load the weekly budget.</strong>
        </p>
      )}

      {query.isSuccess && (
        <form className="catalog-form" onSubmit={onSubmit} noValidate>
          <label>
            Weekly home-cooked food budget (USD)
            <input
              name="weekly_food_budget"
              type="number"
              min="0"
              step="0.01"
              inputMode="decimal"
              value={amount}
              onChange={(event) => {
                setAmount(event.target.value);
                setSaved(false);
              }}
              disabled={updateMutation.isPending}
            />
          </label>
          {error && <p className="form-error">{error}</p>}
          {saved && <p className="status">Saved.</p>}
          <button
            type="submit"
            className="primary-button"
            disabled={updateMutation.isPending}
          >
            {updateMutation.isPending ? "Saving…" : "Save budget"}
          </button>
        </form>
      )}
    </section>
  );
}
