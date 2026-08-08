import { FormEvent, useState } from "react";
import { Navigate } from "react-router-dom";
import { ApiError } from "../../api/client";
import { paths } from "../../routes/paths";
import { useAuth } from "./AuthProvider";
import { useLoginMutation } from "./hooks";

function isValidEmail(value: string): boolean {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value);
}

export function LoginPage() {
  const { isAuthenticated, isHydrating } = useAuth();
  const loginMutation = useLoginMutation();
  const [email, setEmail] = useState("alex@example.com");
  const [password, setPassword] = useState("changeme");
  const [fieldErrors, setFieldErrors] = useState<{
    email?: string;
    password?: string;
  }>({});

  if (isHydrating) {
    return (
      <main className="auth-page">
        <section className="auth-card">
          <p className="lede">Checking your session…</p>
        </section>
      </main>
    );
  }

  if (isAuthenticated) {
    return <Navigate to={paths.home} replace />;
  }

  function validate(): boolean {
    const nextErrors: { email?: string; password?: string } = {};
    if (!email.trim()) {
      nextErrors.email = "Email is required";
    } else if (!isValidEmail(email.trim())) {
      nextErrors.email = "Enter a valid email";
    }
    if (!password) {
      nextErrors.password = "Password is required";
    }
    setFieldErrors(nextErrors);
    return Object.keys(nextErrors).length === 0;
  }

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!validate()) return;
    loginMutation.mutate({
      email: email.trim(),
      password,
    });
  }

  const apiError =
    loginMutation.error instanceof ApiError
      ? loginMutation.error.message
      : loginMutation.error
        ? "Unable to sign in"
        : null;

  return (
    <main className="auth-page">
      <section className="auth-card">
        <p className="brand-kicker">Home Food Inventory</p>
        <h1>Sign in</h1>
        <p className="lede">
          Shared household access for the two heads of household.
        </p>
        <form className="auth-form" onSubmit={onSubmit} noValidate>
          <label>
            Email
            <input
              type="email"
              name="email"
              autoComplete="username"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              aria-invalid={Boolean(fieldErrors.email)}
            />
            {fieldErrors.email ? (
              <span className="field-error">{fieldErrors.email}</span>
            ) : null}
          </label>
          <label>
            Password
            <input
              type="password"
              name="password"
              autoComplete="current-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              aria-invalid={Boolean(fieldErrors.password)}
            />
            {fieldErrors.password ? (
              <span className="field-error">{fieldErrors.password}</span>
            ) : null}
          </label>
          {apiError ? <p className="form-error">{apiError}</p> : null}
          <button type="submit" disabled={loginMutation.isPending}>
            {loginMutation.isPending ? "Signing in…" : "Sign in"}
          </button>
        </form>
        <p className="fine-print">
          Seed users: <code>alex@example.com</code> / <code>sam@example.com</code>{" "}
          (password <code>changeme</code>).
        </p>
      </section>
    </main>
  );
}
