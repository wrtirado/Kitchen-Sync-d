import { FormEvent, useEffect, useState } from "react";
import { ApiError } from "../../api/client";
import type { FoodItem } from "../../types/api";
import { useCreateFoodItemMutation } from "../food-items/hooks";
import { Modal } from "../inventory/Modal";
import { useCategoriesQuery, useUnitCatalogQuery } from "../food-items/hooks";

export function InlineFoodItemPanel({
  onCreated,
  onClose,
}: {
  onCreated: (item: FoodItem) => void;
  onClose: () => void;
}) {
  const categoriesQuery = useCategoriesQuery(false);
  const unitsQuery = useUnitCatalogQuery();
  const createMutation = useCreateFoodItemMutation();
  const [name, setName] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [canonicalUnit, setCanonicalUnit] = useState("");
  const [nameError, setNameError] = useState<string | null>(null);
  const [categoryError, setCategoryError] = useState<string | null>(null);
  const [unitError, setUnitError] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);

  useEffect(() => {
    if (categoryId || !categoriesQuery.data?.length) return;
    setCategoryId(categoriesQuery.data[0].id);
  }, [categoriesQuery.data, categoryId]);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setNameError(null);
    setCategoryError(null);
    setUnitError(null);
    setFormError(null);

    const trimmed = name.trim();
    if (!trimmed) {
      setNameError("Name is required");
      return;
    }
    if (!categoryId) {
      setCategoryError("Choose a category");
      return;
    }
    if (!canonicalUnit) {
      setUnitError("Choose a canonical unit");
      return;
    }

    try {
      const item = await createMutation.mutateAsync({
        name: trimmed,
        category_id: categoryId,
        canonical_unit: canonicalUnit,
      });
      onCreated(item);
    } catch (error) {
      setFormError(
        error instanceof ApiError ? error.message : "Could not create food item",
      );
    }
  }

  return (
    <Modal title="Create food item" onClose={onClose}>
      <form className="catalog-form" onSubmit={(event) => void onSubmit(event)}>
        <label>
          Name
          <input
            autoFocus
            value={name}
            onChange={(event) => setName(event.target.value)}
            disabled={createMutation.isPending}
          />
          {nameError && <span className="field-error">{nameError}</span>}
        </label>
        <label>
          Category
          <select
            value={categoryId}
            onChange={(event) => setCategoryId(event.target.value)}
            disabled={createMutation.isPending}
          >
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
            value={canonicalUnit}
            onChange={(event) => setCanonicalUnit(event.target.value)}
            disabled={createMutation.isPending}
          >
            <option value="">Select a unit</option>
            {(unitsQuery.data?.units ?? []).map((unit) => (
              <option key={unit} value={unit}>
                {unit}
              </option>
            ))}
          </select>
          {unitError && <span className="field-error">{unitError}</span>}
        </label>
        {formError && <p className="form-error">{formError}</p>}
        <div className="action-row">
          <button type="button" className="ghost-button" onClick={onClose}>
            Cancel
          </button>
          <button
            type="submit"
            className="primary-button"
            disabled={createMutation.isPending}
          >
            {createMutation.isPending ? "Creating…" : "Save item"}
          </button>
        </div>
      </form>
    </Modal>
  );
}
