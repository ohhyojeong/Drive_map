export default function MetricDelta({ left, right }) {
  if (left == null || right == null) return <span>—</span>;
  const delta = right - left;
  const className = delta > 0 ? "delta-positive" : delta < 0 ? "delta-negative" : "";
  return <span className={className}>{delta > 0 ? "+" : ""}{(delta * 100).toFixed(1)} pp</span>;
}
