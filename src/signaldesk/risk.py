"""Simple configurable portfolio exposure limits for simulation."""

from dataclasses import dataclass
import math

from signaldesk.models import Order
from signaldesk.portfolio import Portfolio


class RiskViolation(ValueError):
    """Raised when an order exceeds configured simulation risk limits."""


@dataclass(frozen=True)
class RiskConfig:
    max_position_fraction: float = 0.25
    max_order_fraction: float = 0.25

    def __post_init__(self) -> None:
        for name, value in (
            ("max_position_fraction", self.max_position_fraction),
            ("max_order_fraction", self.max_order_fraction),
        ):
            if not math.isfinite(value) or not 0 < value <= 1:
                raise ValueError(f"{name} must be greater than 0 and at most 1")


class RiskManager:
    def __init__(self, config: RiskConfig | None = None) -> None:
        self.config = config or RiskConfig()

    def check_order(
        self,
        portfolio: Portfolio,
        order: Order,
        market_price: float,
        prices: dict[str, float] | None = None,
    ) -> None:
        if order.side == "sell":
            return
        equity = portfolio.equity({**(prices or {}), order.symbol: market_price})
        if equity <= 0:
            raise RiskViolation("order rejected because portfolio equity is not positive")
        order_notional = order.quantity * market_price
        if order_notional > equity * self.config.max_order_fraction:
            raise RiskViolation("order exceeds max_order_fraction")
        existing = portfolio.positions.get(order.symbol)
        current_quantity = existing.quantity if existing else 0.0
        if (current_quantity + order.quantity) * market_price > equity * self.config.max_position_fraction:
            raise RiskViolation("order exceeds max_position_fraction")
