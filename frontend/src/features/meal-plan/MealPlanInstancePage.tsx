import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ApiError } from "../../api/client";
import { paths } from "../../routes/paths";
import { useFoodItemsQuery, useUnitCatalogQuery } from "../food-items/hooks";
import { formatQty } from "../inventory/format";
import {
  RecipeIngredientEditor,
  type IngredientDraft,
} from "../recipes/RecipeIngredientEditor";
import { MEAL_LABELS, MEAL_TYPES } from "./dates";
import {
  useCancelMealPlanInstanceMutation,
  useCookMealMutation,
  useCorrectMealMutation,
  useMealPlanInstanceQuery,
  useUpdateMealPlanInstanceMutation,
} from "./hooks";
import type { IngredientDeficiency, MealType } from "../../types/api";

type CookDraft = {
  food_item_id: string;
  food_item_name: string;
  planned_quantity: string;
  quantity: string;
  unit: string;
  canonical_unit: string;
};

function cloneCookDraft(instance: {
  ingredients: {
    food_item_id: string;
    food_item_name: string;
    quantity: string;
    unit: string;
    canonical_unit: string;
  }[];
}): CookDraft[] {
  return instance.ingredients.map((row) => ({
    food_item_id: row.food_item_id,
    food_item_name: row.food_item_name,
    planned_quantity: row.quantity,
    quantity: row.quantity,
    unit: row.unit,
    canonical_unit: row.canonical_unit,
  }));
}

function draftFromInstance(instance: {
  ingredients: {
    id: string;
    food_item_id: string;
    food_item_name: string;
    canonical_unit: string;
    quantity: string;
    unit: string;
    notes: string | null;
  }[];
}): IngredientDraft[] {
  return instance.ingredients.map((row, index) => ({
    key: row.id || String(index),
    id: row.id,
    food_item_id: row.food_item_id,
    food_item_name: row.food_item_name,
    canonical_unit: row.canonical_unit,
    quantity: row.quantity,
    unit: row.unit,
    notes: row.notes ?? "",
    unitError: null,
  }));
}

function parseDeficiencies(error: unknown): IngredientDeficiency[] {
  if (!(error instanceof ApiError)) return [];
  const detail = error.body?.detail;
  if (typeof detail !== "object" || detail === null || Array.isArray(detail)) {
    return [];
  }
  const deficiencies = (detail as { deficiencies?: IngredientDeficiency[] })
    .deficiencies;
  return Array.isArray(deficiencies) ? deficiencies : [];
}

export function MealPlanInstancePage() {
  const { instanceId } = useParams<{ instanceId: string }>();
  const navigate = useNavigate();
  const instanceQuery = useMealPlanInstanceQuery(instanceId);
  const instance = instanceQuery.data;
  const update = useUpdateMealPlanInstanceMutation(instanceId ?? "");
  const cancel = useCancelMealPlanInstanceMutation();
  const cook = useCookMealMutation(instanceId ?? "");
  const correct = useCorrectMealMutation(instanceId ?? "");
  const foodItemsQuery = useFoodItemsQuery(true);
  const catalogQuery = useUnitCatalogQuery();
  const [draft, setDraft] = useState<IngredientDraft[]>([]);
  const [cookDraft, setCookDraft] = useState<CookDraft[]>([]);
  const [plannedDate, setPlannedDate] = useState("");
  const [mealType, setMealType] = useState<MealType>("DINNER");
  const [error, setError] = useState<string | null>(null);
  const [deficiencies, setDeficiencies] = useState<IngredientDeficiency[]>([]);
  const [actualCost, setActualCost] = useState<string | null>(null);

  useEffect(() => {
    if (!instance) return;
    setDraft(draftFromInstance(instance));
    setCookDraft(cloneCookDraft(instance));
    setPlannedDate(instance.planned_date);
    setMealType(instance.meal_type);
  }, [instance]);

  const editable = instance?.status === "PLANNED";
  const cooked = instance?.status === "COOKED";
  const foodItems = foodItemsQuery.data ?? [];

  const estimatedNote = useMemo(() => {
    const changed = cookDraft.some(
      (row) => row.quantity !== row.planned_quantity,
    );
    return changed
      ? "Adjusted quantities will be issued at cook time. Actual cost is FIFO, not this draft."
      : "Actual cost is calculated from FIFO lots when you mark cooked.";
  }, [cookDraft]);

  return (
    <section className="page catalog-page">
      <p className="brand-kicker">
        {cooked ? "Cooked meal" : "Planned meal"}
      </p>
      {instanceQuery.isPending && <p className="status">Loading instance…</p>}
      {instanceQuery.isError && (
        <p className="status">
          <strong data-status="error">
            {instanceQuery.error instanceof ApiError &&
            instanceQuery.error.status === 404
              ? "Planned meal not found."
              : "Could not load planned meal."}
          </strong>
        </p>
      )}
      {instance && (
        <>
          <div className="page-header-row">
            <div>
              <h2>{instance.name_snapshot}</h2>
              <p className="lede">
                Snapshot cloned from the recipe template. Editing the snapshot
                does not consume inventory. Mark Cooked issues FIFO lots.
              </p>
            </div>
            <div className="action-row">
              <Link className="ghost-button" to={paths.mealPlan}>
                Back to planner
              </Link>
              <Link className="ghost-button" to={paths.cookedMeals}>
                Cooked history
              </Link>
              {editable && (
                <button
                  type="button"
                  className="ghost-button"
                  disabled={cancel.isPending}
                  onClick={() => {
                    if (
                      !window.confirm(
                        "Cancel this planned meal and release its allocations?",
                      )
                    ) {
                      return;
                    }
                    void cancel.mutateAsync(instance.id).then(() => {
                      navigate(paths.mealPlan);
                    });
                  }}
                >
                  Cancel meal
                </button>
              )}
            </div>
          </div>

          <dl className="detail-grid">
            <div>
              <dt>Status</dt>
              <dd>
                <span
                  className={
                    instance.status === "PLANNED" ? "pill pill-ok" : "pill pill-muted"
                  }
                >
                  {instance.status}
                </span>
              </dd>
            </div>
            <div>
              <dt>Date</dt>
              <dd>
                {editable ? (
                  <input
                    type="date"
                    value={plannedDate}
                    onChange={(event) => setPlannedDate(event.target.value)}
                  />
                ) : (
                  instance.planned_date
                )}
              </dd>
            </div>
            <div>
              <dt>Meal</dt>
              <dd>
                {editable ? (
                  <select
                    value={mealType}
                    onChange={(event) =>
                      setMealType(event.target.value as MealType)
                    }
                  >
                    {MEAL_TYPES.map((type) => (
                      <option key={type} value={type}>
                        {MEAL_LABELS[type]}
                      </option>
                    ))}
                  </select>
                ) : (
                  MEAL_LABELS[instance.meal_type]
                )}
              </dd>
            </div>
            {instance.cooked_at && (
              <div>
                <dt>Cooked at</dt>
                <dd>{new Date(instance.cooked_at).toLocaleString()}</dd>
              </div>
            )}
            {actualCost && (
              <div>
                <dt>Actual cost</dt>
                <dd>${actualCost}</dd>
              </div>
            )}
          </dl>

          {editable && (
            <div className="manage-section">
              <h3>Pre-cook draft</h3>
              <p className="status">{estimatedNote}</p>
              <div className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th scope="col">Item</th>
                      <th scope="col">Planned</th>
                      <th scope="col">Adjusted</th>
                    </tr>
                  </thead>
                  <tbody>
                    {cookDraft.map((row, index) => (
                      <tr key={`${row.food_item_id}-${index}`}>
                        <td>{row.food_item_name}</td>
                        <td>
                          {formatQty(row.planned_quantity)} {row.unit}
                        </td>
                        <td>
                          <input
                            inputMode="decimal"
                            value={row.quantity}
                            aria-label={`Adjusted quantity for ${row.food_item_name}`}
                            onChange={(event) => {
                              const copy = [...cookDraft];
                              copy[index] = {
                                ...row,
                                quantity: event.target.value,
                              };
                              setCookDraft(copy);
                            }}
                          />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {deficiencies.length > 0 && (
                <div className="status">
                  <strong data-status="error">Missing stock</strong>
                  <ul>
                    {deficiencies.map((row) => (
                      <li key={row.food_item_id}>
                        {row.food_item_name}: need {formatQty(row.requested)}{" "}
                        {row.unit}, have {formatQty(row.available)}, short{" "}
                        {formatQty(row.shortfall)}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
              <div className="action-row">
                <button
                  type="button"
                  className="primary-button"
                  disabled={cook.isPending || deficiencies.length > 0 && cook.isPending}
                  onClick={() => {
                    setError(null);
                    setDeficiencies([]);
                    if (cookDraft.some((row) => !row.food_item_id || Number(row.quantity) <= 0)) {
                      setError("Every cook ingredient needs a positive quantity.");
                      return;
                    }
                    void cook
                      .mutateAsync(
                        cookDraft.map((row) => ({
                          food_item_id: row.food_item_id,
                          quantity: row.quantity,
                          unit: row.unit,
                        })),
                      )
                      .then((result) => {
                        setActualCost(result.total_actual_cost);
                        setDeficiencies([]);
                      })
                      .catch((err: unknown) => {
                        const missing = parseDeficiencies(err);
                        setDeficiencies(missing);
                        setError(
                          missing.length
                            ? "Not enough Actual inventory to cook this meal."
                            : "Could not mark cooked.",
                        );
                      });
                  }}
                >
                  Mark cooked
                </button>
              </div>
            </div>
          )}

          {cooked && (
            <div className="manage-section">
              <h3>Correct meal</h3>
              <p className="status">
                Corrections write compensating inventory transactions. Original
                cook history stays intact.
              </p>
              <div className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th scope="col">Item</th>
                      <th scope="col">Planned snapshot</th>
                      <th scope="col">Corrected qty</th>
                    </tr>
                  </thead>
                  <tbody>
                    {cookDraft.map((row, index) => (
                      <tr key={`${row.food_item_id}-c-${index}`}>
                        <td>{row.food_item_name}</td>
                        <td>
                          {formatQty(row.planned_quantity)} {row.unit}
                        </td>
                        <td>
                          <input
                            inputMode="decimal"
                            value={row.quantity}
                            onChange={(event) => {
                              const copy = [...cookDraft];
                              copy[index] = {
                                ...row,
                                quantity: event.target.value,
                              };
                              setCookDraft(copy);
                            }}
                          />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <button
                type="button"
                className="primary-button"
                disabled={correct.isPending}
                onClick={() => {
                  setError(null);
                  void correct
                    .mutateAsync(
                      cookDraft.map((row) => ({
                        food_item_id: row.food_item_id,
                        quantity: row.quantity,
                        unit: row.unit,
                      })),
                    )
                    .then((result) => {
                      setActualCost(result.total_actual_cost);
                    })
                    .catch(() => setError("Could not correct this cooked meal."));
                }}
              >
                Save correction
              </button>
              <p>
                <Link to={paths.cookedMealDetail(instance.id)}>
                  Open immutable history
                </Link>
              </p>
            </div>
          )}

          <div className="manage-section">
            <h3>Ingredients snapshot</h3>
            {!editable && (
              <p className="status">
                The planned snapshot is read-only after cook or cancel.
              </p>
            )}
            {editable
              ? draft.map((row, index) => (
                  <RecipeIngredientEditor
                    key={row.key}
                    draft={row}
                    foodItems={foodItems}
                    catalog={catalogQuery.data}
                    onChange={(next) => {
                      const copy = [...draft];
                      copy[index] = next;
                      setDraft(copy);
                    }}
                    onRemove={() => {
                      setDraft(draft.filter((_, i) => i !== index));
                    }}
                  />
                ))
              : instance.ingredients.map((row) => (
                  <p key={row.id} className="status">
                    {formatQty(row.quantity)} {row.unit} {row.food_item_name}
                    {row.notes ? ` · ${row.notes}` : ""}
                  </p>
                ))}
            {editable && (
              <div className="action-row">
                <button
                  type="button"
                  className="ghost-button"
                  onClick={() =>
                    setDraft([
                      ...draft,
                      {
                        key: `new-${draft.length}`,
                        food_item_id: "",
                        food_item_name: "",
                        canonical_unit: "",
                        quantity: "1",
                        unit: "",
                        notes: "",
                        unitError: null,
                      },
                    ])
                  }
                >
                  Add ingredient
                </button>
                <button
                  type="button"
                  className="primary-button"
                  disabled={update.isPending}
                  onClick={() => {
                    setError(null);
                    if (draft.some((row) => !row.food_item_id)) {
                      setError("Every ingredient needs a canonical food item.");
                      return;
                    }
                    void update
                      .mutateAsync({
                        planned_date: plannedDate,
                        meal_type: mealType,
                        ingredients: draft.map((row, index) => ({
                          id: row.id,
                          food_item_id: row.food_item_id,
                          quantity: row.quantity,
                          unit: row.unit,
                          notes: row.notes || null,
                          sort_order: index,
                        })),
                      })
                      .catch(() => setError("Could not save planned ingredients."));
                  }}
                >
                  Save snapshot
                </button>
              </div>
            )}
            {error && (
              <p className="status">
                <strong data-status="error">{error}</strong>
              </p>
            )}
          </div>

          <div className="manage-section">
            <h3>Allocation impact</h3>
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th scope="col">Item</th>
                    <th scope="col">Actual</th>
                    <th scope="col">Allocated</th>
                    <th scope="col">Available</th>
                    <th scope="col">Shortfall</th>
                  </tr>
                </thead>
                <tbody>
                  {instance.impact.map((row) => (
                    <tr key={row.food_item_id}>
                      <td>
                        <Link to={paths.inventoryDetail(row.food_item_id)}>
                          {row.food_item_name}
                        </Link>
                      </td>
                      <td>
                        {formatQty(row.actual)} {row.canonical_unit}
                      </td>
                      <td>{formatQty(row.allocated)}</td>
                      <td>{formatQty(row.available)}</td>
                      <td>{formatQty(row.shortfall)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </section>
  );
}
