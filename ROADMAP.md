# Roadmap

This roadmap distinguishes current behavior from potential future development.
Items below are planned, not implemented.

## Implemented in the initial release

- Historical OHLCV CSV loading and deterministic synthetic data.
- Basic volume and dollar-turnover analysis.
- Long-only portfolio and paper-fill accounting with fees and slippage.
- Configurable maximum order and position exposure.
- Timestamped historical order replay, equity curve, and maximum drawdown.
- Canonical SQLite decision events, FastAPI/OpenAPI, pytest, and Docker.

## Planned

- Strategy interface and additional reproducible example strategies.
- More detailed liquidity, spread, and market-impact models.
- Split/dividend adjustments, exchange calendars, and richer data validation.
- Portfolio allocation controls, stop policies, and configurable drawdown limits.
- Benchmark and risk-adjusted performance statistics.
- Database migrations and additional historical-data adapters.

No planned feature implies real trading execution or a recommendation to trade.
