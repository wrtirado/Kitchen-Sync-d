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
          ? `${household.name} is ready. Use the nav to open placeholder feature areas.`
          : "Your household workspace is ready. Feature areas are linked as placeholders."}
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
