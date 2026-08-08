import { useEffect, useState } from "react";

const apiBaseUrl = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

export default function App() {
  const [apiStatus, setApiStatus] = useState<"checking" | "ok" | "error">(
    "checking",
  );

  useEffect(() => {
    let cancelled = false;

    fetch(`${apiBaseUrl}/health`)
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json();
      })
      .then(() => {
        if (!cancelled) setApiStatus("ok");
      })
      .catch(() => {
        if (!cancelled) setApiStatus("error");
      });

    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <main className="shell">
      <h1>Home Food Inventory</h1>
      <p className="lede">
        Private household food inventory, planning, and cost tracking.
      </p>
      <p className="status">
        API ({apiBaseUrl}):{" "}
        <strong data-status={apiStatus}>
          {apiStatus === "checking" && "checking…"}
          {apiStatus === "ok" && "healthy"}
          {apiStatus === "error" && "unreachable"}
        </strong>
      </p>
    </main>
  );
}
