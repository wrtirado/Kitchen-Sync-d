import { Link, useParams } from "react-router-dom";
import { paths } from "../../routes/paths";
import { useCategoriesQuery, useFoodItemQuery } from "./hooks";

export function FoodItemDetailPage() {
  const { foodItemId } = useParams<{ foodItemId: string }>();
  const itemQuery = useFoodItemQuery(foodItemId);
  const categoriesQuery = useCategoriesQuery(true);

  const categoryName =
    itemQuery.data &&
    categoriesQuery.data?.find(
      (category) => category.id === itemQuery.data.category_id,
    )?.name;

  return (
    <section className="page catalog-page">
      <p className="brand-kicker">Catalog</p>
      <div className="page-header-row">
        <div>
          <h2>{itemQuery.data?.name ?? "Food item"}</h2>
          <p className="lede">
            Canonical item metadata only — recipes and lots will reference this
            record later.
          </p>
        </div>
        <div className="action-row">
          <Link className="ghost-button" to={paths.foodItems}>
            Back to list
          </Link>
          {foodItemId && itemQuery.isSuccess && (
            <Link
              className="primary-button"
              to={paths.foodItemEdit(foodItemId)}
            >
              Edit
            </Link>
          )}
        </div>
      </div>

      {itemQuery.isPending && <p className="status">Loading…</p>}
      {itemQuery.isError && (
        <p className="status">
          <strong data-status="error">Food item not found.</strong>
        </p>
      )}

      {itemQuery.isSuccess && (
        <dl className="detail-grid">
          <div>
            <dt>Name</dt>
            <dd>{itemQuery.data.name}</dd>
          </div>
          <div>
            <dt>Category</dt>
            <dd>{categoryName ?? "Unknown"}</dd>
          </div>
          <div>
            <dt>Canonical unit</dt>
            <dd>
              <code>{itemQuery.data.canonical_unit}</code>
            </dd>
          </div>
          <div>
            <dt>Status</dt>
            <dd>
              <span
                className={
                  itemQuery.data.active ? "pill pill-ok" : "pill pill-muted"
                }
              >
                {itemQuery.data.active ? "Active" : "Inactive"}
              </span>
            </dd>
          </div>
          <div className="detail-span">
            <dt>Notes</dt>
            <dd>{itemQuery.data.notes?.trim() ? itemQuery.data.notes : "—"}</dd>
          </div>
        </dl>
      )}
    </section>
  );
}
