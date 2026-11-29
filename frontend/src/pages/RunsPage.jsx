import { useEffect, useState } from "react";
import { getRuns, getRunMetrics } from "../api/runs.js";
import PageHeader from "../components/common/PageHeader.jsx";
import StatusMessage from "../components/common/StatusMessage.jsx";

export default function RunsPage() {
  const [runs, setRuns] = useState([]);
  const [selected, setSelected] = useState("");
  const [metrics, setMetrics] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    getRuns().then((rows) => { setRuns(rows); setSelected(rows[0]?.run_id || ""); })
      .catch((cause) => setError(cause.message)).finally(() => setLoading(false));
  }, []);
  useEffect(() => {
    if (!selected) { setMetrics([]); return; }
    getRunMetrics(selected).then(setMetrics).catch((cause) => setError(cause.message));
  }, [selected]);

  return (
    <>
      <PageHeader eyebrow="EXPERIMENTS / RUN REGISTRY" title="모델 실행" description="run 설정 스냅샷과 저장된 전체·조건별 평가 지표를 확인합니다." />
      <StatusMessage loading={loading} error={error}>
        {runs.length ? <div className="run-page-grid">
          <section className="panel">
            <div className="panel-heading"><div><p className="eyebrow">RUN HISTORY</p><h2>실험 이력 <span className="count-badge">{runs.length}</span></h2></div></div>
            <div className="run-list run-list-large">{runs.map((run) => <button key={run.run_id} className={`run-row selectable ${selected === run.run_id ? "selected" : ""}`} onClick={() => setSelected(run.run_id)}><span className="run-mark" /><span className="run-row-copy"><b>{run.model_name}</b><small>{run.run_id}</small></span><span className={`pill ${run.finetuned ? "pill-green" : ""}`}>{run.finetuned ? "Fine-tuned" : "Pretrained"}</span></button>)}</div>
          </section>
          <section className="panel">
            <div className="panel-heading"><div><p className="eyebrow">EVALUATION</p><h2>평가 지표</h2></div><span className="pill">IoU 0.50</span></div>
            {metrics.length ? <div className="table-wrap"><table><thead><tr><th>Slice</th><th>Class</th><th>n_gt</th><th>mAP50</th><th>mAP50:95</th><th>Precision</th><th>Recall</th></tr></thead><tbody>
              {metrics.map((metric, index) => <tr key={`${metric.slice}-${metric.class_id}-${index}`}><td className="primary-cell">{metric.slice}</td><td>{metric.class_name}</td><td>{metric.n_gt.toLocaleString()}</td><td>{formatMetric(metric.mAP50)}</td><td>{formatMetric(metric.mAP50_95)}</td><td>{formatMetric(metric.precision)}</td><td>{formatMetric(metric.recall)}</td></tr>)}
            </tbody></table></div> : <div className="empty-state"><b>아직 평가 지표가 없습니다</b><span>run의 metrics.json을 적재하면 이곳에 표시됩니다.</span></div>}
          </section>
        </div> : <div className="panel empty-state"><b>등록된 run이 없습니다</b><span>추론과 평가를 완료한 다음 run 결과를 적재하세요.</span></div>}
      </StatusMessage>
    </>
  );
}

function formatMetric(value) {
  return value == null ? "—" : `${(value * 100).toFixed(1)}%`;
}
