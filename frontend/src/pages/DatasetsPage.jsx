import { useEffect, useState } from "react";
import { ArrowLeft, ArrowRight, Database, Filter } from "lucide-react";

import { getDatasetImages, getDatasets } from "../api/datasets.js";
import PageHeader from "../components/common/PageHeader.jsx";
import StatusMessage from "../components/common/StatusMessage.jsx";

export default function DatasetsPage({ onOpenViewer }) {
  const [datasets, setDatasets] = useState([]);
  const [selected, setSelected] = useState("");
  const [page, setPage] = useState(1);
  const [result, setResult] = useState(null);
  const [weather, setWeather] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    getDatasets().then((rows) => { setDatasets(rows); setSelected(rows[0]?.dataset_key || ""); })
      .catch((cause) => setError(cause.message)).finally(() => setLoading(false));
  }, []);
  useEffect(() => {
    if (!selected) { setResult(null); return; }
    setLoading(true);
    getDatasetImages(selected, { page, page_size: 20, ...(weather ? { weather } : {}) })
      .then(setResult).catch((cause) => setError(cause.message)).finally(() => setLoading(false));
  }, [selected, page, weather]);

  return (
    <>
      <PageHeader eyebrow="DATA / CATALOG" title="데이터셋" description="조건 태그와 이미지 단위로 적재된 평가 데이터를 살펴봅니다." />
      <StatusMessage loading={loading && datasets.length === 0} error={error}>
        <div className="toolbar">
          <label className="field-label">데이터셋<select value={selected} onChange={(event) => { setSelected(event.target.value); setPage(1); }}>
            {datasets.map((dataset) => <option key={dataset.dataset_key} value={dataset.dataset_key}>{dataset.dataset_key} · {dataset.image_count.toLocaleString()}</option>)}
          </select></label>
          <label className="field-label"><Filter size={14} /> 날씨<select value={weather} onChange={(event) => { setWeather(event.target.value); setPage(1); }}>
            <option value="">전체 날씨</option><option value="clear">clear</option><option value="rainy">rainy</option><option value="overcast">overcast</option><option value="undefined">undefined</option>
          </select></label>
          <span className="toolbar-count">{result?.total?.toLocaleString() || 0} images</span>
        </div>
        {loading ? <div className="status-message">이미지 목록 불러오는 중…</div> : result?.items.length ? (
          <section className="panel">
            <div className="table-wrap"><table><thead><tr><th>Image key</th><th>해상도</th><th>Weather</th><th>Scene</th><th>Time of day</th><th></th></tr></thead><tbody>
              {result.items.map((image) => <tr key={image.image_key}><td className="primary-cell">{image.image_key}</td><td>{image.width} × {image.height}</td><td><span className="pill">{image.weather}</span></td><td>{image.scene}</td><td>{image.timeofday}</td><td><button className="text-button" onClick={() => onOpenViewer(selected, image.image_key)}>열기 <ArrowRight size={14} /></button></td></tr>)}
            </tbody></table></div>
            <div className="pagination"><span>페이지 {result.page} / {Math.max(1, Math.ceil(result.total / result.page_size))}</span><div><button className="icon-button" disabled={page <= 1} onClick={() => setPage((value) => value - 1)} aria-label="이전 페이지"><ArrowLeft size={16} /></button><button className="icon-button" disabled={page * result.page_size >= result.total} onClick={() => setPage((value) => value + 1)} aria-label="다음 페이지"><ArrowRight size={16} /></button></div></div>
          </section>
        ) : <div className="panel empty-state"><Database size={24} /><b>표시할 데이터가 없습니다</b><span>JSONL 데이터셋을 먼저 DB에 적재하세요.</span></div>}
      </StatusMessage>
    </>
  );
}
