import { Link } from "react-router-dom";
import { EmptyState } from "../../components/EmptyState";
import { paths } from "../../routes/paths";
import { useCategoriesQuery, useFoodItemsQuery } from "./hooks";

export function FoodItemListPage() {
  const itemsQuery = useFoodItemsQuery(true);
  const categoriesQuery = useCategoriesQuery(true);

  const categoryNameById = new Map(
    (categoriesQuery.data ?? []).map((category) => [category.id, category.name]),
  );

  return (
    <section className="page catalog-page">
      <div className="page-header-row">
        <div>
          <p className="brand-kicker">Catalog</p>
          <h2>Food items</h2>
          <p className="lede">
            Canonical household food vocabulary — name, category, and inventory
            unit. No quantities here; inventory comes later.
          </p>
        </div>
        <div className="action-row">
          <Link className="ghost-button" to={paths.categories}>
            Manage categories
          </Link>
          <Link className="primary-button" to={paths.foodItemNew}>
            Add food item
          </Link>
        </div>
      </div>

      {itemsQuery.isPending && (
        <p className="status">Loading food items…</p>
      )}
      {itemsQuery.isError && (
        <p className="status">
          <strong data-status="error">Could not load food items.</strong>
        </p>
      )}
      {itemsQuery.isSuccess && itemsQuery.data.length === 0 && (
        <EmptyState
          title="No food items yet"
          explanation="Canonical items are the vocabulary for lots, recipes, and shopping."
          actionTo={paths.foodItemNew}
          actionLabel="Add food item"
        />
      )}

      {itemsQuery.isSuccess && itemsQuery.data.length > 0 && (
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th scope="col">Name</th>
                <th scope="col">Category</th>
                <th scope="col">Canonical unit</th>
                <th scope="col">Status</th>
              </tr>
            </thead>
            <tbody>
              {itemsQuery.data.map((item) => (
                <tr key={item.id}>
                  <td>
                    <Link to={paths.foodItemDetail(item.id)}>{item.name}</Link>
                  </td>
                  <td>
                    {categoryNameById.get(item.category_id) ?? "Unknown"}
                  </td>
                  <td>
                    <code>{item.canonical_unit}</code>
                  </td>
                  <td>
                    <span
                      className={
                        item.active ? "pill pill-ok" : "pill pill-muted"
                      }
                    >
                      {item.active ? "Active" : "Inactive"}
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
