export default function Card({ title, legend, children }) {
  return (
    <section className="card">
      <div className="card-header">
        {title && <h2>{title}</h2>}
        {legend}
      </div>
      {children}
    </section>
  );
}