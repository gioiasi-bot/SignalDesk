"""Research and paper-trading tools for historical market data."""

from signaldesk.backtest import BacktestResult, run_backtest
from signaldesk.data import generate_sample_data, load_csv
from signaldesk.models import MarketBar, Order, Trade
from signaldesk.portfolio import Portfolio
from signaldesk.risk import RiskConfig, RiskManager, RiskViolation
from signaldesk.simulator import PaperTrader

__all__ = [
    "BacktestResult",
    "MarketBar",
    "Order",
    "PaperTrader",
    "Portfolio",
    "RiskConfig",
    "RiskManager",
    "RiskViolation",
    "Trade",
    "generate_sample_data",
    "load_csv",
    "run_backtest",
]
