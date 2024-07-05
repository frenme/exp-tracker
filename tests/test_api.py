import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

def test_create_experiment():
    response = client.post("/experiments/", json={
        "name": "Test Experiment",
        "description": "Test description"
    })
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Test Experiment"
    assert "id" in data

def test_get_experiments():
    response = client.get("/experiments/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)

def test_log_metric():
    exp_response = client.post("/experiments/", json={
        "name": "Metric Test",
        "description": "Test"
    })
    exp_id = exp_response.json()["id"]
    
    response = client.post(f"/experiments/{exp_id}/metrics/", json={
        "name": "accuracy",
        "value": 0.95,
        "step": 1
    })
    assert response.status_code == 200

def test_log_parameter():
    exp_response = client.post("/experiments/", json={
        "name": "Param Test",
        "description": "Test"
    })
    exp_id = exp_response.json()["id"]
    
    response = client.post(f"/experiments/{exp_id}/parameters/", json={
        "name": "learning_rate",
        "value": "0.001"
    })
    assert response.status_code == 200

def test_get_stats():
    response = client.get("/api/stats")
    assert response.status_code == 200
    data = response.json()
    assert "total_experiments" in data
    assert "total_metrics" in data
    assert "total_artifacts" in data