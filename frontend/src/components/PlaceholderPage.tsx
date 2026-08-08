type PlaceholderPageProps = {
  title: string;
  description: string;
};

export function PlaceholderPage({ title, description }: PlaceholderPageProps) {
  return (
    <section className="page">
      <h2>{title}</h2>
      <p className="lede">{description}</p>
      <p className="status">Placeholder — domain UI arrives in later phases.</p>
    </section>
  );
}
