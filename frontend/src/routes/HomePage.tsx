import { useQuery } from "@tanstack/react-query";
import { fetchHealth } from "../api/auth";
import { apiBaseUrl } from "../api/client";

export function HomePage() {
  const healthQuery = useQuery({
    queryKey: ["health"],
    queryFn: ({ signal }) => fetchHealth(signal),
  });

  return (
    <section className="page">
      <h2>Home</h2>
      <p className="lede">
        Foundation shell is ready. Feature areas are linked in the nav as
        placeholders.
      </p>
      <p className="status">
        API ({apiBaseUrl}):{" "}
        <strong
          data-status={
            healthQuery.isLoading
              ? "checking"
              : healthQuery.isError
                ? "error"
                : "ok"
          }
        >
          {healthQuery.isLoading && "checking…"}
          {healthQuery.isError && "unreachable"}
          {healthQuery.isSuccess &&
            `${healthQuery.data.status} / db ${healthQuery.data.database}`}
        </strong>
      </p>
    </section>
  );
}
