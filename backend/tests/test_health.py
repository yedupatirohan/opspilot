from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.main import create_app


def test_health_reports_ok() -> None:
    response = TestClient(create_app()).get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_model_is_configurable() -> None:
    app = create_app()
    app.dependency_overrides[get_settings] = lambda: Settings(llm_model="deepseek-r1:1.5b")
    assert TestClient(app).get("/api/health").json()["model"] == "deepseek-r1:1.5b"
