"""Smoke tests for the demo. Run via `pytest -q` from the repo root."""

from __future__ import annotations

import os

# Force mock mode for tests so we never reach out to the network.
os.environ["FLO_MOCK"] = "1"

from fastapi.testclient import TestClient

from main import app, is_mock_mode

client = TestClient(app)

WALLET = "0x4a8B70fa12cC3d9d3c9b22Ac019bE40a7d11c5bE"
BAD_WALLET = "not-an-address"


def test_mock_mode_active():
    assert is_mock_mode() is True


def test_healthz():
    res = client.get("/healthz")
    assert res.status_code == 200
    body = res.json()
    assert body["ok"] is True
    assert body["mock"] is True


def test_tokenize_returns_mock_mint():
    res = client.post(
        "/tokenize",
        json={"asset": "AAPL", "quantity": 10, "wallet": WALLET},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["asset"] == "AAPL"
    assert body["status"] == "settled"
    assert body["mock"] is True
    assert body["id"].startswith("mnt_mock_")


def test_tokenize_rejects_bad_wallet():
    res = client.post(
        "/tokenize",
        json={"asset": "AAPL", "quantity": 10, "wallet": BAD_WALLET},
    )
    assert res.status_code == 400


def test_positions_returns_mock_list():
    res = client.get(f"/positions/{WALLET}")
    assert res.status_code == 200
    body = res.json()
    assert body["mock"] is True
    assert isinstance(body["data"], list)
    assert any(p["token"] == "fAAPL" for p in body["data"])


def test_positions_rejects_bad_wallet():
    res = client.get(f"/positions/{BAD_WALLET}")
    assert res.status_code == 400
