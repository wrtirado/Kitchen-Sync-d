import { useQuery } from "@tanstack/react-query";
import { fetchHealth } from "../api/auth";
import { apiBaseUrl } from "../api/client";
import { useAuth } from "../features/auth/AuthProvider";

export function HomePage() {
  const { user, household } = useAuth();
  const healthQuery = useQuery({
    queryKey: ["health"],
    queryFn: ({ signal }) => fetchHealth(signal),
  });

  return (
    <section className="page">
      <p className="brand-kicker">Authenticated shell</p>
      <h2>Welcome{user ? `, ${user.email.split("@")[0]}` : ""}</h2>
      <p className="lede">
        {household
          ? `${household.name} is ready. Start with Food items to build the household catalog.`
          : "Your household workspace is ready. Start with Food items to build the catalog."}
      </p>
      <p className="status">
        API ({apiBaseUrl}):{" "}
        <strong
          data-status={
            healthQuery.isPending
              ? "checking"
              : healthQuery.isError
                ? "error"
                : "ok"
          }
        >
          {healthQuery.isPending && "checking…"}
          {healthQuery.isError && "unreachable"}
          {healthQuery.isSuccess &&
            `${healthQuery.data.status} / db ${healthQuery.data.database}`}
        </strong>
      </p>
    </section>
  );
}
