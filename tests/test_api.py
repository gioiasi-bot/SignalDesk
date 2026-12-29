from fastapi.testclient import TestClient

from signaldesk.api import create_app


def test_sample_api_and_openapi(tmp_path):
    client = TestClient(create_app(tmp_path / "api.sqlite3"))
    assert client.get("/health").json() == {"status": "ok"}
    assert len(client.get("/market-data/sample?days=3").json()) == 3
    assert client.get("/openapi.json").status_code == 200


def test_simulation_api_runs_and_persists_decisions(tmp_path):
    client = TestClient(create_app(tmp_path / "api.sqlite3"))
    response = client.post(
        "/paper-trading/simulate",
        json={
            "initial_cash": 10_000,
            "risk": {"max_position_fraction": 1, "max_order_fraction": 1},
            "bars": [
                {
                    "timestamp": "2024-01-01",
                    "symbol": "SDX",
                    "open": 100,
                    "high": 101,
                    "low": 99,
                    "close": 100,
                    "volume": 10_000,
                }
            ],
            "orders": [
                {
                    "timestamp": "2024-01-01",
                    "symbol": "SDX",
                    "side": "buy",
                    "quantity": 2,
                }
            ],
        },
    )
    assert response.status_code == 200
    assert response.json()["trades"][0]["quantity"] == 2
    assert client.get("/decisions").json()[0]["event"] == "order_filled"
