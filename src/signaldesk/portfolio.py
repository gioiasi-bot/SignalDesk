"""Cash and long-only position accounting for simulated trades."""

import math

from signaldesk.models import Order, Trade


class Portfolio:
    def __init__(self, initial_cash: float) -> None:
        if not math.isfinite(initial_cash) or initial_cash <= 0:
            raise ValueError("initial_cash must be finite and positive")
        self.initial_cash = initial_cash
        self.cash = initial_cash
        self.positions: dict[str, Position] = {}

    def equity(self, prices: dict[str, float] | None = None) -> float:
        marks = prices or {}
        return self.cash + sum(
            position.quantity * marks.get(symbol, position.average_price)
            for symbol, position in self.positions.items()
        )

    def execute(
        self,
        order: Order,
        market_price: float,
        fee_bps: float = 0,
        slippage_bps: float = 0,
    ) -> Trade:
        if not math.isfinite(market_price) or market_price <= 0:
            raise ValueError("market_price must be finite and positive")
        for name, value in (("fee_bps", fee_bps), ("slippage_bps", slippage_bps)):
            if not math.isfinite(value) or value < 0:
                raise ValueError(f"{name} must be finite and non-negative")

        multiplier = 1 + slippage_bps / 10_000 if order.side == "buy" else 1 - slippage_bps / 10_000
        if multiplier <= 0:
            raise ValueError("slippage produces a non-positive execution price")
        fill_price = market_price * multiplier
        notional = fill_price * order.quantity
        fee = notional * fee_bps / 10_000
        position = self.positions.get(order.symbol)

        if order.side == "buy":
            total_cost = notional + fee
            if total_cost > self.cash:
                raise ValueError("insufficient cash")
            old_quantity = position.quantity if position else 0.0
            old_cost = position.average_price * old_quantity if position else 0.0
            self.positions[order.symbol] = Position(
                quantity=old_quantity + order.quantity,
                average_price=(old_cost + notional) / (old_quantity + order.quantity),
            )
            self.cash -= total_cost
        else:
            if position is None or order.quantity > position.quantity:
                raise ValueError("insufficient position quantity")
            self.cash += notional - fee
            remaining = position.quantity - order.quantity
            if remaining <= 1e-12:
                del self.positions[order.symbol]
            else:
                position.quantity = remaining

        return Trade(
            timestamp=order.timestamp,
            symbol=order.symbol,
            side=order.side,
            quantity=order.quantity,
            price=fill_price,
            fee=fee,
        )


class Position:
    def __init__(self, quantity: float, average_price: float) -> None:
        self.quantity = quantity
        self.average_price = average_price
