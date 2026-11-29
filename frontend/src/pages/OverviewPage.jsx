import { useEffect, useState } from "react";
import { Activity, Boxes, CircleAlert, Database, GitCompareArrows } from "lucide-react";

import { getDatasets } from "../api/datasets.js";
import { getRuns } from "../api/runs.js";
import PageHeader from "../components/common/PageHeader.jsx";
import StatCard from "../components/common/StatCard.jsx";
import StatusMessage from "../components/common/StatusMessage.jsx";

export default function OverviewPage() {
  const [datasets, setDatasets] = useState([]);
  const [runs, setRuns] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([getDatasets(), getRuns()])
      .then(([datasetRows, runRows]) => { setDatasets(datasetRows); setRuns(runRows); })
      .catch((cause) => setError(cause.message))
      .finally(() => setLoading(false));
  }, []);

  const imageCount = datasets.reduce((total, dataset) => total + dataset.image_count, 0);
  return (
    <>
      <PageHeader eyebrow="YOUR WORKSPACE / OVERVIEW" title="실험을 한눈에" description="데이터셋 분포와 모델 실험 결과를 탐색하는 자율주행 객체 탐지 워크벤치입니다." />
      <StatusMessage loading={loading} error={error}>
        <div className="stat-grid">
          <StatCard label="데이터셋" value={datasets.length} note="적재된 데이터셋" icon={Database} />
          <StatCard label="이미지 프레임" value={imageCount.toLocaleString()} note="현재 등록된 전체 이미지" icon={Boxes} tone="blue" />
          <StatCard label="모델 실행" value={runs.length} note="기록된 실험 run" icon={Activity} tone="purple" />
          <StatCard label="판정 기준" value="0.50 / 0.25" note="IoU threshold / confidence" icon={CircleAlert} tone="amber" />
        </div>
        <div className="content-grid overview-grid">
          <section className="panel">
            <div className="panel-heading"><div><p className="eyebrow">DATA CATALOG</p><h2>최근 데이터셋</h2></div><Database size={18} /></div>
            {datasets.length ? <div className="table-wrap"><table><thead><tr><th>데이터셋</th><th>Split</th><th>이미지</th></tr></thead><tbody>
              {datasets.slice(0, 5).map((row) => <tr key={row.dataset_key}><td className="primary-cell">{row.dataset_key}</td><td><span className="pill">{row.split}</span></td><td>{row.image_count.toLocaleString()}</td></tr>)}
            </tbody></table></div> : <div className="empty-state"><Database size={22} /><b>아직 데이터가 없습니다</b><span>BDD100K 변환 후 backend/scripts/load_dataset.py로 적재하세요.</span></div>}
          </section>
          <section className="panel">
            <div className="panel-heading"><div><p className="eyebrow">EXPERIMENTS</p><h2>최근 모델 실행</h2></div><GitCompareArrows size={18} /></div>
            {runs.length ? <div className="run-list">{runs.slice(0, 5).map((run) => <div className="run-row" key={run.run_id}><span className="run-mark" /><div><b>{run.model_name}</b><small>{run.run_id}</small></div><span className={`pill ${run.finetuned ? "pill-green" : ""}`}>{run.finetuned ? "Fine-tuned" : "Pretrained"}</span></div>)}</div> : <div className="empty-state"><Activity size={22} /><b>모델 run 없음</b><span>추론 결과를 experiments/runs 아래 저장하고 ingest 하세요.</span></div>}
          </section>
        </div>
      </StatusMessage>
    </>
  );
}
