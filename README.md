# flo-quickstart-fastapi

Mint a tokenized US equity from a Python FastAPI backend.

A small FastAPI service that exposes `POST /tokenize` and `GET /positions/{wallet}`. Both call the [Flo](https://flo.finance) sandbox under the hood (`POST /v1/mint`, `GET /v1/positions`). Useful as a starting point for any Python backend that wants to ship US equity exposure to its users without the broker-dealer integration.

## What it does

`POST /tokenize` takes `{ asset, quantity, wallet }` and returns the minted token, its contract address, and the settlement tx hash. `GET /positions/{wallet}` returns every Flo-issued position for that wallet.

Behind the scenes Flo handles the broker-dealer leg, custody under SEC Rule 15c3-3, and the on-chain mint. From this service's perspective, it's two HTTP calls.

## Run it

```bash
git clone https://github.com/flo-finance/flo-quickstart-fastapi
cd flo-quickstart-fastapi
cp .env.example .env
# paste your sandbox key from https://flo.finance/dashboard/developers/keys
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

Then in another terminal:

```bash
curl -X POST http://localhost:8000/tokenize \
  -H "Content-Type: application/json" \
  -d '{"asset":"AAPL","quantity":10,"wallet":"0x4a8B70fa12cC3d9d3c9b22Ac019bE40a7d11"}'
```

You get back a mint ID, a token contract address on Base, and a settlement tx hash.

## Going live

Swap `FLO_SANDBOX_KEY` for `FLO_LIVE_KEY` in `.env` and change `BASE_URL` in `main.py` from `sandbox.flo.finance` to `api.flo.finance`. KYB review takes about two business days.

## Useful next steps

- [Flo docs](https://flo.finance/docs)
- [Design partner program](mailto:design-partners@flo.finance), $5K–$10K integration credit
- [Other demos](https://github.com/flo-finance) for Next.js, Privy, RainbowKit

## License

MIT.
