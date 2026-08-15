import { Link } from "react-router-dom";
import { ApiError } from "../../api/client";
import { EmptyState } from "../../components/EmptyState";
import { paths } from "../../routes/paths";
import { formatMoney } from "../inventory/format";
import { useRecipesQuery } from "./hooks";

export function RecipeListPage() {
  const listQuery = useRecipesQuery(true);

  return (
    <section className="page catalog-page">
      <div className="page-header-row">
        <div>
          <p className="brand-kicker">Recipes</p>
          <h2>Templates</h2>
          <p className="lede">
            Reusable recipe definitions. Saving a template does not allocate,
            reserve, or consume inventory.
          </p>
        </div>
        <Link className="primary-button" to={paths.recipeNew}>
          Create recipe
        </Link>
      </div>

      {listQuery.isPending && <p className="status">Loading recipes…</p>}
      {listQuery.isError && (
        <p className="status">
          <strong data-status="error">
            {listQuery.error instanceof ApiError && listQuery.error.status === 403
              ? "You cannot view recipes for this household."
              : "Could not load recipes."}
          </strong>
        </p>
      )}
      {listQuery.isSuccess && listQuery.data.items.length === 0 && (
        <EmptyState
          title="No recipes yet"
          explanation="Create a template from canonical food items. Saving never moves inventory."
          actionTo={paths.recipeNew}
          actionLabel="Create recipe"
        />
      )}
      {listQuery.isSuccess && listQuery.data.items.length > 0 && (
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th scope="col">Name</th>
                <th scope="col">Ingredients</th>
                <th scope="col">Est. cost</th>
                <th scope="col">Updated</th>
                <th scope="col">Status</th>
              </tr>
            </thead>
            <tbody>
              {listQuery.data.items.map((recipe) => (
                <tr key={recipe.id}>
                  <td>
                    <Link to={paths.recipeDetail(recipe.id)}>{recipe.name}</Link>
                  </td>
                  <td>{recipe.ingredient_count}</td>
                  <td>
                    {recipe.estimated_total_cost
                      ? formatMoney(recipe.estimated_total_cost)
                      : "—"}
                  </td>
                  <td>{new Date(recipe.updated_at).toLocaleDateString()}</td>
                  <td>
                    <span className={recipe.active ? "pill pill-ok" : "pill pill-muted"}>
                      {recipe.active ? "Active" : "Inactive"}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
