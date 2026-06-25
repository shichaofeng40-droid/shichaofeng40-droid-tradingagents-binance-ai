from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum


class TradingMode(str, Enum):
    PAPER = "paper"
    TESTNET = "testnet"
    LIVE = "live"


class TradeSide(str, Enum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


@dataclass(frozen=True)
class TradeSignal:
    symbol: str
    side: TradeSide
    confidence: float
    source_rating: str
    reason: str
    mode: TradingMode
    timestamp: datetime

    @classmethod
    def hold(cls, symbol: str, mode: TradingMode, reason: str) -> "TradeSignal":
        return cls(
            symbol=symbol.upper(),
            side=TradeSide.HOLD,
            confidence=0.0,
            source_rating="Hold",
            reason=reason,
            mode=mode,
            timestamp=datetime.now(timezone.utc),
        )


@dataclass(frozen=True)
class MarketSnapshot:
    symbol: str
    mark_price: float
    timestamp: datetime


@dataclass(frozen=True)
class PositionSnapshot:
    symbol: str
    side: TradeSide
    quantity: float
    notional_usdt: float
    unrealized_pnl_usdt: float = 0.0


@dataclass(frozen=True)
class OrderRequest:
    symbol: str
    side: TradeSide
    quantity: float
    reduce_only: bool = False


@dataclass(frozen=True)
class OrderResult:
    accepted: bool
    mode: TradingMode
    symbol: str
    side: TradeSide
    quantity: float
    order_id: str | None
    message: str
    raw: dict


@dataclass(frozen=True)
class RiskDecision:
    allowed: bool
    reason: str
