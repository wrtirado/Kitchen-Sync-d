type PlaceholderPageProps = {
  title: string;
  description: string;
};

export function PlaceholderPage({ title, description }: PlaceholderPageProps) {
  return (
    <section className="page">
      <p className="brand-kicker">Coming soon</p>
      <h2>{title}</h2>
      <p className="lede">{description}</p>
      <p className="status">
        Placeholder route only — no domain UI in phase 1. Navigation and auth
        are ready for later phases to fill this in.
      </p>
    </section>
  );
}
