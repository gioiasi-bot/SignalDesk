"""Paper-trading execution without connecting to a broker or exchange."""

from signaldesk.models import Order, Trade
from signaldesk.portfolio import Portfolio
from signaldesk.risk import RiskManager


class PaperTrader:
    def __init__(
        self,
        initial_cash: float = 100_000,
        fee_bps: float = 0,
        slippage_bps: float = 0,
        risk_manager: RiskManager | None = None,
    ) -> None:
        self.portfolio = Portfolio(initial_cash)
        self.fee_bps = fee_bps
        self.slippage_bps = slippage_bps
        self.risk_manager = risk_manager or RiskManager()

    def submit(self, order: Order, market_price: float) -> Trade:
        self.risk_manager.check_order(self.portfolio, order, market_price)
        return self.portfolio.execute(
            order, market_price, self.fee_bps, self.slippage_bps
        )
