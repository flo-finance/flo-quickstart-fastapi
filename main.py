"""
flo-quickstart-fastapi

A minimal FastAPI service that mints tokenized US equities through Flo's
sandbox API and reads back live positions. Two endpoints, no SDK, plain
httpx calls so the wire format is visible. Falls back to canned mock
responses when FLO_SANDBOX_KEY is unset (Flo sandbox is in private beta).
"""

import os
import uuid
from datetime import datetime, timezone
from typing import Literal

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

load_dotenv()

BASE_URL = "https://sandbox.flo.finance"
API_KEY = os.environ.get("FLO_SANDBOX_KEY")
PLACEHOLDER_KEY = "sk_test_replace_me"


def is_mock_mode() -> bool:
    return (
        not API_KEY
        or API_KEY == PLACEHOLDER_KEY
        or os.environ.get("FLO_MOCK") == "1"
    )

app = FastAPI(
    title="Flo quickstart, FastAPI",
    description="Mint tokenized US equities through the Flo sandbox.",
    version="0.1.0",
)


class MintRequest(BaseModel):
    asset: str = Field(..., examples=["AAPL"], description="Ticker symbol.")
    quantity: float = Field(..., gt=0, examples=[10])
    wallet: str = Field(..., description="0x-prefixed EVM address.")
    currency: Literal["USDC", "USDT"] = "USDC"
    chain: Literal["base", "arbitrum", "ethereum"] = "base"


def _client() -> httpx.AsyncClient:
    return httpx.AsyncClient(
        base_url=BASE_URL,
        headers={"Authorization": f"Bearer {API_KEY}"},
        timeout=10.0,
    )


def _mock_mint(req: "MintRequest") -> dict:
    return {
        "id": f"mnt_mock_{uuid.uuid4().hex[:12]}",
        "object": "mint",
        "status": "settled",
        "asset": req.asset.upper(),
        "quantity": f"{req.quantity:.6f}",
        "notional_usdc": f"{req.quantity * 184.205:.2f}",
        "contract": {"address": "0x7c1f00000000000000000000000000000000aE09"},
        "settlement": {
            "currency": req.currency,
            "chain": req.chain,
            "wallet": req.wallet,
            "tx_hash": "0xMOCK_a3b1...9e4c",
        },
        "settled_at": datetime.now(tz=timezone.utc).isoformat(),
        "mock": True,
    }


def _mock_positions(wallet: str) -> dict:
    now = datetime.now(tz=timezone.utc).isoformat()
    return {
        "data": [
            {
                "id": "pos_mock_aapl",
                "wallet": wallet,
                "token": "fAAPL",
                "chain": "base",
                "quantity": "100.000000",
                "nav_usdc": "18420.50",
                "yield": {"gross_apy_bps": 0},
                "last_reconciled_at": now,
            },
            {
                "id": "pos_mock_sgov",
                "wallet": wallet,
                "token": "fSGOV",
                "chain": "arbitrum",
                "quantity": "5000.000000",
                "nav_usdc": "503125.00",
                "yield": {"gross_apy_bps": 510},
                "last_reconciled_at": now,
            },
        ],
        "mock": True,
    }


@app.post("/tokenize")
async def tokenize(req: MintRequest):
    if not (req.wallet.startswith("0x") and len(req.wallet) == 42):
        raise HTTPException(400, "wallet must be a 0x-prefixed EVM address.")

    if is_mock_mode():
        return _mock_mint(req)

    async with _client() as flo:
        res = await flo.post(
            "/v1/mint",
            headers={"Idempotency-Key": str(uuid.uuid4())},
            json={
                "asset": req.asset.upper(),
                "quantity": req.quantity,
                "settlement": {
                    "currency": req.currency,
                    "chain": req.chain,
                    "wallet": req.wallet,
                },
            },
        )
    if res.is_error:
        raise HTTPException(res.status_code, res.text)
    return res.json()


@app.get("/positions/{wallet}")
async def positions(wallet: str):
    if not (wallet.startswith("0x") and len(wallet) == 42):
        raise HTTPException(400, "wallet must be a 0x-prefixed EVM address.")

    if is_mock_mode():
        return _mock_positions(wallet)

    async with _client() as flo:
        res = await flo.get("/v1/positions", params={"wallet": wallet})
    if res.is_error:
        raise HTTPException(res.status_code, res.text)
    return res.json()


@app.get("/healthz")
async def healthz():
    return {"ok": True, "base_url": BASE_URL, "mock": is_mock_mode()}
