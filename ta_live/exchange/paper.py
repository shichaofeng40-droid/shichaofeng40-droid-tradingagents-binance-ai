from __future__ import annotations

from datetime import datetime, timezone

from ta_live.models import (
    MarketSnapshot,
    OrderRequest,
    OrderResult,
    PositionSnapshot,
    TradeSide,
    TradingMode,
)


class PaperExchange:
    def __init__(self) -> None:
        self.orders: list[OrderResult] = []

    def get_market_snapshot(self, symbol: str) -> MarketSnapshot:
        return MarketSnapshot(
            symbol=symbol.upper(),
            mark_price=1.0,
            timestamp=datetime.now(timezone.utc),
        )

    def list_positions(self) -> list[PositionSnapshot]:
        return []

    def place_market_order(self, request: OrderRequest) -> OrderResult:
        if request.side == TradeSide.HOLD:
            return OrderResult(
                accepted=False,
                mode=TradingMode.PAPER,
                symbol=request.symbol,
                side=request.side,
                quantity=request.quantity,
                order_id=None,
                message="paper exchange does not place HOLD orders",
                raw={"dry_run": True},
            )
        result = OrderResult(
            accepted=True,
            mode=TradingMode.PAPER,
            symbol=request.symbol.upper(),
            side=request.side,
            quantity=request.quantity,
            order_id=f"paper-{len(self.orders) + 1}",
            message="paper order accepted",
            raw={"dry_run": True},
        )
        self.orders.append(result)
        return result
