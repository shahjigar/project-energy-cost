import io
import json
import pandas as pd
from fastapi.testclient import TestClient

from src.serving.app import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    data = r.json()
    assert "status" in data


def test_predict_json():
    payload = [
        {"date": "2025-01-01", "tavg": 2.0},
        {"date": "2025-01-02", "tavg": 3.5},
    ]
    r = client.post("/predict", json=payload)
    assert r.status_code == 200
    data = r.json()
    assert "predictions" in data
    assert len(data["predictions"]) == 2
    for rec in data["predictions"]:
        assert "predicted_cost" in rec


def test_predict_upload_csv():
    csv = "date,tavg\n2025-01-01,2.0\n2025-01-02,3.5\n"
    files = {"file": ("forecast.csv", csv, "text/csv")}
    r = client.post("/predict/upload", files=files)
    assert r.status_code == 200
    data = r.json()
    assert "predictions" in data
    assert len(data["predictions"]) == 2
    for rec in data["predictions"]:
        assert "predicted_cost" in rec