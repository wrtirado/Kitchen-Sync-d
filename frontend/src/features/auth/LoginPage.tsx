import { Link } from "react-router-dom";
import { paths } from "../../routes/paths";

export function LoginPage() {
  return (
    <main className="auth-page">
      <section className="auth-card">
        <p className="brand-kicker">Home Food Inventory</p>
        <h1>Sign in</h1>
        <p className="lede">
          Login form wiring lands in the next task. For now the route and shell
          scaffolding are ready.
        </p>
        <form
          className="auth-form"
          onSubmit={(event) => {
            event.preventDefault();
          }}
        >
          <label>
            Email
            <input type="email" name="email" autoComplete="username" disabled />
          </label>
          <label>
            Password
            <input
              type="password"
              name="password"
              autoComplete="current-password"
              disabled
            />
          </label>
          <button type="submit" disabled>
            Sign in (coming next)
          </button>
        </form>
        <p className="fine-print">
          Dev tip: once auth is wired, seed users are{" "}
          <code>alex@example.com</code> / <code>sam@example.com</code>.
        </p>
        <p className="fine-print">
          <Link to={paths.home}>Try authenticated shell</Link> (requires token).
        </p>
      </section>
    </main>
  );
}
