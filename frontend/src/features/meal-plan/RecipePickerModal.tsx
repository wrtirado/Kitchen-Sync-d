import { useState } from "react";
import { Link } from "react-router-dom";
import { useRecipesQuery } from "../recipes/hooks";
import type { MealPlanWeekBudget, MealType } from "../../types/api";
import { MEAL_LABELS } from "./dates";
import { useCreateMealPlanInstanceMutation } from "./hooks";
import { formatMoney } from "../inventory/format";
import { paths } from "../../routes/paths";

export function RecipePickerModal({
  date,
  mealType,
  slotOccupied,
  budget,
  onClose,
}: {
  date: string;
  mealType: MealType;
  slotOccupied: boolean;
  budget: MealPlanWeekBudget;
  onClose: () => void;
}) {
  const recipesQuery = useRecipesQuery(false);
  const createInstance = useCreateMealPlanInstanceMutation();
  const [error, setError] = useState<string | null>(null);
  const recipes = (recipesQuery.data?.items ?? []).filter((row) => row.active);

  return (
    <div className="modal-backdrop" role="presentation" onClick={onClose}>
      <div
        className="modal-card"
        role="dialog"
        aria-labelledby="recipe-picker-title"
        onClick={(event) => event.stopPropagation()}
      >
        <h3 id="recipe-picker-title">Plan {MEAL_LABELS[mealType]}</h3>
        <p className="lede">
          {date} · choosing a template clones it into this slot. Planning
          reserves conceptually and does not consume stock.
        </p>
        <PickerBudgetBanner budget={budget} slotOccupied={slotOccupied} />
        {recipesQuery.isPending && <p className="status">Loading recipes…</p>}
        {recipesQuery.isSuccess && recipes.length === 0 && (
          <p className="status">No active recipes. Create a template first.</p>
        )}
        {error && (
          <p className="status">
            <strong data-status="error">{error}</strong>
          </p>
        )}
        <ul className="manage-list">
          {recipes.map((recipe) => (
            <li key={recipe.id} className="manage-row">
              <div className="manage-row-main">
                <strong>{recipe.name}</strong>
                <span>
                  {recipe.ingredient_count} ingredient
                  {recipe.ingredient_count === 1 ? "" : "s"}
                  {recipe.estimated_total_cost
                    ? ` · ${formatMoney(recipe.estimated_total_cost)}`
                    : " · no reliable price"}
                </span>
              </div>
              <button
                type="button"
                className="primary-button"
                disabled={createInstance.isPending}
                onClick={() => {
                  setError(null);
                  void createInstance
                    .mutateAsync({
                      recipe_id: recipe.id,
                      planned_date: date,
                      meal_type: mealType,
                    })
                    .then(() => onClose())
                    .catch(() => setError("Could not create planned meal."));
                }}
              >
                Add
              </button>
            </li>
          ))}
        </ul>
        <div className="action-row">
          <button type="button" className="ghost-button" onClick={onClose}>
            Cancel
          </button>
        </div>
      </div>
    </div>
  );
}

function PickerBudgetBanner({
  budget,
  slotOccupied,
}: {
  budget: MealPlanWeekBudget;
  slotOccupied: boolean;
}) {
  if (budget.weekly_budget == null) {
    return (
      <p className="status">
        Set a <Link to={paths.budget}>weekly food budget</Link> to see a target
        price per remaining meal.
      </p>
    );
  }
  if (budget.remaining_meals === 0) {
    return (
      <p className="status">
        No empty slots left this week. This meal is extra
        {budget.remaining != null
          ? ` and still counts against ${formatMoney(budget.remaining)} remaining`
          : ""}
        .
      </p>
    );
  }
  const extraNote = slotOccupied
    ? " This slot already has a meal; the target is for remaining empty slots."
    : "";
  return (
    <p className="status">
      To stay on budget, remaining meals should average{" "}
      <strong>
        {budget.target_per_meal
          ? formatMoney(budget.target_per_meal)
          : "—"}
      </strong>
      {budget.remaining != null
        ? ` (${formatMoney(budget.remaining)} left across ${budget.remaining_meals} empty slots)`
        : ""}
      .{extraNote}
    </p>
  );
}
