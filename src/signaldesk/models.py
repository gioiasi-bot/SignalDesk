"""Validated domain models used by the research and simulation modules."""

from dataclasses import dataclass
from datetime import date, datetime
import math
from typing import Literal


def _validate_timestamp(timestamp: str) -> None:
    try:
        if "T" in timestamp or " " in timestamp:
            datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        else:
            date.fromisoformat(timestamp)
    except (AttributeError, TypeError, ValueError) as exc:
        raise ValueError("timestamp must be an ISO date or datetime") from exc


@dataclass(frozen=True)
class MarketBar:
    timestamp: str
    symbol: str
    open: float
    high: float
    low: float
    close: float
    volume: float

    def __post_init__(self) -> None:
        if not self.symbol.strip():
            raise ValueError("symbol must not be empty")
        _validate_timestamp(self.timestamp)
        prices = (self.open, self.high, self.low, self.close)
        if not all(math.isfinite(value) and value > 0 for value in prices):
            raise ValueError("prices must be finite and positive")
        if self.low > min(self.open, self.close) or self.high < max(self.open, self.close):
            raise ValueError("high and low must contain the open and close")
        if not math.isfinite(self.volume) or self.volume < 0:
            raise ValueError("volume must be finite and non-negative")


@dataclass(frozen=True)
class Order:
    timestamp: str
    symbol: str
    side: Literal["buy", "sell"]
    quantity: float

    def __post_init__(self) -> None:
        if not self.symbol.strip():
            raise ValueError("symbol must not be empty")
        if self.side not in ("buy", "sell"):
            raise ValueError("side must be 'buy' or 'sell'")
        if not math.isfinite(self.quantity) or self.quantity <= 0:
            raise ValueError("quantity must be finite and positive")
        _validate_timestamp(self.timestamp)


@dataclass(frozen=True)
class Trade:
    timestamp: str
    symbol: str
    side: Literal["buy", "sell"]
    quantity: float
    price: float
    fee: float
