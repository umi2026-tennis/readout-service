from fastapi.testclient import TestClient

from readout_service import protect
from readout_service.api import app

client = TestClient(app)

GOOD_BODY = {"control_conversions": 100, "control_visitors": 1000,
             "treatment_conversions": 120, "treatment_visitors": 1000}


def test_wrong_key_is_rejected(monkeypatch):
    monkeypatch.setattr(protect, "SERVICE_API_KEY", "secret-123")
    response = client.post("/analyze", json=GOOD_BODY, headers={"X-API-Key": "wrong"})
    assert response.status_code == 401


def test_right_key_is_accepted(monkeypatch):
    monkeypatch.setattr(protect, "SERVICE_API_KEY", "secret-123")
    response = client.post("/analyze", json=GOOD_BODY, headers={"X-API-Key": "secret-123"})
    assert response.status_code == 200


def test_too_many_summaries_get_429(monkeypatch):
    monkeypatch.setattr(protect, "MAX_SUMMARIES_PER_MINUTE", 0)
    response = client.post("/summarize", json=GOOD_BODY)
    assert response.status_code == 429