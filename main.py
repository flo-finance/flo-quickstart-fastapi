"""
flo-quickstart-fastapi

A minimal FastAPI service that mints tokenized US equities through Flo's
sandbox API and reads back live positions. Two endpoints, no SDK, plain
httpx calls so the wire format is visible.
"""

import os
import uuid
from typing import Literal

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

load_dotenv()

BASE_URL = "https://sandbox.flo.finance"
API_KEY = os.environ.get("FLO_SANDBOX_KEY")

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
    if not API_KEY:
        raise HTTPException(500, "FLO_SANDBOX_KEY is not set in the environment.")
    return httpx.AsyncClient(
        base_url=BASE_URL,
        headers={"Authorization": f"Bearer {API_KEY}"},
        timeout=10.0,
    )


@app.post("/tokenize")
async def tokenize(req: MintRequest):
    if not (req.wallet.startswith("0x") and len(req.wallet) == 42):
        raise HTTPException(400, "wallet must be a 0x-prefixed EVM address.")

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
    async with _client() as flo:
        res = await flo.get("/v1/positions", params={"wallet": wallet})
    if res.is_error:
        raise HTTPException(res.status_code, res.text)
    return res.json()


@app.get("/healthz")
async def healthz():
    return {"ok": True, "base_url": BASE_URL}
