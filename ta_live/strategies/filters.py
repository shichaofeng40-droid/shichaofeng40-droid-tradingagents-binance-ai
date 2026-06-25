from __future__ import annotations

from ta_live.models import TradeSide
from ta_live.strategies.indicators import simple_moving_average, z_score_last


def trend_side(closes: list[float], short_window: int = 3, long_window: int = 6) -> TradeSide:
    if len(closes) < long_window:
        return TradeSide.HOLD
    short_ma = simple_moving_average(closes, short_window)
    long_ma = simple_moving_average(closes, long_window)
    if short_ma > long_ma:
        return TradeSide.BUY
    if short_ma < long_ma:
        return TradeSide.SELL
    return TradeSide.HOLD


def mean_reversion_side(closes: list[float], threshold: float = 1.5) -> TradeSide:
    score = z_score_last(closes)
    if score >= threshold:
        return TradeSide.SELL
    if score <= -threshold:
        return TradeSide.BUY
    return TradeSide.HOLD
