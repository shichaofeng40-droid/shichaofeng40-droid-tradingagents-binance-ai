from __future__ import annotations

from datetime import datetime, timezone

from tradingagents.agents.utils.rating import parse_rating

from ta_live.models import TradeSide, TradeSignal, TradingMode


_RATING_TO_SIDE_CONFIDENCE = {
    "Buy": (TradeSide.BUY, 0.9),
    "Overweight": (TradeSide.BUY, 0.7),
    "Hold": (TradeSide.HOLD, 0.0),
    "Underweight": (TradeSide.SELL, 0.65),
    "Sell": (TradeSide.SELL, 0.9),
}


def yahoo_crypto_to_binance(symbol: str) -> str:
    cleaned = symbol.strip().upper()
    if cleaned.endswith("-USD"):
        return cleaned.replace("-USD", "USDT")
    return cleaned.replace("/", "").replace("-", "")


def adapt_decision_to_signal(symbol: str, decision_text: str, mode: TradingMode) -> TradeSignal:
    binance_symbol = yahoo_crypto_to_binance(symbol)
    rating = parse_rating(decision_text or "")
    side, confidence = _RATING_TO_SIDE_CONFIDENCE.get(rating, (TradeSide.HOLD, 0.0))
    reason = "decision rating parsed as Hold" if side == TradeSide.HOLD else decision_text.strip()
    return TradeSignal(
        symbol=binance_symbol,
        side=side,
        confidence=confidence,
        source_rating=rating,
        reason=reason[:500],
        mode=mode,
        timestamp=datetime.now(timezone.utc),
    )
