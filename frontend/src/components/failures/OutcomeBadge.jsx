export default function OutcomeBadge({ outcome }) {
  return <span className={`outcome ${outcome.toLowerCase()}`}>{outcome}</span>;
}
