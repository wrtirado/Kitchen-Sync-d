import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { ApiError } from "../../api/client";
import { EmptyState } from "../../components/EmptyState";
import { paths } from "../../routes/paths";
import { formatMoney, formatQty } from "../inventory/format";
import { todayIso } from "../inventory/format";
import {
  addDays,
  formatDayHeading,
  MEAL_LABELS,
  MEAL_TYPES,
  startOfWeek,
} from "./dates";
import { useMealPlanWeekQuery } from "./hooks";
import { MealSlotCard } from "./MealSlotCard";
import { RecipePickerModal } from "./RecipePickerModal";
import type { MealType } from "../../types/api";

export function MealPlanPage() {
  const [weekStart, setWeekStart] = useState(() => startOfWeek());
  const weekQuery = useMealPlanWeekQuery(weekStart);
  const [picker, setPicker] = useState<{
    date: string;
    mealType: MealType;
    slotOccupied: boolean;
  } | null>(null);

  const weekLabel = useMemo(() => {
    if (!weekQuery.data) return formatDayHeading(weekStart);
    return `${formatDayHeading(weekQuery.data.week_start)} – ${formatDayHeading(weekQuery.data.week_end)}`;
  }, [weekQuery.data, weekStart]);

  return (
    <section className="page catalog-page">
      <div className="page-header-row">
        <div>
          <p className="brand-kicker">Meal plan</p>
          <h2>Weekly planner</h2>
          <p className="lede">
            Drop a recipe into a slot to reserve ingredients conceptually.
            Planning does not consume stock or create inventory transactions.
            Mark cooked from a planned instance to issue FIFO lots.
          </p>
        </div>
        <div className="action-row">
          <button
            type="button"
            className="ghost-button"
            onClick={() => setWeekStart(addDays(weekStart, -7))}
          >
            Previous
          </button>
          <button
            type="button"
            className="ghost-button"
            onClick={() => setWeekStart(startOfWeek(new Date()))}
          >
            This week
          </button>
          <button
            type="button"
            className="ghost-button"
            onClick={() => setWeekStart(addDays(weekStart, 7))}
          >
            Next
          </button>
        </div>
      </div>

      {weekQuery.isSuccess && weekQuery.data.budget && (
        <div className="metric-grid">
          <div className="metric-card">
            <p className="brand-kicker">This week</p>
            <h3>Food budget</h3>
            {weekQuery.data.budget.weekly_budget == null ? (
              <p className="lede">
                No weekly budget set.{" "}
                <Link to={paths.budget}>Set one</Link> to track planned meals
                against a target.
              </p>
            ) : (
              <>
                <p className="metric-value">
                  {formatMoney(weekQuery.data.budget.remaining ?? "0")} left
                </p>
                <p className="manage-meta">
                  {formatMoney(weekQuery.data.budget.spent)} of{" "}
                  {formatMoney(weekQuery.data.budget.weekly_budget)} used ·{" "}
                  {weekQuery.data.budget.remaining_meals} empty slots
                  {weekQuery.data.budget.target_per_meal
                    ? ` · target ${formatMoney(weekQuery.data.budget.target_per_meal)} / meal`
                    : ""}
                </p>
              </>
            )}
            {weekQuery.data.budget.unpriced_meal_count > 0 && (
              <p className="manage-meta">
                {weekQuery.data.budget.unpriced_meal_count} planned meal
                {weekQuery.data.budget.unpriced_meal_count === 1 ? "" : "s"}{" "}
                have no reliable price, so remaining budget may look high.
              </p>
            )}
          </div>
        </div>
      )}

      <p className="status planner-copy">
        {weekLabel}. Allocated quantities reduce Available immediately; Actual
        lot remaining stays unchanged until you mark cooked or shop.
      </p>

      {weekQuery.isPending && <p className="status">Loading planner…</p>}
      {weekQuery.isError && (
        <p className="status">
          <strong data-status="error">
            {weekQuery.error instanceof ApiError
              ? "Could not load the weekly meal plan."
              : "Could not load the weekly meal plan."}
          </strong>
        </p>
      )}

      {weekQuery.isSuccess && (
        <>
          <div className="planner-scroll">
            <div className="planner-grid" role="grid" aria-label="Weekly meal planner">
              <div className="planner-corner" />
              {weekQuery.data.days.map((day) => (
                <div key={day.date} className="planner-day-head">
                  <strong>{formatDayHeading(day.date)}</strong>
                  {day.date === todayIso() && <span className="pill pill-ok">Today</span>}
                </div>
              ))}
              {MEAL_TYPES.map((mealType) => (
                <div key={mealType} className="planner-meal-row">
                  <div className="planner-meal-label">{MEAL_LABELS[mealType]}</div>
                  {weekQuery.data.days.map((day) => {
                    const instances = day.meals[mealType] ?? [];
                    return (
                      <div key={`${day.date}-${mealType}`} className="planner-slot">
                        {instances.map((instance) => (
                          <MealSlotCard key={instance.id} instance={instance} />
                        ))}
                        <button
                          type="button"
                          className="planner-add"
                          onClick={() =>
                            setPicker({
                              date: day.date,
                              mealType,
                              slotOccupied: instances.length > 0,
                            })
                          }
                        >
                          Add meal
                        </button>
                      </div>
                    );
                  })}
                </div>
              ))}
            </div>
          </div>

          <div className="manage-section">
            <h3>Inventory impact this week</h3>
            {weekQuery.data.inventory_impact.length === 0 ? (
              <EmptyState
                title="No planned allocations yet"
                explanation="Add a meal to this week. Allocated quantities reduce Available immediately; Actual lots stay put until you cook or shop."
                actionTo={paths.recipes}
                actionLabel="Open recipes"
              />
            ) : (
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
                    {weekQuery.data.inventory_impact.map((row) => (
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
            )}
          </div>
        </>
      )}

      {picker && weekQuery.data && (
        <RecipePickerModal
          date={picker.date}
          mealType={picker.mealType}
          slotOccupied={picker.slotOccupied}
          budget={weekQuery.data.budget}
          onClose={() => setPicker(null)}
        />
      )}
    </section>
  );
}
