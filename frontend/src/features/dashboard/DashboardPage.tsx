import { useState } from "react";
import { Link } from "react-router-dom";
import { ApiError } from "../../api/client";
import { EmptyState } from "../../components/EmptyState";
import { paths } from "../../routes/paths";
import type { DashboardPeriod } from "../../types/api";
import { formatMoney, formatQty } from "../inventory/format";
import { MetricCard } from "./MetricCard";
import { ShortcutStrip } from "./ShortcutStrip";
import { useDashboardQuery } from "./hooks";

const PERIODS: { value: DashboardPeriod; label: string }[] = [
  { value: "current", label: "Current" },
  { value: "last_month", label: "Last month" },
  { value: "last_week", label: "Last week" },
];

export function DashboardPage() {
  const [period, setPeriod] = useState<DashboardPeriod>("current");
  const query = useDashboardQuery(period);
  const data = query.data;

  return (
    <section className="page catalog-page">
      <div className="page-header-row">
        <div>
          <p className="brand-kicker">Household</p>
          <h2>Dashboard</h2>
          <p className="lede">
            Read-only projection of Actual lots, Allocated meals, Shortfall, and
            Estimated planned cost. Nothing here is a separate ledger.
          </p>
        </div>
        <label className="inline-select-label">
          Period
          <select
            value={period}
            onChange={(event) => setPeriod(event.target.value as DashboardPeriod)}
          >
            {PERIODS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </label>
      </div>

      <ShortcutStrip />

      {query.isPending && <p className="status">Loading dashboard…</p>}
      {query.isError && (
        <p className="status">
          <strong data-status="error">
            {query.error instanceof ApiError
              ? query.error.message
              : "Could not load dashboard."}
          </strong>{" "}
          <button
            type="button"
            className="ghost-button"
            onClick={() => void query.refetch()}
          >
            Retry
          </button>
        </p>
      )}

      {query.isSuccess && data && (
        <>
          <p className="status">
            Month {data.period.month_start} – {data.period.month_end}. Week{" "}
            {data.period.week_start} – {data.period.week_end}.
          </p>
          <div className="metric-grid">
            <MetricCard
              name={data.inventory_value.name}
              value={formatMoney(data.inventory_value.value)}
              label={data.inventory_value.label}
              helpText={data.inventory_value.help_text}
              to={paths.inventory}
            />
            <MetricCard
              name={data.purchases.name}
              value={formatMoney(data.purchases.value)}
              label={data.purchases.label}
              helpText={data.purchases.help_text}
              to={paths.groceryTrips}
            />
            <MetricCard
              name={data.consumed.name}
              value={formatMoney(data.consumed.value)}
              label={data.consumed.label}
              helpText={data.consumed.help_text}
              to={paths.cookedMeals}
            />
            <MetricCard
              name={data.waste.name}
              value={formatMoney(data.waste.value)}
              label={data.waste.label}
              helpText={data.waste.help_text}
              to={paths.inventory}
            />
            <MetricCard
              name={data.planned_meal_cost.name}
              value={formatMoney(data.planned_meal_cost.value)}
              label={data.planned_meal_cost.label}
              helpText={data.planned_meal_cost.help_text}
              secondary={`Shortfall qty ${formatQty(data.planned_meal_cost.breakdown.unresolved_shortfall_qty)}`}
              to={paths.mealPlan}
            />
            <MetricCard
              name={data.additional_shopping.name}
              value={
                data.additional_shopping.estimated_cash
                  ? `${formatQty(data.additional_shopping.quantity)} · ${formatMoney(data.additional_shopping.estimated_cash)} ${data.additional_shopping.cash_label ?? "Estimated"}`
                  : `${formatQty(data.additional_shopping.quantity)} Shortfall`
              }
              label={data.additional_shopping.quantity_label}
              helpText={data.additional_shopping.help_text}
              to={paths.shopping}
            />
            <MetricCard
              name={data.planned_meals.name}
              value={String(data.planned_meals.value)}
              label={data.planned_meals.label}
              helpText={data.planned_meals.help_text}
              to={paths.mealPlan}
            />
            <MetricCard
              name={data.expiring_soon.name}
              value={String(data.expiring_soon.value)}
              label={data.expiring_soon.label}
              helpText={data.expiring_soon.help_text}
              to={paths.inventory}
            />
          </div>

          {data.expiring_soon.lots.length > 0 && (
            <div className="manage-section">
              <h3>Expiring soon</h3>
              <ul className="manage-list">
                {data.expiring_soon.lots.map((lot) => (
                  <li key={lot.lot_id} className="manage-row">
                    <div className="manage-row-main">
                      <Link to={paths.inventoryDetail(lot.food_item_id)}>
                        {lot.food_item_name}
                      </Link>
                      <p className="manage-meta">
                        {formatQty(lot.remaining_quantity)} {lot.canonical_unit}
                        {lot.expiration_date ? ` · ${lot.expiration_date}` : ""}
                      </p>
                    </div>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {Number(data.inventory_value.value) === 0 &&
            data.planned_meals.value === 0 &&
            Number(data.purchases.value) === 0 && (
              <EmptyState
                title="Nothing on the board yet"
                explanation="Record a grocery trip to create FIFO lots, then plan a meal. Dashboard numbers come from those records."
                actionTo={paths.groceryTripNew}
                actionLabel="Add purchase"
              />
            )}
        </>
      )}
    </section>
  );
}
