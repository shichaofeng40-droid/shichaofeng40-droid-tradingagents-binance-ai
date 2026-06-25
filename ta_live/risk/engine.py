from __future__ import annotations

from ta_live.config.settings import RuntimeSettings
from ta_live.models import (
    MarketSnapshot,
    OrderRequest,
    PositionSnapshot,
    RiskDecision,
    TradeSide,
    TradingMode,
)


class RiskEngine:
    def __init__(self, settings: RuntimeSettings) -> None:
        self.settings = settings

    def check_order(
        self,
        request: OrderRequest,
        market: MarketSnapshot,
        positions: list[PositionSnapshot],
    ) -> RiskDecision:
        if request.side == TradeSide.HOLD:
            return RiskDecision(False, "HOLD signal does not create orders")
        if self.settings.kill_switch:
            return RiskDecision(False, "kill switch is enabled")
        if self.settings.trading_mode == TradingMode.LIVE and not self.settings.live_trading:
            return RiskDecision(False, "live trading gate is closed")
        symbol = request.symbol.upper()
        if symbol not in self.settings.symbol_allowlist:
            return RiskDecision(False, f"symbol {symbol} is not allowlisted")
        if len([position for position in positions if position.quantity != 0]) >= (
            self.settings.max_open_positions
        ):
            return RiskDecision(False, "maximum open positions reached")
        order_notional = abs(request.quantity * market.mark_price)
        if order_notional > self.settings.max_order_notional_usdt:
            return RiskDecision(
                False,
                f"order notional {order_notional:.2f} exceeds limit "
                f"{self.settings.max_order_notional_usdt:.2f}",
            )
        total_exposure = sum(abs(position.notional_usdt) for position in positions) + order_notional
        if total_exposure > self.settings.max_total_exposure_usdt:
            return RiskDecision(
                False,
                f"total exposure {total_exposure:.2f} exceeds limit "
                f"{self.settings.max_total_exposure_usdt:.2f}",
            )
        daily_pnl = sum(position.unrealized_pnl_usdt for position in positions)
        if daily_pnl <= -abs(self.settings.max_daily_loss_usdt):
            return RiskDecision(False, "daily loss limit reached")
        return RiskDecision(True, "risk checks passed")
