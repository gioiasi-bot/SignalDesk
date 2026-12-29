"""FastAPI routes for sample data, simulation, and decision-log access."""

import os
from dataclasses import asdict
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field, model_validator

from signaldesk.backtest import run_backtest
from signaldesk.data import analyze_liquidity, generate_sample_data
from signaldesk.decision_log import DecisionLogger
from signaldesk.models import MarketBar, Order
from signaldesk.risk import RiskConfig, RiskManager


class BarPayload(BaseModel):
    timestamp: str
    symbol: str
    open: float
    high: float
    low: float
    close: float
    volume: float

    @model_validator(mode="after")
    def validate_market_bar(self) -> "BarPayload":
        MarketBar(**self.model_dump())
        return self


class OrderPayload(BaseModel):
    timestamp: str
    symbol: str
    side: Literal["buy", "sell"]
    quantity: float = Field(gt=0)

    @model_validator(mode="after")
    def validate_order(self) -> "OrderPayload":
        Order(**self.model_dump())
        return self


class RiskPayload(BaseModel):
    max_position_fraction: float = Field(default=0.25, gt=0, le=1)
    max_order_fraction: float = Field(default=0.25, gt=0, le=1)

    def to_config(self) -> RiskConfig:
        return RiskConfig(**self.model_dump())


class SimulationRequest(BaseModel):
    bars: list[BarPayload] = Field(min_length=1)
    orders: list[OrderPayload]
    initial_cash: float = Field(default=100_000, gt=0)
    fee_bps: float = Field(default=0, ge=0)
    slippage_bps: float = Field(default=0, ge=0, lt=10_000)
    risk: RiskPayload = Field(default_factory=RiskPayload)


def create_app(database_path: str | Path | None = None) -> FastAPI:
    app = FastAPI(
        title="SignalDesk",
        description="Historical market research and simulated paper-trading API.",
        version="0.1.0",
    )
    app.state.decision_logger = DecisionLogger(
        database_path or os.environ.get("SIGNALDESK_DB_PATH", "signaldesk.db")
    )

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/market-data/sample")
    def sample_data(days: int = Query(default=30, ge=1, le=3650)) -> list[MarketBar]:
        return generate_sample_data(days=days)

    @app.get("/market-data/liquidity")
    def sample_liquidity(days: int = Query(default=30, ge=1, le=3650)) -> dict[str, float | int]:
        return analyze_liquidity(generate_sample_data(days=days))

    @app.post("/backtests/run")
    @app.post("/paper-trading/simulate")
    def simulate(request: SimulationRequest) -> dict:
        bars = [MarketBar(**bar.model_dump()) for bar in request.bars]
        orders = [Order(**order.model_dump()) for order in request.orders]
        try:
            result = run_backtest(
                bars,
                orders,
                initial_cash=request.initial_cash,
                fee_bps=request.fee_bps,
                slippage_bps=request.slippage_bps,
                risk_manager=RiskManager(request.risk.to_config()),
                decision_logger=app.state.decision_logger,
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return asdict(result)

    @app.get("/decisions")
    def decisions(limit: int = Query(default=100, ge=1, le=1000)) -> list[dict]:
        return app.state.decision_logger.list(limit=limit)

    return app


app = create_app()
