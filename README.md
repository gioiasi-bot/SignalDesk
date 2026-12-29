# SignalDesk

SignalDesk is an open-source Python framework for quantitative market research,
historical backtesting, paper-trading simulation, and basic portfolio risk
controls. It is research software: it does not connect to brokers or place real
orders.

## Implemented capabilities

- Python 3.12 package with modular market data, portfolio, risk, simulation,
  backtest, and API modules.
- Validated OHLCV bars, CSV loading, deterministic synthetic data generation,
  and volume/dollar-turnover summaries.
- Long-only paper fills with configurable fees and slippage, cash and position
  accounting, and configurable order/position exposure limits.
- Historical order replay with equity curve and drawdown calculation.
- Canonical JSON decisions stored in SQLite using event timestamps, not
  nondeterministic wall-clock values.
- FastAPI REST API with generated OpenAPI documentation.
- Pytest coverage, an Ubuntu-hosted Docker deployment, and GitHub Actions CI.

## Architecture

```mermaid
flowchart LR
    Client[Python client / REST client] --> API[FastAPI]
    API --> Data[Market data and liquidity]
    API --> Engine[Backtest / paper simulator]
    Data --> Models[Validated domain models]
    Engine --> Portfolio[Portfolio accounting]
    Engine --> Risk[Risk limits]
    Engine --> Log[SQLite decision log]
    Portfolio --> Models
    Risk --> Models
```

## Install

Requires Python 3.12.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

## Python example

```python
from signaldesk import Order, RiskConfig, RiskManager, generate_sample_data, run_backtest

bars = generate_sample_data(days=30, seed=7)
orders = [Order(bars[0].timestamp, "SDX", "buy", quantity=10)]
result = run_backtest(
    bars,
    orders,
    initial_cash=10_000,
    fee_bps=5,
    slippage_bps=2,
    risk_manager=RiskManager(RiskConfig(max_position_fraction=0.5)),
)
print(result.final_equity, result.total_fees, result.max_drawdown)
```

The included CSV fixture is `data/sample_market_data.csv`; load it with
`signaldesk.load_csv("data/sample_market_data.csv")`.

## REST API

```bash
uvicorn signaldesk.api:app --reload
```

Interactive OpenAPI docs are at `http://127.0.0.1:8000/docs`; the schema is at
`/openapi.json`. Available endpoints:

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health` | Liveness check |
| GET | `/market-data/sample?days=30` | Deterministic synthetic OHLCV bars |
| GET | `/market-data/liquidity?days=30` | Volume and dollar-turnover summary |
| POST | `/backtests/run` | Replay timestamped orders against supplied bars |
| POST | `/paper-trading/simulate` | Run the same isolated paper simulation |
| GET | `/decisions` | Read recent SQLite decision events |

The simulation request accepts `bars`, `orders`, `initial_cash`, `fee_bps`,
`slippage_bps`, and optional `risk` limits. For example:

```bash
curl -X POST http://127.0.0.1:8000/backtests/run \
  -H 'Content-Type: application/json' \
  -d '{
    "initial_cash": 10000,
    "bars": [{"timestamp":"2024-01-01","symbol":"SDX","open":100,"high":101,
      "low":99,"close":100,"volume":42000}],
    "orders": [{"timestamp":"2024-01-01","symbol":"SDX","side":"buy","quantity":2}]
  }'
```

SQLite is written to `signaldesk.db` by default. Set `SIGNALDESK_DB_PATH` to
choose another path. Decision payloads are serialized with stable key ordering;
only simulated fills and risk/input rejections are logged.

## Docker on Ubuntu

The image includes Python 3.12 and runs on Docker Engine installed on Ubuntu.
Persist the SQLite database in a named volume:

```bash
docker build -t signaldesk .
docker run --rm -p 8000:8000 -v signaldesk-data:/data signaldesk
```

## Development

```bash
python -m pytest
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for the contribution workflow,
[SECURITY.md](SECURITY.md) for vulnerability reporting, and
[ROADMAP.md](ROADMAP.md) for planned work.

## Scope and limitations

**Implemented:** historical bar handling; deterministic sample generation;
basic liquidity summaries; a long-only portfolio; fee/slippage-aware paper
fills; order/position limits; timestamped backtest replay; SQLite decisions;
REST API and OpenAPI docs; automated tests and CI; Docker packaging.

**Planned:** richer exchange calendars and corporate-action adjustments,
additional liquidity/market-impact models, portfolio-level allocation and
drawdown circuit breakers, pluggable strategy examples, performance analytics,
and broader database/migration support. These are not represented as implemented.

This release makes no claim about live market connectivity, real order execution,
investment performance, or suitability for financial decisions. No credentials,
private strategies, or live trading integrations are included.

## License

MIT. See [LICENSE](LICENSE).
