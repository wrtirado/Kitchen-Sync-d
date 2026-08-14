import { Link, useNavigate, useParams } from "react-router-dom";
import { ApiError } from "../../api/client";
import { paths } from "../../routes/paths";
import { formatMoney, formatQty } from "../inventory/format";
import {
  useDeactivateRecipeMutation,
  useRecipePreviewQuery,
  useRecipeQuery,
} from "./hooks";

export function RecipeDetailPage() {
  const { recipeId } = useParams<{ recipeId: string }>();
  const navigate = useNavigate();
  const recipeQuery = useRecipeQuery(recipeId);
  const previewQuery = useRecipePreviewQuery(recipeId);
  const deactivate = useDeactivateRecipeMutation();

  const recipe = recipeQuery.data;
  const preview = previewQuery.data;

  return (
    <section className="page catalog-page">
      <p className="brand-kicker">Recipe template</p>
      {recipeQuery.isPending && <p className="status">Loading recipe…</p>}
      {recipeQuery.isError && (
        <p className="status">
          <strong data-status="error">
            {recipeQuery.error instanceof ApiError && recipeQuery.error.status === 404
              ? "Recipe not found in this household."
              : "Could not load recipe."}
          </strong>
        </p>
      )}
      {recipe && (
        <>
          <div className="page-header-row">
            <div>
              <h2>{recipe.name}</h2>
              <p className="lede">
                This is a reusable template. Viewing or saving it never reserves
                inventory or creates stock movements.
              </p>
            </div>
            <div className="action-row">
              <Link className="ghost-button" to={paths.recipes}>
                Back
              </Link>
              <Link className="primary-button" to={paths.recipeEdit(recipe.id)}>
                Edit
              </Link>
              {recipe.active && (
                <button
                  type="button"
                  className="ghost-button"
                  disabled={deactivate.isPending}
                  onClick={() => {
                    void deactivate.mutateAsync(recipe.id).then(() => {
                      navigate(paths.recipes);
                    });
                  }}
                >
                  Deactivate
                </button>
              )}
            </div>
          </div>

          <dl className="detail-grid">
            <div>
              <dt>Status</dt>
              <dd>
                <span className={recipe.active ? "pill pill-ok" : "pill pill-muted"}>
                  {recipe.active ? "Active" : "Inactive"}
                </span>
              </dd>
            </div>
            <div className="detail-span">
              <dt>Description</dt>
              <dd>{recipe.description || "—"}</dd>
            </div>
            <div className="detail-span">
              <dt>Instructions</dt>
              <dd className="pre-wrap">{recipe.instructions || "—"}</dd>
            </div>
          </dl>

          <h3>Ingredients</h3>
          {recipe.ingredients.length === 0 ? (
            <p className="status">No ingredients on this template.</p>
          ) : (
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th scope="col">Item</th>
                    <th scope="col">Qty</th>
                    <th scope="col">Unit</th>
                    <th scope="col">Notes</th>
                  </tr>
                </thead>
                <tbody>
                  {recipe.ingredients.map((row) => (
                    <tr key={row.id}>
                      <td>{row.food_item_name}</td>
                      <td>{formatQty(row.quantity)}</td>
                      <td>
                        <code>{row.unit}</code>
                      </td>
                      <td>{row.notes || "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          <h3>Estimated cost vs Actual inventory</h3>
          {previewQuery.isPending && <p className="status">Loading estimated preview…</p>}
          {previewQuery.isError && (
            <p className="status">
              <strong data-status="error">Could not load estimated preview.</strong>
            </p>
          )}
          {preview && preview.ingredients.length === 0 && (
            <p className="status">No ingredients to estimate.</p>
          )}
          {preview && preview.ingredients.length > 0 && (
            <>
              <p className="lede">
                All costs are <strong>estimated</strong>
                {preview.priced_ingredient_count < preview.ingredients.length
                  ? " and may be partial when pricing data is incomplete."
                  : "."}{" "}
                Missing lines compare required quantity to Actual on-hand stock.
              </p>
              <p>
                Estimated total:{" "}
                {preview.estimated_total_cost
                  ? formatMoney(preview.estimated_total_cost)
                  : "— (no reliable prices)"}
              </p>
              <div className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th scope="col">Item</th>
                      <th scope="col">Required</th>
                      <th scope="col">Actual</th>
                      <th scope="col">Status</th>
                      <th scope="col">Est. cost</th>
                    </tr>
                  </thead>
                  <tbody>
                    {preview.ingredients.map((row) => (
                      <tr key={row.recipe_ingredient_id}>
                        <td>{row.food_item_name}</td>
                        <td>
                          {formatQty(row.required_canonical_qty)} {row.canonical_unit}
                        </td>
                        <td>
                          {formatQty(row.actual_qty)} {row.canonical_unit}
                        </td>
                        <td>
                          <span className={row.missing ? "pill pill-warn" : "pill pill-ok"}>
                            {row.missing ? "Missing" : "In stock"}
                          </span>
                        </td>
                        <td>
                          {row.estimated_cost
                            ? formatMoney(row.estimated_cost)
                            : "—"}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </>
      )}
    </section>
  );
}
