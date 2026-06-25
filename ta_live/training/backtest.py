from __future__ import annotations

from ta_live.models import TradeSide


def backtest_sides(closes: list[float], sides: list[TradeSide]) -> dict[str, float | int]:
    if len(closes) != len(sides):
        raise ValueError("closes and sides must have the same length")
    if len(closes) < 2:
        return {"trades": 0, "return_pct": 0.0, "max_drawdown_pct": 0.0}

    entry_price = None
    equity = 1.0
    peak = 1.0
    max_drawdown = 0.0
    trades = 0

    for index, side in enumerate(sides):
        price = closes[index]
        if side == TradeSide.BUY and entry_price is None:
            entry_price = price
            trades += 1
        if side == TradeSide.SELL and entry_price is not None:
            equity *= price / entry_price
            entry_price = None
        mark_equity = equity if entry_price is None else equity * (price / entry_price)
        peak = max(peak, mark_equity)
        if peak > 0:
            max_drawdown = max(max_drawdown, (peak - mark_equity) / peak)

    if entry_price is not None:
        equity *= closes[-1] / entry_price

    return {
        "trades": trades,
        "return_pct": (equity - 1.0) * 100.0,
        "max_drawdown_pct": max_drawdown * 100.0,
    }
