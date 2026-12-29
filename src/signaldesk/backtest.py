"""Deterministic historical order replay with configurable transaction costs."""

from dataclasses import dataclass
from typing import Iterable

from signaldesk.decision_log import DecisionLogger
from signaldesk.models import MarketBar, Order, Trade
from signaldesk.risk import RiskManager, RiskViolation
from signaldesk.simulator import PaperTrader


@dataclass(frozen=True)
class BacktestResult:
    initial_cash: float
    final_cash: float
    final_equity: float
    total_fees: float
    max_drawdown: float
    trades: list[Trade]
    equity_curve: list[dict[str, float | str]]
    rejected_orders: list[dict[str, str]]


def run_backtest(
    bars: Iterable[MarketBar],
    orders: Iterable[Order],
    initial_cash: float = 100_000,
    fee_bps: float = 0,
    slippage_bps: float = 0,
    risk_manager: RiskManager | None = None,
    decision_logger: DecisionLogger | None = None,
) -> BacktestResult:
    """Replay timestamped orders against bars; unmatched orders are rejected as input."""
    history = sorted(bars, key=lambda bar: (bar.timestamp, bar.symbol))
    if not history:
        raise ValueError("at least one market bar is required")
    bar_keys = {(bar.timestamp, bar.symbol) for bar in history}
    order_rows = list(orders)
    if any((order.timestamp, order.symbol) not in bar_keys for order in order_rows):
        raise ValueError("every order must match a market bar timestamp and symbol")

    trader = PaperTrader(
        initial_cash=initial_cash,
        fee_bps=fee_bps,
        slippage_bps=slippage_bps,
        risk_manager=risk_manager,
    )
    pending: dict[tuple[str, str], list[Order]] = {}
    for order in order_rows:
        pending.setdefault((order.timestamp, order.symbol), []).append(order)

    trades = []
    rejected = []
    equity_curve = []
    marks: dict[str, float] = {}
    peak_equity = initial_cash
    max_drawdown = 0.0
    for bar in history:
        marks[bar.symbol] = bar.close
        for order in pending.get((bar.timestamp, bar.symbol), []):
            try:
                trader.risk_manager.check_order(
                    trader.portfolio, order, bar.close, prices=marks
                )
                trade = trader.portfolio.execute(order, bar.close, fee_bps, slippage_bps)
            except (RiskViolation, ValueError) as exc:
                rejection = {
                    "timestamp": order.timestamp,
                    "symbol": order.symbol,
                    "reason": str(exc),
                }
                rejected.append(rejection)
                if decision_logger:
                    decision_logger.record(order.timestamp, "order_rejected", rejection)
            else:
                trades.append(trade)
                if decision_logger:
                    decision_logger.record(
                        order.timestamp,
                        "order_filled",
                        {
                            "symbol": trade.symbol,
                            "side": trade.side,
                            "quantity": trade.quantity,
                            "price": trade.price,
                            "fee": trade.fee,
                        },
                    )

        equity = trader.portfolio.equity(marks)
        peak_equity = max(peak_equity, equity)
        max_drawdown = max(max_drawdown, (peak_equity - equity) / peak_equity)
        equity_curve.append({"timestamp": bar.timestamp, "equity": equity})

    return BacktestResult(
        initial_cash=initial_cash,
        final_cash=trader.portfolio.cash,
        final_equity=trader.portfolio.equity(marks),
        total_fees=sum(trade.fee for trade in trades),
        max_drawdown=max_drawdown,
        trades=trades,
        equity_curve=equity_curve,
        rejected_orders=rejected,
    )
