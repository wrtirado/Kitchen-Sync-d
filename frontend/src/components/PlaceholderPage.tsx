type PlaceholderPageProps = {
  title: string;
  description: string;
};

export function PlaceholderPage({ title, description }: PlaceholderPageProps) {
  return (
    <section className="page">
      <p className="brand-kicker">Later phase</p>
      <h2>{title}</h2>
      <p className="lede">{description}</p>
      <p className="status">
        Not part of the Phase 2 catalog setup. Use Food items, Categories, and
        Locations to configure the household vocabulary first.
      </p>
    </section>
  );
}
