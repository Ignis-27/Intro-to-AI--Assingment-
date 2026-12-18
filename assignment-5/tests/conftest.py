import json
from pathlib import Path

import pytest

from app import etl, settings
from app.lots import LotStore
from app.model import Predictor
from app.service import PredictService

FIXTURES = Path(__file__).parent / "fixtures"
ROOT = settings.ROOT


@pytest.fixture(scope="session")
def example() -> dict:
    return json.loads((ROOT / "artifacts" / "example.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def predictor() -> Predictor:
    if not settings.model_path().exists():
        pytest.skip("models/model.joblib missing (git-ignored): copy it from ../assignment-4/artifacts/")
    return Predictor.load(settings.model_path(), settings.metadata_path())


@pytest.fixture(scope="session")
def fixture_lots(tmp_path_factory) -> Path:
    """Import the small real-data fixture through the real ETL into a temp Parquet table."""
    d = tmp_path_factory.mktemp("lots")
    etl.run([FIXTURES / "pluto_small.csv"], d / "pluto_lots.parquet", d / "rejects.csv")
    return d / "pluto_lots.parquet"


@pytest.fixture(scope="session")
def service(fixture_lots, predictor) -> PredictService:
    return PredictService(LotStore.load(fixture_lots), predictor)


@pytest.fixture(scope="session")
def client(service):
    from fastapi.testclient import TestClient

    from app.main import create_app

    with TestClient(create_app(service)) as c:
        yield c
