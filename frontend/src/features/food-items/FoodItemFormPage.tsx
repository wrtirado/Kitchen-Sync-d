import { FormEvent, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ApiError, getFieldError } from "../../api/client";
import { paths } from "../../routes/paths";
import {
  useCategoriesQuery,
  useCreateFoodItemMutation,
  useFoodItemQuery,
  useUnitCatalogQuery,
  useUpdateFoodItemMutation,
  useValidateCanonicalUnitMutation,
} from "./hooks";

type Mode = "create" | "edit";

export function FoodItemFormPage({ mode }: { mode: Mode }) {
  const navigate = useNavigate();
  const { foodItemId } = useParams<{ foodItemId: string }>();
  const isEdit = mode === "edit";

  const itemQuery = useFoodItemQuery(isEdit ? foodItemId : undefined);
  const categoriesQuery = useCategoriesQuery(false);
  const unitsQuery = useUnitCatalogQuery();
  const createMutation = useCreateFoodItemMutation();
  const updateMutation = useUpdateFoodItemMutation(foodItemId ?? "");
  const validateUnitMutation = useValidateCanonicalUnitMutation();

  const [name, setName] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [canonicalUnit, setCanonicalUnit] = useState("");
  const [notes, setNotes] = useState("");
  const [active, setActive] = useState(true);
  const [unitError, setUnitError] = useState<string | null>(null);
  const [nameError, setNameError] = useState<string | null>(null);
  const [categoryError, setCategoryError] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);

  useEffect(() => {
    if (!itemQuery.data || !isEdit) return;
    setName(itemQuery.data.name);
    setCategoryId(itemQuery.data.category_id);
    setCanonicalUnit(itemQuery.data.canonical_unit);
    setNotes(itemQuery.data.notes ?? "");
    setActive(itemQuery.data.active);
  }, [itemQuery.data, isEdit]);

  useEffect(() => {
    if (categoryId || !categoriesQuery.data?.length) return;
    setCategoryId(categoriesQuery.data[0].id);
  }, [categoriesQuery.data, categoryId]);

  async function validateUnitInline(nextUnit: string) {
    if (!nextUnit.trim()) {
      setUnitError("Choose a canonical unit for this food item.");
      return false;
    }
    try {
      const result = await validateUnitMutation.mutateAsync(nextUnit);
      if (!result.ok) {
        setUnitError(result.reason ?? "Invalid canonical unit");
        return false;
      }
      if (result.unit && result.unit !== nextUnit) {
        setCanonicalUnit(result.unit);
      }
      setUnitError(null);
      return true;
    } catch {
      setUnitError("Unable to validate unit right now.");
      return false;
    }
  }

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setFormError(null);
    setNameError(null);
    setCategoryError(null);

    const trimmedName = name.trim();
    if (!trimmedName) {
      setNameError("Name is required");
      return;
    }
    if (!categoryId) {
      setCategoryError("Choose a category");
      return;
    }
    const unitOk = await validateUnitInline(canonicalUnit);
    if (!unitOk) return;

    const payload = {
      name: trimmedName,
      category_id: categoryId,
      canonical_unit: canonicalUnit.trim(),
      notes: notes.trim() ? notes.trim() : null,
      active,
    };

    try {
      if (isEdit) {
        if (!foodItemId) return;
        const updated = await updateMutation.mutateAsync(payload);
        navigate(paths.foodItemDetail(updated.id));
      } else {
        const created = await createMutation.mutateAsync(payload);
        navigate(paths.foodItemDetail(created.id));
      }
    } catch (error) {
      const unitFieldError = getFieldError(error, "canonical_unit");
      const categoryFieldError = getFieldError(error, "category_id");
      const nameFieldError = getFieldError(error, "name");
      if (unitFieldError) setUnitError(unitFieldError);
      if (categoryFieldError) setCategoryError(categoryFieldError);
      if (nameFieldError) setNameError(nameFieldError);
      if (!unitFieldError && !categoryFieldError && !nameFieldError) {
        setFormError(
          error instanceof ApiError ? error.message : "Unable to save food item",
        );
      }
    }
  }

  const saving = createMutation.isPending || updateMutation.isPending;
  const unitOptions = unitsQuery.data?.units ?? [];

  if (isEdit && itemQuery.isPending) {
    return (
      <section className="page">
        <p className="status">Loading food item…</p>
      </section>
    );
  }

  if (isEdit && itemQuery.isError) {
    return (
      <section className="page">
        <p className="status">
          <strong data-status="error">Food item not found.</strong>
        </p>
        <Link className="ghost-button" to={paths.foodItems}>
          Back to list
        </Link>
      </section>
    );
  }

  return (
    <section className="page catalog-page">
      <p className="brand-kicker">Catalog</p>
      <h2>{isEdit ? "Edit food item" : "Add food item"}</h2>
      <p className="lede">
        Pick a seeded category and a canonical inventory unit. Same-family
        conversions come later; density conversions are never allowed.
      </p>

      <form className="catalog-form" onSubmit={(event) => void onSubmit(event)} noValidate>
        <label>
          Name
          <input
            name="name"
            value={name}
            onChange={(event) => setName(event.target.value)}
            disabled={saving}
            required
          />
          {nameError && <span className="field-error">{nameError}</span>}
        </label>

        <label>
          Category
          <select
            name="category_id"
            value={categoryId}
            onChange={(event) => setCategoryId(event.target.value)}
            disabled={saving || categoriesQuery.isPending}
            required
          >
            {categoriesQuery.isPending && <option value="">Loading…</option>}
            {categoriesQuery.data?.map((category) => (
              <option key={category.id} value={category.id}>
                {category.name}
              </option>
            ))}
          </select>
          {categoryError && <span className="field-error">{categoryError}</span>}
        </label>

        <label>
          Canonical unit
          <select
            name="canonical_unit"
            value={canonicalUnit}
            onChange={(event) => {
              const next = event.target.value;
              setCanonicalUnit(next);
              void validateUnitInline(next);
            }}
            onBlur={() => void validateUnitInline(canonicalUnit)}
            disabled={saving || unitsQuery.isPending}
            required
          >
            <option value="">Select a unit</option>
            {unitOptions.map((unit) => (
              <option key={unit} value={unit}>
                {unit}
              </option>
            ))}
          </select>
          {unitError && <span className="field-error">{unitError}</span>}
        </label>

        <label>
          Notes
          <textarea
            name="notes"
            rows={3}
            value={notes}
            onChange={(event) => setNotes(event.target.value)}
            disabled={saving}
            placeholder="Optional"
          />
        </label>

        <label className="checkbox-row">
          <input
            type="checkbox"
            checked={active}
            onChange={(event) => setActive(event.target.checked)}
            disabled={saving}
          />
          Active
        </label>

        {formError && <p className="form-error">{formError}</p>}

        <div className="action-row">
          <Link
            className="ghost-button"
            to={
              isEdit && foodItemId
                ? paths.foodItemDetail(foodItemId)
                : paths.foodItems
            }
          >
            Cancel
          </Link>
          <button type="submit" className="primary-button" disabled={saving}>
            {saving ? "Saving…" : isEdit ? "Save changes" : "Create food item"}
          </button>
        </div>
      </form>
    </section>
  );
}
