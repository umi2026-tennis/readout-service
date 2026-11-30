from fastapi.testclient import TestClient

from readout_service.api import app

client = TestClient(app)


def test_health_says_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_analyze_returns_lift():
    body = {"control_conversions": 100, "control_visitors": 1000,
            "treatment_conversions": 120, "treatment_visitors": 1000}
    response = client.post("/analyze", json=body)
    assert response.status_code == 200
    data = response.json()
    assert round(data["lift"], 2) == 0.20
    assert 0 < data["p_value"] < 1


def test_negative_counts_are_rejected():
    body = {"control_conversions": -5, "control_visitors": 1000,
            "treatment_conversions": 120, "treatment_visitors": 1000}
    response = client.post("/analyze", json=body)
    assert response.status_code == 422


def test_more_conversions_than_visitors_is_rejected():
    body = {"control_conversions": 2000, "control_visitors": 1000,
            "treatment_conversions": 120, "treatment_visitors": 1000}
    response = client.post("/analyze", json=body)
    assert response.status_code == 422