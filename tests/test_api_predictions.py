from fastapi.testclient import TestClient
from src.serving.app import app

client = TestClient(app)


def test_api_predictions_basic():
    # Request a short known range
    r = client.get('/api/predictions', params={'start': '2026-01-10', 'end': '2026-01-12', 'method': 'climatology'})
    assert r.status_code == 200
    data = r.json()
    assert 'predictions' in data
    preds = data['predictions']
    assert isinstance(preds, list)
    assert len(preds) >= 1
    # check keys
    for rec in preds:
        assert 'date' in rec and 'predicted_cost' in rec and 'tavg' in rec
