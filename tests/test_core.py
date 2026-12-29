import json

import pytest

from signaldesk.backtest import run_backtest
from signaldesk.data import analyze_liquidity, generate_sample_data, load_csv
from signaldesk.decision_log import DecisionLogger
from signaldesk.models import MarketBar, Order
from signaldesk.risk import RiskConfig, RiskManager
from signaldesk.simulator import PaperTrader


def test_synthetic_data_is_reproducible_and_valid():
    assert generate_sample_data(days=5) == generate_sample_data(days=5)
    assert len(generate_sample_data(days=5, seed=9)) == 5


def test_csv_sample_and_liquidity_summary():
    bars = load_csv("data/sample_market_data.csv")
    summary = analyze_liquidity(bars)
    assert summary["bars"] == len(bars)
    assert summary["average_dollar_volume"] > 0


def test_paper_trader_applies_fee_slippage_and_tracks_positions():
    trader = PaperTrader(initial_cash=1_000, fee_bps=10, slippage_bps=100)
    fill = trader.submit(Order("2024-01-01", "SDX", "buy", 2), 100)
    assert fill.price == pytest.approx(101)
    assert fill.fee == pytest.approx(0.202)
    assert trader.portfolio.positions["SDX"].quantity == 2
    trader.submit(Order("2024-01-02", "SDX", "sell", 1), 100)
    assert trader.portfolio.positions["SDX"].quantity == 1


def test_backtest_enforces_risk_and_records_deterministic_decisions(tmp_path):
    bars = [
        MarketBar("2024-01-01", "SDX", 100, 101, 99, 100, 1_000),
        MarketBar("2024-01-02", "SDX", 90, 91, 89, 90, 1_000),
    ]
    orders = [
        Order("2024-01-01", "SDX", "buy", 10),
        Order("2024-01-02", "SDX", "sell", 10),
    ]
    logger = DecisionLogger(tmp_path / "decisions.sqlite3")
    result = run_backtest(
        bars,
        orders,
        initial_cash=1_000,
        risk_manager=RiskManager(RiskConfig(max_position_fraction=0.5, max_order_fraction=0.5)),
        decision_logger=logger,
    )
    assert len(result.trades) == 0
    assert "max_order_fraction" in result.rejected_orders[0]["reason"]
    logged = logger.list()
    assert logged[0]["event"] == "order_rejected"
    second_logger = DecisionLogger(tmp_path / "second.sqlite3")
    run_backtest(
        bars,
        orders,
        initial_cash=1_000,
        risk_manager=RiskManager(RiskConfig(max_position_fraction=0.5, max_order_fraction=0.5)),
        decision_logger=second_logger,
    )
    assert json.dumps(logged[0]["payload"], sort_keys=True) == json.dumps(
        second_logger.list()[0]["payload"], sort_keys=True
    )


def test_backtest_accounts_for_fees_and_slippage():
    bar = MarketBar("2024-01-01", "SDX", 100, 101, 99, 100, 1_000)
    order = Order("2024-01-01", "SDX", "buy", 1)
    result = run_backtest(
        [bar],
        [order],
        initial_cash=1_000,
        fee_bps=100,
        slippage_bps=100,
        risk_manager=RiskManager(RiskConfig(1, 1)),
    )
    assert result.trades[0].price == pytest.approx(101)
    assert result.total_fees == pytest.approx(1.01)
    assert result.final_equity == pytest.approx(997.99)


def test_invalid_bars_and_risk_configuration_are_rejected():
    with pytest.raises(ValueError):
        MarketBar("2024-01-01", "SDX", 100, 90, 95, 100, 10)
    with pytest.raises(ValueError):
        RiskConfig(max_position_fraction=0)
