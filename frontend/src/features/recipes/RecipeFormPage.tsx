import { FormEvent, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ApiError } from "../../api/client";
import { paths } from "../../routes/paths";
import { useFoodItemsQuery, useUnitCatalogQuery } from "../food-items/hooks";
import {
  IngredientDraft,
  RecipeIngredientEditor,
} from "./RecipeIngredientEditor";
import {
  useCreateRecipeMutation,
  useRecipeQuery,
  useUpdateRecipeMutation,
} from "./hooks";

type Mode = "create" | "edit";

function newDraft(): IngredientDraft {
  return {
    key: crypto.randomUUID(),
    food_item_id: "",
    food_item_name: "",
    canonical_unit: "",
    quantity: "",
    unit: "",
    notes: "",
    unitError: null,
  };
}

export function RecipeFormPage({ mode }: { mode: Mode }) {
  const navigate = useNavigate();
  const { recipeId } = useParams<{ recipeId: string }>();
  const isEdit = mode === "edit";
  const recipeQuery = useRecipeQuery(isEdit ? recipeId : undefined);
  const foodItemsQuery = useFoodItemsQuery(false);
  const unitsQuery = useUnitCatalogQuery();
  const createMutation = useCreateRecipeMutation();
  const updateMutation = useUpdateRecipeMutation(recipeId ?? "");

  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [instructions, setInstructions] = useState("");
  const [active, setActive] = useState(true);
  const [ingredients, setIngredients] = useState<IngredientDraft[]>([newDraft()]);
  const [nameError, setNameError] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);

  useEffect(() => {
    if (!recipeQuery.data || !isEdit) return;
    const recipe = recipeQuery.data;
    setName(recipe.name);
    setDescription(recipe.description ?? "");
    setInstructions(recipe.instructions ?? "");
    setActive(recipe.active);
    setIngredients(
      recipe.ingredients.length
        ? recipe.ingredients.map((row) => ({
            key: row.id,
            id: row.id,
            food_item_id: row.food_item_id,
            food_item_name: row.food_item_name,
            canonical_unit: row.canonical_unit,
            quantity: row.quantity,
            unit: row.unit,
            notes: row.notes ?? "",
            unitError: null,
          }))
        : [newDraft()],
    );
  }, [recipeQuery.data, isEdit]);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setFormError(null);
    setNameError(null);

    const trimmed = name.trim();
    if (!trimmed) {
      setNameError("Name is required");
      return;
    }

    const filled = ingredients.filter((row) => row.food_item_id || row.quantity);
    for (const row of filled) {
      if (!row.food_item_id) {
        setFormError("Each ingredient needs a canonical food item.");
        return;
      }
      if (!row.quantity || Number(row.quantity) <= 0) {
        setFormError("Each ingredient needs a quantity greater than zero.");
        return;
      }
      if (!row.unit) {
        setFormError("Each ingredient needs a compatible unit.");
        return;
      }
      if (row.unitError) {
        setFormError(row.unitError);
        return;
      }
    }

    const payloadIngredients = filled.map((row, index) => ({
      id: row.id,
      food_item_id: row.food_item_id,
      quantity: row.quantity,
      unit: row.unit,
      notes: row.notes.trim() || null,
      sort_order: index,
    }));

    try {
      if (isEdit && recipeId) {
        const saved = await updateMutation.mutateAsync({
          name: trimmed,
          description: description.trim() || null,
          instructions: instructions.trim() || null,
          active,
          ingredients: payloadIngredients,
        });
        navigate(paths.recipeDetail(saved.id));
        return;
      }
      const created = await createMutation.mutateAsync({
        name: trimmed,
        description: description.trim() || null,
        instructions: instructions.trim() || null,
        active,
        ingredients: payloadIngredients,
      });
      navigate(paths.recipeDetail(created.id));
    } catch (error) {
      setFormError(
        error instanceof ApiError ? error.message : "Could not save recipe",
      );
    }
  }

  const pending = createMutation.isPending || updateMutation.isPending;

  return (
    <section className="page catalog-page">
      <p className="brand-kicker">Recipe template</p>
      <h2>{isEdit ? "Edit recipe" : "Create recipe"}</h2>
      <p className="lede">
        Templates are definitions only. Saving does not allocate or consume
        inventory.
      </p>

      {isEdit && recipeQuery.isPending && <p className="status">Loading recipe…</p>}
      {isEdit && recipeQuery.isError && (
        <p className="status">
          <strong data-status="error">Could not load recipe.</strong>
        </p>
      )}

      {(!isEdit || recipeQuery.isSuccess) && (
        <form className="catalog-form catalog-form-wide" onSubmit={(event) => void onSubmit(event)}>
          <label>
            Name
            <input
              value={name}
              onChange={(event) => setName(event.target.value)}
              disabled={pending}
            />
            {nameError && <span className="field-error">{nameError}</span>}
          </label>
          <label>
            Description
            <textarea
              value={description}
              rows={2}
              onChange={(event) => setDescription(event.target.value)}
              disabled={pending}
            />
          </label>
          <label>
            Instructions
            <textarea
              value={instructions}
              rows={5}
              onChange={(event) => setInstructions(event.target.value)}
              disabled={pending}
            />
          </label>
          <label className="checkbox-row">
            <input
              type="checkbox"
              checked={active}
              onChange={(event) => setActive(event.target.checked)}
              disabled={pending}
            />
            Active
          </label>

          <h3>Ingredients</h3>
          {ingredients.map((draft, index) => (
            <RecipeIngredientEditor
              key={draft.key}
              draft={draft}
              foodItems={foodItemsQuery.data ?? []}
              catalog={unitsQuery.data}
              disabled={pending}
              onChange={(next) => {
                setIngredients((rows) =>
                  rows.map((row, rowIndex) => (rowIndex === index ? next : row)),
                );
              }}
              onRemove={() => {
                setIngredients((rows) =>
                  rows.length === 1 ? [newDraft()] : rows.filter((_, rowIndex) => rowIndex !== index),
                );
              }}
            />
          ))}
          <button
            type="button"
            className="ghost-button"
            disabled={pending}
            onClick={() => setIngredients((rows) => [...rows, newDraft()])}
          >
            Add ingredient
          </button>

          {formError && (
            <p className="status">
              <strong data-status="error">{formError}</strong>
            </p>
          )}
          <div className="action-row">
            <button className="primary-button" type="submit" disabled={pending}>
              {pending ? "Saving…" : "Save template"}
            </button>
            <Link className="ghost-button" to={isEdit && recipeId ? paths.recipeDetail(recipeId) : paths.recipes}>
              Cancel
            </Link>
          </div>
        </form>
      )}
    </section>
  );
}
