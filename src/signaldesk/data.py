"""Historical bar loading, deterministic synthetic data, and liquidity metrics."""

import csv
from datetime import date, timedelta
import random
from pathlib import Path
from typing import Iterable

from signaldesk.models import MarketBar


def load_csv(path: str | Path) -> list[MarketBar]:
    """Load OHLCV rows with timestamp,symbol,open,high,low,close,volume columns."""
    with Path(path).open(newline="", encoding="utf-8") as csv_file:
        reader = csv.DictReader(csv_file)
        required = {"timestamp", "symbol", "open", "high", "low", "close", "volume"}
        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise ValueError(f"CSV must contain these columns: {', '.join(sorted(required))}")
        return [
            MarketBar(
                timestamp=row["timestamp"],
                symbol=row["symbol"],
                open=float(row["open"]),
                high=float(row["high"]),
                low=float(row["low"]),
                close=float(row["close"]),
                volume=float(row["volume"]),
            )
            for row in reader
        ]


def generate_sample_data(
    symbol: str = "SDX",
    days: int = 30,
    start: date = date(2024, 1, 1),
    seed: int = 7,
) -> list[MarketBar]:
    """Create deterministic daily OHLCV bars for examples and tests."""
    if days < 1:
        raise ValueError("days must be positive")
    rng = random.Random(seed)
    price = 100.0
    bars = []
    current_date = start
    while len(bars) < days:
        if current_date.weekday() >= 5:
            current_date += timedelta(days=1)
            continue
        opening = price
        closing = max(0.01, opening * (1 + rng.uniform(-0.025, 0.025)))
        high = max(opening, closing) * (1 + rng.uniform(0, 0.012))
        low = min(opening, closing) * (1 - rng.uniform(0, 0.012))
        bars.append(
            MarketBar(
                timestamp=current_date.isoformat(),
                symbol=symbol,
                open=round(opening, 4),
                high=round(high, 4),
                low=round(low, 4),
                close=round(closing, 4),
                volume=float(rng.randint(10_000, 100_000)),
            )
        )
        price = closing
        current_date += timedelta(days=1)
    return bars


def analyze_liquidity(bars: Iterable[MarketBar]) -> dict[str, float | int]:
    """Summarize bar volume and dollar turnover without assuming a bar interval."""
    rows = list(bars)
    if not rows:
        raise ValueError("at least one market bar is required")
    total_volume = sum(bar.volume for bar in rows)
    return {
        "bars": len(rows),
        "average_volume": total_volume / len(rows),
        "average_dollar_volume": sum(bar.close * bar.volume for bar in rows) / len(rows),
        "zero_volume_bars": sum(bar.volume == 0 for bar in rows),
    }
