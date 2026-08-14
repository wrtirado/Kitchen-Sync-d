import type { FoodItem, UnitCatalog } from "../../types/api";

export type IngredientDraft = {
  key: string;
  id?: string;
  food_item_id: string;
  food_item_name: string;
  canonical_unit: string;
  quantity: string;
  unit: string;
  notes: string;
  unitError: string | null;
};

export function compatibleUnitsFor(
  catalog: UnitCatalog | undefined,
  canonicalUnit: string,
): string[] {
  if (!catalog || !canonicalUnit) return [];
  for (const units of Object.values(catalog.by_family)) {
    if (units.includes(canonicalUnit)) return units;
  }
  return [canonicalUnit];
}

export function RecipeIngredientEditor({
  draft,
  foodItems,
  catalog,
  disabled,
  onChange,
  onRemove,
}: {
  draft: IngredientDraft;
  foodItems: FoodItem[];
  catalog: UnitCatalog | undefined;
  disabled?: boolean;
  onChange: (next: IngredientDraft) => void;
  onRemove: () => void;
}) {
  const query = draft.food_item_name;
  const matches = query.trim()
    ? foodItems
        .filter((item) => item.active)
        .filter((item) =>
          item.name.toLowerCase().includes(query.trim().toLowerCase()),
        )
        .slice(0, 8)
    : [];
  const showSuggestions =
    !draft.food_item_id && query.trim().length > 0 && matches.length >= 0;
  const units = compatibleUnitsFor(catalog, draft.canonical_unit);

  return (
    <fieldset className="trip-line">
      <legend>Ingredient</legend>
      <label className="typeahead">
        Food item
        <input
          value={draft.food_item_name}
          placeholder="Search canonical items"
          disabled={disabled}
          onChange={(event) => {
            onChange({
              ...draft,
              food_item_id: "",
              food_item_name: event.target.value,
              canonical_unit: "",
              unit: "",
              unitError: null,
            });
          }}
        />
        {showSuggestions && (
          <ul className="typeahead-list">
            {matches.length === 0 && (
              <li className="typeahead-empty">No matching canonical items</li>
            )}
            {matches.map((item) => (
              <li key={item.id}>
                <button
                  type="button"
                  disabled={disabled}
                  onClick={() => {
                    const nextUnits = compatibleUnitsFor(catalog, item.canonical_unit);
                    const unit = nextUnits.includes(draft.unit)
                      ? draft.unit
                      : item.canonical_unit;
                    onChange({
                      ...draft,
                      food_item_id: item.id,
                      food_item_name: item.name,
                      canonical_unit: item.canonical_unit,
                      unit,
                      unitError: null,
                    });
                  }}
                >
                  {item.name} <code>{item.canonical_unit}</code>
                </button>
              </li>
            ))}
          </ul>
        )}
      </label>
      <div className="ingredient-row">
        <label>
          Quantity
          <input
            inputMode="decimal"
            value={draft.quantity}
            disabled={disabled}
            onChange={(event) =>
              onChange({ ...draft, quantity: event.target.value })
            }
          />
        </label>
        <label>
          Unit
          <select
            value={draft.unit}
            disabled={disabled || !draft.canonical_unit}
            onChange={(event) => {
              const unit = event.target.value;
              const ok = !units.length || units.includes(unit);
              onChange({
                ...draft,
                unit,
                unitError: ok
                  ? null
                  : "Incompatible unit for this food item",
              });
            }}
          >
            {!draft.canonical_unit && <option value="">Select a food item</option>}
            {units.map((unit) => (
              <option key={unit} value={unit}>
                {unit}
              </option>
            ))}
          </select>
          {draft.unitError && (
            <span className="field-error">{draft.unitError}</span>
          )}
        </label>
      </div>
      <label>
        Notes
        <input
          value={draft.notes}
          disabled={disabled}
          onChange={(event) => onChange({ ...draft, notes: event.target.value })}
        />
      </label>
      <button type="button" className="ghost-button" onClick={onRemove} disabled={disabled}>
        Remove
      </button>
    </fieldset>
  );
}
