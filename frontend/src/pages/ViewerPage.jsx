import { useEffect, useState } from "react";
import { getDatasetImage, getDatasetImages, getDatasets } from "../api/datasets.js";
import { imageFileUrl } from "../api/client.js";
import { getRuns } from "../api/runs.js";
import PageHeader from "../components/common/PageHeader.jsx";
import StatusMessage from "../components/common/StatusMessage.jsx";
import BoxOverlay from "../components/viewer/BoxOverlay.jsx";

export default function ViewerPage({ initialDataset = "", initialImage = "", initialRun = "" }) {
  const [datasets, setDatasets] = useState([]);
  const [runs, setRuns] = useState([]);
  const [datasetKey, setDatasetKey] = useState(initialDataset);
  const [images, setImages] = useState([]);
  const [imageKey, setImageKey] = useState(initialImage);
  const [runId, setRunId] = useState(initialRun);
  const [conf, setConf] = useState(0.25);
  const [image, setImage] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([getDatasets(), getRuns()])
      .then(([datasetRows, runRows]) => {
        setDatasets(datasetRows);
        setRuns(runRows);
        const key = initialDataset || datasetRows[0]?.dataset_key || "";
        setDatasetKey(key);
        setRunId(initialRun || runRows[0]?.run_id || "");
      })
      .catch((cause) => setError(cause.message))
      .finally(() => setLoading(false));
  }, [initialDataset, initialImage, initialRun]);

  useEffect(() => {
    if (!datasetKey) return;
    getDatasetImages(datasetKey, { page: 1, page_size: 100 })
      .then((result) => {
        setImages(result.items);
        const nextKey = initialImage || result.items[0]?.image_key || "";
        setImageKey(nextKey);
      })
      .catch((cause) => setError(cause.message));
  }, [datasetKey, initialImage]);

  useEffect(() => {
    if (!datasetKey || !imageKey) { setImage(null); return; }
    setLoading(true);
    getDatasetImage(datasetKey, imageKey, { ...(runId ? { run_id: runId } : {}), conf })
      .then(setImage).catch((cause) => setError(cause.message)).finally(() => setLoading(false));
  }, [datasetKey, imageKey, runId, conf]);

  const currentDataset = datasets.find((dataset) => dataset.dataset_key === datasetKey);
  const runsForDataset = runs.filter((run) => run.dataset_id === currentDataset?.id);
  return (
    <>
      <PageHeader eyebrow="EXPLORE / IMAGE VIEWER" title="이미지 뷰어" description="GT와 모델 예측 박스를 원본 프레임 위에 겹쳐 확인합니다. 판정 기준 confidence는 0.25입니다." />
      <StatusMessage loading={loading && datasets.length === 0} error={error}>
        <div className="viewer-controls panel">
          <label className="field-label">Dataset<select value={datasetKey} onChange={(event) => { setDatasetKey(event.target.value); setImageKey(""); }}>
            {datasets.map((dataset) => <option key={dataset.dataset_key} value={dataset.dataset_key}>{dataset.dataset_key}</option>)}
          </select></label>
          <label className="field-label">Image<select value={imageKey} onChange={(event) => setImageKey(event.target.value)}>
            {images.map((row) => <option key={row.image_key} value={row.image_key}>{row.image_key}</option>)}
          </select></label>
          <label className="field-label">Model run<select value={runId} onChange={(event) => setRunId(event.target.value)}>
            <option value="">GT only</option>{runsForDataset.map((run) => <option key={run.run_id} value={run.run_id}>{run.model_name} · {run.run_id}</option>)}
          </select></label>
          <label className="range-field">Confidence <strong>{conf.toFixed(2)}</strong><input type="range" min="0" max="1" step="0.01" value={conf} onChange={(event) => setConf(Number(event.target.value))} /></label>
        </div>
        {image && <div className="viewer-layout">
          <section className="panel viewer-panel">
            <div className="viewer-stage" style={{ aspectRatio: `${image.width} / ${image.height}` }}>
              <img src={imageFileUrl(datasetKey, imageKey)} alt={`Road scene ${imageKey}`} />
              <BoxOverlay image={image} />
            </div>
            <div className="viewer-legend"><span><i className="legend-gt" /> Ground truth ({image.gt_boxes.length})</span><span><i className="legend-pred" /> Predictions ({image.predictions.length})</span></div>
          </section>
          <aside className="panel image-meta"><p className="eyebrow">FRAME METADATA</p><h2>{image.image_key}</h2><dl><div><dt>Resolution</dt><dd>{image.width} × {image.height}</dd></div><div><dt>Weather</dt><dd>{image.weather}</dd></div><div><dt>Scene</dt><dd>{image.scene}</dd></div><div><dt>Time of day</dt><dd>{image.timeofday}</dd></div></dl><p className="viewer-note">회색 박스는 confidence 슬라이더에서 판정 기준(0.25) 아래로 노출된 예측일 수 있습니다.</p></aside>
        </div>}
      </StatusMessage>
    </>
  );
}
