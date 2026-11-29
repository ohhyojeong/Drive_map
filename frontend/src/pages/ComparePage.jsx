import { useEffect, useState } from "react";
import { getRuns, getRunMetrics } from "../api/runs.js";
import PageHeader from "../components/common/PageHeader.jsx";
import StatusMessage from "../components/common/StatusMessage.jsx";
import MetricDelta from "../components/compare/MetricDelta.jsx";

export default function ComparePage() {
  const [runs, setRuns] = useState([]);
  const [leftId, setLeftId] = useState("");
  const [rightId, setRightId] = useState("");
  const [left, setLeft] = useState([]);
  const [right, setRight] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getRuns().then((rows) => { setRuns(rows); setLeftId(rows[0]?.run_id || ""); setRightId(rows[1]?.run_id || rows[0]?.run_id || ""); })
      .catch((cause) => setError(cause.message)).finally(() => setLoading(false));
  }, []);
  useEffect(() => {
    if (!leftId || !rightId) return;
    Promise.all([getRunMetrics(leftId), getRunMetrics(rightId)])
      .then(([leftMetrics, rightMetrics]) => { setLeft(leftMetrics); setRight(rightMetrics); })
      .catch((cause) => setError(cause.message));
  }, [leftId, rightId]);

  const rightRows = new Map(right.map((row) => [`${row.slice}|${row.class_id}`, row]));
  return (
    <>
      <PageHeader eyebrow="EXPERIMENTS / MODEL COMPARISON" title="모델 비교" description="동일한 slice·class의 평가 결과를 두 run 사이에서 비교합니다." />
      <StatusMessage loading={loading} error={error}>
        {runs.length < 2 ? <div className="panel empty-state"><b>비교하려면 두 개 이상의 run이 필요합니다</b><span>현재 {runs.length}개 run이 등록되어 있습니다.</span></div> : <>
          <div className="compare-selectors panel">
            <label className="field-label">Model A<select value={leftId} onChange={(event) => setLeftId(event.target.value)}>{runs.map((run) => <option key={run.run_id} value={run.run_id}>{run.model_name} · {run.run_id}</option>)}</select></label>
            <span className="versus">VS</span>
            <label className="field-label">Model B<select value={rightId} onChange={(event) => setRightId(event.target.value)}>{runs.map((run) => <option key={run.run_id} value={run.run_id}>{run.model_name} · {run.run_id}</option>)}</select></label>
          </div>
          <section className="panel comparison-table"><div className="table-wrap"><table><thead><tr><th>Slice</th><th>Class</th><th>n_gt</th><th>Model A mAP50</th><th>Model B mAP50</th><th>Δ</th></tr></thead><tbody>
            {left.map((row) => {
              const other = rightRows.get(`${row.slice}|${row.class_id}`);
              return <tr key={`${row.slice}-${row.class_id}`}><td className="primary-cell">{row.slice}</td><td>{row.class_name}</td><td>{row.n_gt.toLocaleString()}</td><td>{percent(row.mAP50)}</td><td>{percent(other?.mAP50)}</td><td><MetricDelta left={row.mAP50} right={other?.mAP50} /></td></tr>;
            })}
          </tbody></table></div>{!left.length && <div className="empty-state"><b>비교할 지표가 없습니다</b><span>선택한 run의 metrics.json을 적재하세요.</span></div>}</section>
        </>}
      </StatusMessage>
    </>
  );
}

function percent(value) {
  return value == null ? "—" : `${(value * 100).toFixed(1)}%`;
}
