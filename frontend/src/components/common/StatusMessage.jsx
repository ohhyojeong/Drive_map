export default function StatusMessage({ error, loading, children }) {
  if (loading) return <div className="status-message">불러오는 중…</div>;
  if (error) return <div className="status-message error">API 오류: {error}</div>;
  return children;
}
