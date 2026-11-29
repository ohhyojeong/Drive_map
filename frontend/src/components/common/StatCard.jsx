export default function StatCard({ label, value, note, icon: Icon, tone = "mint" }) {
  return (
    <article className="stat-card">
      <div className="stat-top">
        <span>{label}</span>
        <span className={`stat-icon ${tone}`}>{Icon && <Icon size={17} />}</span>
      </div>
      <strong>{value}</strong>
      <p>{note}</p>
    </article>
  );
}
