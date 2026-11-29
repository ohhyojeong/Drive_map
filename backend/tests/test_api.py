import asyncio

from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db.database import Base, get_db
from app.db.models import Dataset, Run
from main import app


def test_health_endpoint():
    async def get_health():
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            return await client.get("/api/v1/health")

    response = asyncio.run(get_health())
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_catalog_endpoints_include_dataset_key():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        dataset = Dataset(
            dataset_key="fixture_val",
            name="Fixture",
            split="val",
            image_count=0,
            root_path=".",
        )
        db.add(dataset)
        db.flush()
        db.add(
            Run(
                run_id="fixture_run",
                model_name="Fixture model",
                model_family="test",
                dataset_id=dataset.id,
                imgsz=640,
                conf_thres=0.25,
            )
        )
        db.commit()

    def override_get_db():
        with Session(engine) as db:
            yield db

    async def get_catalog():
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            return (
                await client.get("/api/v1/datasets"),
                await client.get("/api/v1/runs"),
                await client.get("/api/v1/runs/fixture_run/metrics"),
            )

    app.dependency_overrides[get_db] = override_get_db
    try:
        datasets_response, runs_response, metrics_response = asyncio.run(get_catalog())
    finally:
        app.dependency_overrides.pop(get_db)
        engine.dispose()

    assert datasets_response.status_code == 200
    assert datasets_response.json()[0]["dataset_key"] == "fixture_val"
    assert runs_response.status_code == 200
    assert runs_response.json()[0]["dataset_key"] == "fixture_val"
    assert metrics_response.status_code == 200
    assert metrics_response.json() == []
