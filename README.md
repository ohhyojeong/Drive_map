# DriveLab — Autonomous Driving AI Data Platform

BDD100K 객체 탐지 실험과 조건별 실패 분석을 위한 개인용 워크벤치입니다. AI 작업은 `ai/`에서 오프라인으로 수행하고, 생성한 JSONL/JSON 파일을 `backend/`로 적재합니다. 웹 API와 frontend는 PyTorch를 설치하지 않습니다.

## 프로젝트 구조

- `ai/`: BDD100K 변환, 추론·평가 실험 코드
- `backend/`: FastAPI API, SQLAlchemy 모델, JSONL 적재 CLI
- `frontend/`: React/Vite 대시보드와 이미지/실패 탐색
- `data/`: 원본·변환 데이터 (git 제외)
- `experiments/`: 실험 설정과 로컬 run 산출물
- `docs/`: 데이터 계약 및 로컬 실행 가이드

자세한 요구사항과 설계 결정은 [adplat_design.md](./adplat_design.md)를 참고하세요.

## Backend (PowerShell)

```powershell
cd C:\ai_scaffold\backend
python --version
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
python -m uvicorn main:app --reload
```

Python 3.11 이상을 사용하세요. `.env`에서 `DATABASE_URL`을 비워 두면 개발용 SQLite를 사용하며, 서버 시작 시 DB 테이블과 클래스가 준비됩니다. 별도 MySQL 설치 없이 바로 실행할 수 있습니다. MySQL을 사용할 때는 `mysql+pymysql://...` 연결 문자열을 설정하세요. API 문서는 `http://127.0.0.1:8000/docs`에 있습니다.

변환된 데이터 적재:

```powershell
python -m scripts.load_dataset --dataset-key bdd100k_val
python -m scripts.ingest_run --run-dir ..\experiments\runs\<run_id>
```

## Frontend (PowerShell)

```powershell
cd C:\ai_scaffold\frontend
npm install
if (!(Test-Path .env)) { Copy-Item .env.example .env }
npm run dev
```

별도 PowerShell 창에서 실행하고, 표시되는 주소(기본 `http://localhost:5173`)를 브라우저에서 여세요. 기본 API 주소는 `http://localhost:8000/api/v1`입니다. backend도 실행 중이어야 하며, 변경하려면 `frontend/.env`의 `VITE_API_BASE_URL`을 설정하세요.

## AI 환경

AI 가상환경과 의존성은 웹 backend와 분리되어 있습니다. `ai/requirements.txt`에 PyTorch를 넣지 않았으며, CUDA 빌드는 사용 환경에 맞춰 PyTorch 공식 설치 안내로 별도 설치합니다.
