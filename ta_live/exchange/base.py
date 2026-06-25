from __future__ import annotations

from typing import Protocol

from ta_live.models import MarketSnapshot, OrderRequest, OrderResult, PositionSnapshot


class ExchangeClient(Protocol):
    def get_market_snapshot(self, symbol: str) -> MarketSnapshot:
        raise NotImplementedError

    def list_positions(self) -> list[PositionSnapshot]:
        raise NotImplementedError

    def place_market_order(self, request: OrderRequest) -> OrderResult:
        raise NotImplementedError
