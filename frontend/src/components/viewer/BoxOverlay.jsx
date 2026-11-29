export default function BoxOverlay({ image }) {
  return (
    <svg viewBox={`0 0 ${image.width} ${image.height}`} preserveAspectRatio="none" aria-label="Bounding box overlays">
      {image.gt_boxes.map((box) => (
        <g key={`gt-${box.id}`}>
          <rect x={box.bbox[0]} y={box.bbox[1]} width={box.bbox[2] - box.bbox[0]} height={box.bbox[3] - box.bbox[1]} className="box-gt" />
          <text x={box.bbox[0]} y={Math.max(14, box.bbox[1] - 4)} className="box-label gt-label">GT · {box.class_name}</text>
        </g>
      ))}
      {image.predictions.map((box) => (
        <g key={`pred-${box.id}`}>
          <rect x={box.bbox[0]} y={box.bbox[1]} width={box.bbox[2] - box.bbox[0]} height={box.bbox[3] - box.bbox[1]} className={`box-pred ${box.outcome || ""}`} />
          <text x={box.bbox[0]} y={Math.max(14, box.bbox[1] - 4)} className="box-label pred-label">{box.class_name} · {box.score?.toFixed(2)} {box.outcome || ""}</text>
        </g>
      ))}
    </svg>
  );
}
