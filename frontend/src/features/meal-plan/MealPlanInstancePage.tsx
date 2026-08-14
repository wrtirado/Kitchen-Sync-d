import { useEffect, useState } from "react";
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
  useMealPlanInstanceQuery,
  useUpdateMealPlanInstanceMutation,
} from "./hooks";
import type { MealType } from "../../types/api";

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

export function MealPlanInstancePage() {
  const { instanceId } = useParams<{ instanceId: string }>();
  const navigate = useNavigate();
  const instanceQuery = useMealPlanInstanceQuery(instanceId);
  const instance = instanceQuery.data;
  const update = useUpdateMealPlanInstanceMutation(instanceId ?? "");
  const cancel = useCancelMealPlanInstanceMutation();
  const foodItemsQuery = useFoodItemsQuery(true);
  const catalogQuery = useUnitCatalogQuery();
  const [draft, setDraft] = useState<IngredientDraft[]>([]);
  const [plannedDate, setPlannedDate] = useState("");
  const [mealType, setMealType] = useState<MealType>("DINNER");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!instance) return;
    setDraft(draftFromInstance(instance));
    setPlannedDate(instance.planned_date);
    setMealType(instance.meal_type);
  }, [instance]);

  const editable = instance?.status === "PLANNED";
  const foodItems = foodItemsQuery.data ?? [];

  return (
    <section className="page catalog-page">
      <p className="brand-kicker">Planned meal</p>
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
                Snapshot cloned from the recipe template. Editing here does not
                change the template or consume inventory lots.
              </p>
            </div>
            <div className="action-row">
              <Link className="ghost-button" to={paths.mealPlan}>
                Back to planner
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
          </dl>

          <div className="manage-section">
            <h3>Ingredients</h3>
            {!editable && (
              <p className="status">
                Cooked or cancelled meals are read-only in this phase.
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
                  Save changes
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
