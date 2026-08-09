import { FormEvent, useMemo, useState } from "react";
import { ApiError } from "../../api/client";
import type { FoodCategory } from "../../types/api";
import {
  useCreateCategoryMutation,
  useManageCategoriesQuery,
  useUpdateCategoryMutation,
} from "./hooks";

function sortCategories(categories: FoodCategory[]): FoodCategory[] {
  return [...categories].sort((a, b) => {
    if (a.sort_order !== b.sort_order) return a.sort_order - b.sort_order;
    return a.name.localeCompare(b.name);
  });
}

export function CategoryManagementPage() {
  const categoriesQuery = useManageCategoriesQuery();
  const createMutation = useCreateCategoryMutation();
  const updateMutation = useUpdateCategoryMutation();

  const [newName, setNewName] = useState("");
  const [addError, setAddError] = useState<string | null>(null);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editName, setEditName] = useState("");
  const [rowError, setRowError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);

  const categories = useMemo(
    () => sortCategories(categoriesQuery.data ?? []),
    [categoriesQuery.data],
  );
  const activeCategories = categories.filter((category) => category.active);
  const inactiveCategories = categories.filter((category) => !category.active);

  async function onAdd(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setAddError(null);
    const name = newName.trim();
    if (!name) {
      setAddError("Name is required");
      return;
    }
    try {
      await createMutation.mutateAsync({ name });
      setNewName("");
    } catch (error) {
      setAddError(
        error instanceof ApiError ? error.message : "Unable to add category",
      );
    }
  }

  function startRename(category: FoodCategory) {
    setEditingId(category.id);
    setEditName(category.name);
    setRowError(null);
  }

  async function saveRename(category: FoodCategory) {
    const name = editName.trim();
    if (!name) {
      setRowError("Name is required");
      return;
    }
    setBusyId(category.id);
    setRowError(null);
    try {
      await updateMutation.mutateAsync({
        id: category.id,
        payload: { name },
      });
      setEditingId(null);
    } catch (error) {
      setRowError(
        error instanceof ApiError ? error.message : "Unable to rename category",
      );
    } finally {
      setBusyId(null);
    }
  }

  async function setActive(category: FoodCategory, active: boolean) {
    setBusyId(category.id);
    setRowError(null);
    try {
      await updateMutation.mutateAsync({
        id: category.id,
        payload: { active },
      });
    } catch (error) {
      setRowError(
        error instanceof ApiError
          ? error.message
          : "Unable to update category status",
      );
    } finally {
      setBusyId(null);
    }
  }

  async function moveCategory(category: FoodCategory, direction: -1 | 1) {
    const list = activeCategories;
    const index = list.findIndex((item) => item.id === category.id);
    const swapWith = list[index + direction];
    if (!swapWith) return;

    setBusyId(category.id);
    setRowError(null);
    try {
      await updateMutation.mutateAsync({
        id: category.id,
        payload: { sort_order: swapWith.sort_order },
      });
      await updateMutation.mutateAsync({
        id: swapWith.id,
        payload: { sort_order: category.sort_order },
      });
    } catch (error) {
      setRowError(
        error instanceof ApiError ? error.message : "Unable to reorder category",
      );
    } finally {
      setBusyId(null);
    }
  }

  function renderRow(
    category: FoodCategory,
    options: { canMoveUp: boolean; canMoveDown: boolean; showReorder: boolean },
  ) {
    const isEditing = editingId === category.id;
    const isBusy = busyId === category.id || updateMutation.isPending;

    return (
      <li
        key={category.id}
        className={
          category.active ? "manage-row" : "manage-row manage-row-muted"
        }
      >
        <div className="manage-row-main">
          {isEditing ? (
            <input
              value={editName}
              onChange={(event) => setEditName(event.target.value)}
              disabled={isBusy}
              aria-label={`Rename ${category.name}`}
            />
          ) : (
            <div>
              <strong>{category.name}</strong>
              <p className="manage-meta">
                Sort {category.sort_order}
                {" · "}
                <span
                  className={
                    category.active ? "pill pill-ok" : "pill pill-muted"
                  }
                >
                  {category.active ? "Active" : "Inactive"}
                </span>
              </p>
            </div>
          )}
        </div>

        <div className="manage-row-actions">
          {options.showReorder && (
            <>
              <button
                type="button"
                className="ghost-button"
                disabled={!options.canMoveUp || isBusy}
                onClick={() => void moveCategory(category, -1)}
              >
                Up
              </button>
              <button
                type="button"
                className="ghost-button"
                disabled={!options.canMoveDown || isBusy}
                onClick={() => void moveCategory(category, 1)}
              >
                Down
              </button>
            </>
          )}

          {isEditing ? (
            <>
              <button
                type="button"
                className="primary-button"
                disabled={isBusy}
                onClick={() => void saveRename(category)}
              >
                Save
              </button>
              <button
                type="button"
                className="ghost-button"
                disabled={isBusy}
                onClick={() => setEditingId(null)}
              >
                Cancel
              </button>
            </>
          ) : (
            <button
              type="button"
              className="ghost-button"
              disabled={isBusy}
              onClick={() => startRename(category)}
            >
              Rename
            </button>
          )}

          {category.active ? (
            <button
              type="button"
              className="ghost-button"
              disabled={isBusy}
              onClick={() => void setActive(category, false)}
            >
              Deactivate
            </button>
          ) : (
            <button
              type="button"
              className="ghost-button"
              disabled={isBusy}
              onClick={() => void setActive(category, true)}
            >
              Reactivate
            </button>
          )}
        </div>
      </li>
    );
  }

  return (
    <section className="page catalog-page">
      <p className="brand-kicker">Catalog</p>
      <h2>Categories</h2>
      <p className="lede">
        Organizational labels for browsing and shopping grouping. Inactive
        categories stay editable here but drop out of food-item selectors.
      </p>

      <form className="catalog-form inline-add-form" onSubmit={onAdd}>
        <label>
          Add category
          <div className="inline-add-row">
            <input
              value={newName}
              onChange={(event) => setNewName(event.target.value)}
              placeholder="e.g. Spices"
              disabled={createMutation.isPending}
            />
            <button
              type="submit"
              className="primary-button"
              disabled={createMutation.isPending}
            >
              {createMutation.isPending ? "Adding…" : "Add"}
            </button>
          </div>
        </label>
        {addError && <p className="form-error">{addError}</p>}
      </form>

      {categoriesQuery.isPending && (
        <p className="status">Loading categories…</p>
      )}
      {categoriesQuery.isError && (
        <p className="status">
          <strong data-status="error">Could not load categories.</strong>
        </p>
      )}
      {rowError && <p className="form-error">{rowError}</p>}

      {categoriesQuery.isSuccess && (
        <>
          <section className="manage-section">
            <h3>Active</h3>
            {activeCategories.length === 0 ? (
              <p className="status">No active categories.</p>
            ) : (
              <ul className="manage-list">
                {activeCategories.map((category, index) =>
                  renderRow(category, {
                    showReorder: true,
                    canMoveUp: index > 0,
                    canMoveDown: index < activeCategories.length - 1,
                  }),
                )}
              </ul>
            )}
          </section>

          <section className="manage-section">
            <h3>Inactive</h3>
            {inactiveCategories.length === 0 ? (
              <p className="status">No inactive categories.</p>
            ) : (
              <ul className="manage-list">
                {inactiveCategories.map((category) =>
                  renderRow(category, {
                    showReorder: false,
                    canMoveUp: false,
                    canMoveDown: false,
                  }),
                )}
              </ul>
            )}
          </section>
        </>
      )}
    </section>
  );
}
