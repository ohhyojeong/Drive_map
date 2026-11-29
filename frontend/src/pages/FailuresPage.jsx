import { useEffect, useState } from "react";
import { getRuns, getRunMatches } from "../api/runs.js";
import PageHeader from "../components/common/PageHeader.jsx";
import StatusMessage from "../components/common/StatusMessage.jsx";
import OutcomeBadge from "../components/failures/OutcomeBadge.jsx";

export default function FailuresPage({ onOpenViewer }) {
  const [runs, setRuns] = useState([]);
  const [runId, setRunId] = useState("");
  const [outcome, setOutcome] = useState("FN");
  const [className, setClassName] = useState("");
  const [weather, setWeather] = useState("");
  const [timeofday, setTimeofday] = useState("");
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getRuns().then((rows) => { setRuns(rows); setRunId(rows[0]?.run_id || ""); })
      .catch((cause) => setError(cause.message)).finally(() => setLoading(false));
  }, []);
  useEffect(() => {
    if (!runId) { setData(null); return; }
    setLoading(true);
    getRunMatches(runId, { page: 1, page_size: 100, ...(outcome ? { outcome } : {}), ...(className ? { class_name: className } : {}), ...(weather ? { weather } : {}), ...(timeofday ? { timeofday } : {}) })
      .then(setData).catch((cause) => setError(cause.message)).finally(() => setLoading(false));
  }, [runId, outcome, className, weather, timeofday]);

  return (
    <>
      <PageHeader eyebrow="ANALYSIS / ERROR EXPLORER" title="실패 사례 분석" description="모델 판정 결과를 클래스와 촬영 조건으로 필터링합니다. 행을 눌러 해당 프레임을 확인하세요." />
      <StatusMessage loading={loading && runs.length === 0} error={error}>
        <div className="filter-bar panel">
          <label className="field-label">Model run<select value={runId} onChange={(event) => setRunId(event.target.value)}>{runs.map((run) => <option key={run.run_id} value={run.run_id}>{run.model_name} · {run.run_id}</option>)}</select></label>
          <label className="field-label">Outcome<select value={outcome} onChange={(event) => setOutcome(event.target.value)}><option value="">전체 판정</option><option value="FN">FN · Miss</option><option value="FP">FP · False detection</option><option value="TP">TP · Correct</option></select></label>
          <label className="field-label">Class<select value={className} onChange={(event) => setClassName(event.target.value)}><option value="">전체 클래스</option>{["pedestrian", "rider", "car", "truck", "bus", "train", "motorcycle", "bicycle", "traffic_light", "traffic_sign"].map((item) => <option key={item}>{item}</option>)}</select></label>
          <label className="field-label">Weather<select value={weather} onChange={(event) => setWeather(event.target.value)}><option value="">전체 날씨</option><option value="clear">clear</option><option value="rainy">rainy</option><option value="overcast">overcast</option><option value="undefined">undefined</option></select></label>
          <label className="field-label">Time of day<select value={timeofday} onChange={(event) => setTimeofday(event.target.value)}><option value="">전체 시간대</option><option value="daytime">daytime</option><option value="night">night</option><option value="dawn/dusk">dawn/dusk</option><option value="undefined">undefined</option></select></label>
        </div>
        {loading ? <div className="status-message">판정 결과 불러오는 중…</div> : data?.items.length ? <section className="panel">
          <div className="panel-heading"><div><p className="eyebrow">MATCH RECORDS</p><h2>결과 <span className="count-badge">{data.total.toLocaleString()}</span></h2></div><span className="pill">page {data.page}</span></div>
          <div className="table-wrap"><table><thead><tr><th>Image</th><th>Outcome</th><th>Class</th><th>Weather</th><th>Time</th><th>Confidence</th><th>IoU</th><th></th></tr></thead><tbody>
            {data.items.map((row, index) => <tr key={`${row.image_key}-${row.outcome}-${index}`}><td className="primary-cell">{row.image_key}</td><td><OutcomeBadge outcome={row.outcome} /></td><td>{row.class}</td><td>{row.weather}</td><td>{row.timeofday}</td><td>{row.score == null ? "—" : row.score.toFixed(3)}</td><td>{row.iou == null ? "—" : row.iou.toFixed(3)}</td><td><button className="text-button" onClick={() => onOpenViewer(runs.find((run) => run.run_id === runId)?.dataset_key, row.image_key, runId)}>프레임 보기</button></td></tr>)}
          </tbody></table></div>
        </section> : <div className="panel empty-state"><b>조건에 맞는 판정 결과가 없습니다</b><span>다른 필터를 선택하거나 run의 matches.jsonl을 적재하세요.</span></div>}
      </StatusMessage>
    </>
  );
}
