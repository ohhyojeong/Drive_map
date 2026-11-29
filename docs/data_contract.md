# 데이터 계약 요약

AI와 backend는 코드를 import하지 않고 이 파일 계약으로만 연결합니다. 상세 규칙은 [adplat_design.md](../adplat_design.md)의 9절을 기준으로 합니다.

## 공통 규칙

- UTF-8 JSON Lines는 한 줄에 객체 하나입니다.
- `image_key`는 확장자가 없는 파일명이며 dataset 안에서 유일합니다.
- 박스는 원본 이미지 기준 절대 픽셀 `[x1, y1, x2, y2]`입니다.
- 클래스는 소문자 `snake_case`; 좌표는 우상향(x2>x1, y2>y1)이어야 합니다.

## Dataset (`data/processed/{dataset_key}/`)

- `manifest.jsonl`: 이미지마다 한 줄. `image_key`, `file`, `width`, `height`, `split`, `weather`, `scene`, `timeofday`
- `gt.jsonl`: GT마다 한 줄. `gt_id`, `image_key`, `class`, `bbox`, `occluded`, `truncated`
- `meta.json`: `schema_version`, `dataset_key`, `source`, `split`, counts, 속성 분포
- `file`은 `data/` 기준 상대 경로입니다.

## Run (`experiments/runs/{run_id}/`)

- `run.json`: 모델과 데이터셋 설정 스냅샷. `run_id`, `dataset_key`, `model_name`, `model_family`를 포함합니다.
- `predictions.jsonl`: `pred_id`, `image_key`, `class`, `score`, `bbox`
- `matches.jsonl`: `image_key`, `outcome`, `class`, `pred_id`, `gt_id`, `iou`, `score`, `error_type`
- `metrics.json`: `rows` 배열. 행은 `slice`, `class`, `n_images`, `n_gt`, `mAP50`, `mAP50_95`, `precision`, `recall`을 포함합니다.

backend는 적재 전에 파일, 클래스, 이미지 키, 박스 범위를 검사합니다. 예측은 설정된 confidence 컷오프(기본 0.1) 이상만 DB에 보관하며 원본 파일은 그대로 유지합니다.
