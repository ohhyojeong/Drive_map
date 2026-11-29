# Autonomous Driving AI Data Platform 설계서

자율주행 탐지 모델 실험·비교·실패 분석 워크벤치 (가칭)

- 문서 버전: v0.1 (초안)
- 작성일: 2026-11-29
- 성격: 개인 프로젝트. 이 문서의 "결정"은 확정, "미결정"은 진행하며 정한다.

---

## 1. 프로젝트 목적

주행 이미지에서 **객체 탐지 모델 여러 개를 같은 조건으로 돌리고, 어디서 왜 틀리는지 직접 들여다보며 공부하기 위한 개인용 워크벤치**를 만든다.

- 모델을 직접 돌리고, 평가 지표(IoU, TP/FP/FN, AP)를 직접 구현해 보며 이해한다.
- 데이터셋의 구조와 분포(조건별 분포, 클래스 불균형)를 직접 확인한다.
- 풀스택(React / FastAPI / MySQL)과 AI(PyTorch / OpenCV)를 하나의 프로젝트로 연결한다.

서비스 출시가 목적이 아니다. 기준은 "서비스로서 그럴듯한가"가 아니라 **"내가 실험하고 배우는 데 도움이 되는가"** 이다.

## 2. 사용자

- **주 사용자: 본인 1명.** 모델 실험과 데이터 학습이 주 용도.
- 부차적 열람자: 포트폴리오·면접 데모를 보는 사람 (읽기 전용).
- 회원가입, 로그인, 멀티유저는 범위 밖이다.

## 3. 문제 정의

- 전체 mAP 하나만으로는 모델의 약점이 보이지 않는다. 야간, 비, 작은 객체, 가림 같은 **조건별로 성능이 어떻게 갈리는지**와 **실패 사례가 무엇인지** 찾기가 번거롭다.
- 이 도구는 다음 질문에 답하는 것을 목표로 한다.
  > "어떤 조건에서 어떤 모델이 약한가?"
- FiftyOne, Roboflow, W&B 같은 기존 도구와 경쟁하려는 것이 아니다. 차별점은 **직접 구현하며 학습한다는 점**과 **조건별 실패 분석에 집중한다는 점**이다.

## 4. 핵심 기능과 MVP 범위

### 4.1 MVP 포함

1. 데이터셋 적재와 조건별 통계 페이지 (클래스, 주야, 날씨, 장면 분포)
2. 오프라인 추론 스크립트로 예측 결과 생성
3. 이미지 뷰어: GT/예측 오버레이, 모델 토글, confidence 슬라이더
4. 평가 스크립트: 전체·클래스별·조건별 AP, 박스 단위 TP/FP/FN 판정
5. 모델 비교 페이지 (같은 프레임에서 모델별 예측 나란히 보기, 조건별 지표 표)
6. 실패 사례 검색 (조건 + 모델 + 결과 유형, 예: 야간 + 보행자 + 모델 A만 miss)
7. 실행(run) 이력 기록: 모델, 설정, 데이터 버전

### 4.2 MVP 제외 (후순위)

- 임의 영상·이미지 업로드, 영상 처리
- Semantic Segmentation
- 위험 상황 "자동 분류" (처음에는 조건 태그 기반 필터로 대체)
- 실시간 추론, 배포, 인증/권한, 멀티유저
- 실험 관리 시스템 자체 구현 (run 기록으로 충분)

### 4.3 완료 기준

> "야간 + 보행자 + 모델 A만 miss"를 검색해서, 이미지에 GT와 예측을 겹쳐 확인하고, 모델 간 차이에 대한 결론을 낼 수 있으면 MVP 완료.

### 4.4 단계별 로드맵

| 단계 | 내용 | 산출물 |
|---|---|---|
| 1. 데이터 이해 | BDD100K 서브셋 변환, 메타데이터를 DB에 적재, 조건별 통계 페이지 | `manifest.jsonl`, `gt.jsonl`, 통계 페이지 |
| 2. 모델 1개 추론 | 사전학습 모델 하나로 추론, 결과 저장, 오버레이 확인 | `predictions.jsonl`, 뷰어 |
| 3. 모델 비교 | 모델 추가, 직접 구현한 지표 계산, 조건별 성능 표 | `matches.jsonl`, `metrics.json`, 비교 페이지 |
| 4. 실패 분석 | 조건 태그 + 필터 검색 | 실패 사례 검색 페이지 |
| 5. (선택) 확장 | 파인튜닝 모델 추가, 오류 유형(TIDE식) 분류 | |

진행 상황 (2026-11-29 기준)
- [x] BDD100K 변환 스크립트와 테스트 (`ai/scripts/convert_bdd.py`)
- [ ] `box_iou`, `match_image` 직접 구현 (`ai/evaluation/matching.py`)
- [ ] AP 계산, pycocotools 교차검증

## 5. 기술 스택과 환경

| 영역 | 기술 |
|---|---|
| Frontend | React + Vite + Tailwind (JavaScript) |
| Backend | FastAPI |
| Database | MySQL + SQLAlchemy (+ Alembic) |
| AI | PyTorch, OpenCV, Ultralytics, torchvision |
| 하드웨어 | RTX 3060 12GB (CUDA) |

- 가상환경은 **둘로 분리**한다: `backend`(웹)와 `ai`(torch, CUDA). 의존성 파일도 각각 둔다.
- 3060 12GB 기준 현실 범위: 추론은 여유, 파인튜닝은 s~m 크기 모델, 입력 640, 배치 8~16, AMP 사용. RT-DETR-L 파인튜닝은 배치를 작게 잡아야 한다.

## 6. 데이터셋과 모델

### 6.1 데이터셋 (결정)

- **BDD100K** 서브셋. 평가용은 공식 val 10,000장, 파인튜닝용은 train에서 10,000~20,000장을 무작위(시드 고정)로 추출.
- 탐지 클래스 10개: `pedestrian, rider, car, truck, bus, train, motorcycle, bicycle, traffic_light, traffic_sign`
- 이미지 속성(`weather`, `scene`, `timeofday`)을 조건별 분석에 사용한다.
- 다운로드는 가입이 필요하고 라이선스는 연구용이다. 약관은 직접 확인한다.
- 이미지 단위(프레임)로 시작한다. 영상 처리는 나중.

### 6.2 비교 모델 (결정)

| 모델 | 구조 | 비고 |
|---|---|---|
| YOLO11s (Ultralytics) | one-stage, 속도형 | 파인튜닝 대상. AGPL-3.0 (개인 학습은 무방, 배포 시 확인) |
| RT-DETR-L | 트랜스포머 기반 | 3060에서는 배치를 작게 |
| Faster R-CNN R50-FPN (torchvision) | two-stage, 고전적 | 순수 PyTorch라 코드 분석에 좋음 |

- 파인튜닝은 **YOLO11s 하나만** 한다. 비교 대상은 "COCO 사전학습 그대로"와 "BDD 파인튜닝" 두 버전. 총 run은 4개.
- 사전학습(COCO) 모델은 `rider`, `traffic_sign`을 낼 수 없다. 모델마다 평가 가능한 클래스가 다르므로, **모델 간 비교는 공통 클래스만으로 계산한 지표**로 한다. 또 COCO의 `person`이 `rider`를 잡으면 `pedestrian`의 FP로 판정된다. 이는 모델 오류가 아니라 클래스 체계 차이이므로 해석에 주의한다.

### 6.3 평가 조건 통일 원칙

- 모든 모델에 같은 데이터, 같은 저신뢰 임계값(0.001), 같은 최대 검출 수(100), 가능한 한 같은 입력 해상도(목표 640)를 적용한다.
- 구조상 통일이 불가능한 항목(예: RT-DETR은 NMS가 없음)은 `run.json`에 그대로 기록한다.
- 매칭(TP/FP/FN) 운영점은 **IoU 0.5, confidence 0.25** 로 고정한다.

## 7. 아키텍처와 데이터 흐름

`ai/`와 `backend/`는 **서로 import하지 않고 파일 계약으로만 연결**한다.

```
data/processed/{dataset_key}/ (manifest, gt)
        │
        ▼
ai/scripts/run_inference.py   → experiments/runs/{run_id}/predictions.jsonl
ai/scripts/run_evaluation.py  → experiments/runs/{run_id}/matches.jsonl, metrics.json
        │
        ▼
backend/scripts/ingest_run.py → MySQL
        │
        ▼
FastAPI → React (DB만 조회)
```

- 추론과 평가는 **오프라인 스크립트**로 돌리고 웹은 결과만 보여준다 (3060과 웹 서버를 분리).
- 장점: `ai/`는 MySQL 없이 실행·테스트되고, 파일이 곧 실험 기록이 되며, backend는 torch가 필요 없다.
- 대가: 적재 단계가 하나 늘어난다. 대신 파일 형식(계약)을 먼저 확정해야 한다.

## 8. 폴더 구조

```
AI-Fullstack-Project/
├── frontend/
│   ├── public/
│   └── src/
│       ├── api/            # client.js, datasets.js, runs.js ...
│       ├── components/     # common/, viewer/, compare/, failures/
│       ├── contexts/
│       ├── hooks/
│       ├── layouts/
│       ├── pages/
│       ├── utils/
│       └── App.jsx
│
├── backend/                # 웹 API 전용 (torch 없음)
│   ├── main.py
│   ├── requirements.txt
│   ├── alembic/
│   ├── scripts/            # ingest_run.py, load_dataset.py
│   ├── tests/
│   └── app/
│       ├── core/           # config.py
│       ├── db/             # database.py, models/, schemas/, crud/
│       ├── routers/        # datasets.py, images.py, runs.py, metrics.py
│       ├── services/
│       └── utils/
│
├── ai/                     # 추론·평가·학습 (DB와 backend를 모름)
│   ├── requirements.txt
│   ├── models/
│   ├── preprocessing/      # bdd100k.py (라벨 변환 로직)
│   ├── inference/
│   ├── postprocessing/
│   ├── evaluation/         # matching.py, metrics.py
│   ├── training/
│   ├── scripts/            # convert_bdd.py, run_inference.py, run_evaluation.py, train.py
│   └── tests/
│
├── data/                   # 입력 데이터만 (gitignore)
│   ├── raw/
│   ├── processed/          # classes.json, {dataset_key}/manifest.jsonl, gt.jsonl, meta.json
│   ├── annotations/
│   └── thumbnails/
│
├── experiments/
│   ├── configs/            # 실험 yaml (커밋)
│   ├── notebooks/
│   └── runs/{run_id}/      # run.json, predictions.jsonl, matches.jsonl, metrics.json, log, checkpoints/
│
├── docs/
├── .env.example
├── .gitignore
└── README.md
```

### 개념 정리

| 개념 | 의미 | 위치 |
|---|---|---|
| dataset | 이미지 + GT + 조건 태그 | `data/`, DB |
| run | 모델 + 설정 + 데이터로 한 번 돌린 실행 | 파일: `experiments/runs/{run_id}/`, 요약: DB `runs` |
| prediction | run이 낸 박스 단위 결과 | `predictions.jsonl` → DB |
| match | 운영점에서의 TP/FP/FN 판정 | `matches.jsonl` → DB |
| metric | run의 평가 결과 (전체, 클래스별, 조건별) | `metrics.json` → DB |

`experiments/`는 파일 저장소, DB의 `runs`는 검색용 색인이다. `projects`, `analyses` 개념은 쓰지 않는다 (`runs`로 통일).

### 의존 방향 규칙

- `ai`와 `backend`는 서로 import 금지. 공유하는 것은 파일 형식뿐.
- backend: `routers → services → crud` 순서로만 호출. `routers`는 DB를 직접 건드리지 않는다.
- frontend: 기능(`viewer`, `compare`, `failures`)끼리 서로 직접 참조하지 않는다.
- 인증 관련 파일(`auth.py`, `security.py`)은 필요해질 때까지 만들지 않는다.

## 9. 데이터 계약 (ai ↔ backend)

### 9.1 공통 규칙

- JSON Lines는 한 줄에 객체 하나, UTF-8. 모르는 필드는 읽는 쪽이 무시한다.
- `schema_version`은 JSONL 줄마다 넣지 않고 같은 폴더의 `meta.json`(데이터셋)과 `run.json`(실행)에 적는다.
- **박스는 `[x1, y1, x2, y2]` 절대 픽셀 float, 원본 이미지 기준, 좌상단 원점.** 소수 둘째 자리까지 (score는 넷째 자리).
- `image_key`는 파일명에서 확장자를 뗀 문자열 (데이터셋 안에서 유일). **파일에는 DB의 정수 ID를 쓰지 않는다.**
- 클래스 이름은 소문자 snake_case 10개. `data/processed/classes.json`에서 id 1~10, **id 0은 "all" 예약**.
- 시각은 ISO 8601 UTC.
- 면적 구간(small/medium/large)은 COCO 기준(32², 96² 픽셀)이며, 파일에 저장하지 않고 ingest·evaluation이 박스 면적으로 계산한다.

### 9.2 데이터셋 계약 (`data/processed/{dataset_key}/`)

| 파일 | 단위 | 주요 필드 |
|---|---|---|
| `manifest.jsonl` | 이미지당 한 줄 (GT 없는 이미지 포함) | `image_key, file, width, height, split, weather, scene, timeofday` |
| `gt.jsonl` | 박스당 한 줄 | `gt_id, image_key, class, bbox, occluded, truncated` |
| `meta.json` | 데이터셋 | `schema_version, dataset_key, source, split, sample, counts, attributes` |

- `file`은 **`data/` 폴더 기준 상대 경로** (예: `raw/bdd100k/images/100k/val/xxx.jpg`).
- `gt_id`는 `{image_key}:{순번}`.

### 9.3 실행 계약 (`experiments/runs/{run_id}/`)

| 파일 | 단위 | 내용 |
|---|---|---|
| `run.json` | run | 설정 스냅샷: `model_name, model_family, weights, pretrained_on, finetuned, parent_run_id, dataset_key, imgsz, conf_thres, nms_iou, max_det, class_mapping, evaluated_classes, seed, device, versions, latency_ms, started_at, finished_at, notes` |
| `predictions.jsonl` | 박스당 한 줄 | `pred_id, image_key, class, score, bbox` — **conf 0.001까지 전부 저장** (AP 계산용) |
| `matches.jsonl` | 판정당 한 줄 | `image_key, outcome(TP/FP/FN), error_type, class, pred_id, gt_id, iou, score` |
| `metrics.json` | run | 헤더(`eval_config`) + 평평한 `rows` |

- `matches`: FN은 `pred_id`가 null, FP는 `gt_id`가 null. `error_type`은 처음엔 null (이후 `localization / classification / duplicate / background / missed`).
- `metrics.rows` 한 줄: `slice, class, n_images, n_gt, mAP50, mAP50_95, precision, recall`
  - `slice`는 `all`, `weather=rainy`, `size=small`, `timeofday=night&weather=rainy`처럼 `키=값`을 `&`로 잇는다.
  - **`n_gt`를 반드시 같이 적어** 표본이 적은 슬라이스의 수치를 과신하지 않는다.

### 9.4 Ingest 규칙 (`backend/scripts/ingest_run.py`)

- DB에는 **confidence ≥ 0.1** 인 예측만 적재한다 (옵션으로 조정). 전체 예측은 파일에 남아 AP 재계산이 가능하다.
- 같은 `run_id`로 다시 실행해도 안전해야 한다: 한 트랜잭션 안에서 해당 run의 기존 행을 지우고 다시 넣는다.
- 적재 전에 검증한다. 알 수 없는 `image_key`나 클래스, 이미지 범위를 벗어난 박스가 있으면 조용히 넘기지 말고 **실패**시킨다.

## 10. DB 개요 (MySQL)

| 테이블 | 핵심 컬럼 | 인덱스 |
|---|---|---|
| `classes` | id(1~10, 0 = 'all'), name | name unique |
| `datasets` | id, dataset_key(unique), name, split, image_count, root_path | |
| `images` | id, dataset_id, image_key, file_path, thumb_path, width, height, weather, scene, timeofday | unique(dataset_id, image_key), (dataset_id, timeofday, weather) |
| `gt_boxes` | id, image_id, gt_id, class_id, x1,y1,x2,y2, area, size_bucket, occluded, truncated | (image_id), (class_id, size_bucket) |
| `runs` | id, run_id(unique), model_name, model_family, pretrained_on, finetuned, parent_run_id, dataset_id, imgsz, conf_thres, nms_iou, latency_ms, params(JSON), started_at, finished_at, notes | |
| `predictions` | id(BIGINT), run_id, image_id, pred_id, class_id, score, x1,y1,x2,y2 | (run_id, image_id), (run_id, class_id, score) |
| `matches` | id(BIGINT), run_id, image_id, outcome, error_type, class_id, pred_row_id, gt_row_id, iou, score | (run_id, outcome, class_id), (run_id, image_id), (gt_row_id, run_id) |
| `metrics` | id, run_id, slice_key, class_id, n_images, n_gt, mAP50, mAP50_95, precision, recall | unique(run_id, slice_key, class_id) |

설계 포인트
- **모델 간 비교는 `matches.gt_row_id`로 푼다.** "A는 맞고 B는 틀린 GT"는 같은 `gt_row_id`로 두 run을 조인하면 나온다. 이 플랫폼의 핵심 쿼리라서 `(gt_row_id, run_id)` 인덱스를 처음부터 둔다.
- `metrics.class_id`는 NULL 대신 **0(= all)** 을 쓴다. MySQL unique 인덱스는 NULL을 서로 다른 값으로 취급해 중복 행이 들어가기 때문이다.
- 자주 쓰는 필터인 `weather/scene/timeofday`는 태그 테이블로 정규화하지 않고 `images`의 컬럼으로 둔다.
- 마스크 등 큰 산출물은 파일로 저장하고 DB에는 경로만 둔다.
- `matches`와 `predictions` 목록 API는 처음부터 페이지네이션으로 만든다.

## 11. 파일 및 이름 규칙

| 대상 | 규칙 | 예 |
|---|---|---|
| Python 파일·함수·변수 | `snake_case` | `run_inference.py`, `match_image` |
| Python 클래스 | `PascalCase` | `ConvertStats` |
| React 컴포넌트 | `PascalCase.jsx` | `ImageViewer.jsx` |
| React 훅 | `useXxx.js` | `useRunList.js` |
| 그 외 JS 유틸·API 모듈 | `camelCase.js` | `datasets.js`, `drawBoxes.js` |
| DB 테이블 | 복수형 `snake_case` | `images`, `predictions`, `runs` |
| DB 외래키 | 단수형 + `_id` | `image_id`, `run_id` |
| API 경로 | `/api/v1/` + 복수 명사 `kebab-case` | `/api/v1/runs` |
| 데이터셋 키 | `{데이터}_{split/크기}` | `bdd100k_val`, `bdd100k_train10k` |
| run ID | `{모델}_{데이터}_{날짜}_{태그}` | `yolo11s_bdd10k_20261205_ft01` |
| 체크포인트 | `experiments/runs/{run_id}/checkpoints/best.pt` | |
| 실험 설정 | `experiments/configs/{모델}_{목적}.yaml` | `yolo11s_finetune.yaml` |

## 12. 코딩 규칙

공통
- 식별자는 영어, 주석은 한국어. 주석은 "무엇"이 아니라 **"왜"** 를 적는다.
- 경로, 접속 정보, 임계값은 하드코딩하지 않고 `.env`와 yaml 설정으로 뺀다.
- 시드를 고정하고, 설정은 실험 기록(`run.json`)에 함께 저장한다.
- **박스 좌표는 `xyxy` 절대 픽셀 float 하나로 통일**한다. YOLO·COCO 형식 변환은 입출력 경계에서만 한다. (어기면 지표가 조용히 틀어진다.)

Python (`ai`, `backend`)
- Python 3.11+, 타입 힌트 필수, 포맷과 린트는 `ruff`.
- IoU, 매칭, AP 계산 함수는 `pytest`로 테스트한다. 손으로 계산한 기대값과 비교한다.

JavaScript (`frontend`)
- JavaScript(`.jsx`)로 진행한다. TypeScript strict / `any` 금지 규칙은 **적용하지 않는다**.
- `ESLint` + `Prettier`를 사용한다.
- 박스, 지표, 필터 같은 데이터 모양은 `docs/`에 한 번 적어 둔다.
- API 호출은 `src/api/`에서만 한다 (`client.js` 공통 설정 + 도메인별 파일).
- 박스를 캔버스에 그리는 로직은 `components/viewer/`에 둔다. 이미지 목록은 가상 스크롤 + 서버 페이지네이션, 썸네일은 미리 생성한다.

의존성
- `backend/requirements.txt`와 `ai/requirements.txt`를 분리하고 가상환경도 둘로 나눈다. torch는 CUDA 빌드를 공식 안내에 맞춰 따로 설치한다.

## 13. Git 규칙

- `main`은 항상 실행 가능한 상태를 유지한다. 작업은 브랜치에서 한다.
- 브랜치 접두어: `feat/`, `fix/`, `exp/`, `docs/`, `chore/`
- 커밋 메시지는 **Conventional Commits**: `type(scope): 한국어 요약`
  - scope는 `ai`, `backend`, `frontend`, `docs` 중 하나. 예: `feat(frontend): confidence 슬라이더 추가`
- 커밋 하나에는 목적 하나만 담는다. "여러 가지 수정" 커밋은 금지.
- 브랜치는 squash merge하고, 병합할 때 한 줄 요약을 남긴다.
- **커밋하지 않는 것**: `.env`, `data/`, 가중치·체크포인트, 예측 결과 덩어리(`predictions.jsonl` 등), `node_modules`
- **커밋하는 것**: 코드, `experiments/configs/*.yaml`, `.env.example`, 문서
- 마일스톤마다 태그를 붙인다: `v0.1-stats`, `v0.2-inference`, `v0.3-compare`, `v0.4-failures`

## 14. AI 작성 규칙

학습이 목적이므로 핵심 원칙은 **"AI가 대신 배우게 하지 않는다"** 이다.

직접 먼저 짜는 부분 (AI는 작성 후 리뷰만)
- `box_iou`, TP/FP/FN 매칭, AP 계산
- DB 스키마의 핵심 결정, 파일 계약(형식)

AI에게 맡겨도 되는 부분
- 보일러플레이트, UI 레이아웃과 Tailwind 스타일, CRUD 라우터
- 데이터 변환 스크립트, 테스트 초안

작업 방식
- 요청은 **한 번에 기능 하나**로 하고, 이 문서의 규칙(좌표 형식, 폴더 구조, 네이밍)을 함께 알려 준다.
- 이해하지 못한 코드는 병합하지 않는다. 실행하고 테스트한 뒤에 커밋한다.
- 라이브러리와 API 버전은 AI의 말만 믿지 말고 **공식 문서로 확인**한다.
- 지표 값은 pycocotools 같은 레퍼런스 구현과 **교차검증**한다.
- MVP 밖 기능을 AI가 슬쩍 추가하면 되돌린다.
- 키, 개인 경로, 비공개 데이터는 AI에 붙여넣지 않는다.

## 15. 한계와 주의점

- **COCO 사전학습 모델 비교의 공정성**: 6.2절 참고. 공통 클래스 기준 지표를 쓰고, `n_gt`를 같이 본다.
- **슬라이더와 TP/FP 색상의 어긋남**: `matches`는 confidence 0.25 기준으로만 계산된다. 뷰어에서 슬라이더를 0.25 아래로 내리면 새로 나타나는 박스는 판정이 없는 회색 박스다. UI에 "판정 기준: conf 0.25"를 표시한다.
- **라벨 품질**: 데이터셋 GT에도 오류가 있어서 "모델이 틀렸다"가 사실 라벨 오류일 수 있다.
- **용량**: 이미지와 예측 결과를 합치면 수십 GB가 될 수 있다. 서브셋 용량과 디스크 여유를 먼저 확인한다.
- **스코프 확장 경계**: 처음 약속한 범위(탐지 + 비교 + 실패 분석)를 지킨다. 세그멘테이션은 탐지가 안정된 뒤에.
- **UI 몰입 주의**: 평가 파이프라인을 CLI로 먼저 완성하고, 그다음 UI를 얹는다.

## 16. 미결정 사항

| 항목 | 현재 값 / 메모 |
|---|---|
| BDD100K 라벨 파일 경로와 형식 | 다운로드 방식에 따라 다름. 실제 파일 확인 후 `convert_bdd.py` 인자로 지정 |
| 매칭 운영점 (IoU 0.5, conf 0.25) | 초기값. 분석하며 조정 가능 |
| DB 적재 confidence 컷오프 (0.1) | 초기값. ingest 옵션 |
| 모델별 입력 해상도 통일 범위 | 목표 640, 모델별 예외는 `run.json`에 기록 |
| RT-DETR-L 파인튜닝 여부 | MVP 이후 |
| 오류 유형(`error_type`) 분류 | MVP 이후 |
