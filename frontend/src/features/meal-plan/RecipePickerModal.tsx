import { useState } from "react";
import { useRecipesQuery } from "../recipes/hooks";
import type { MealType } from "../../types/api";
import { MEAL_LABELS } from "./dates";
import { useCreateMealPlanInstanceMutation } from "./hooks";

export function RecipePickerModal({
  date,
  mealType,
  onClose,
}: {
  date: string;
  mealType: MealType;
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
