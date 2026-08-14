import { Link } from "react-router-dom";
import { paths } from "../../routes/paths";
import { formatQty } from "../inventory/format";
import type { MealPlanInstanceSummary } from "../../types/api";
import { shortfallCount } from "./dates";

export function MealSlotCard({ instance }: { instance: MealPlanInstanceSummary }) {
  const shortfalls = shortfallCount(instance.impact);
  return (
    <Link className="planner-card" to={paths.mealPlanDetail(instance.id)}>
      <strong>{instance.name_snapshot}</strong>
      <span className={instance.status === "PLANNED" ? "pill pill-ok" : "pill pill-muted"}>
        {instance.status}
      </span>
      <span className="planner-card-meta">
        {instance.ingredient_count} item
        {instance.ingredient_count === 1 ? "" : "s"}
        {shortfalls > 0
          ? ` · ${shortfalls} short`
          : instance.impact[0]
            ? ` · avail ${formatQty(instance.impact[0].available)}`
            : ""}
      </span>
    </Link>
  );
}
