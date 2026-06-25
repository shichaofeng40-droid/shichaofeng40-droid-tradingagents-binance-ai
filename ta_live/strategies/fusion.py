from __future__ import annotations

from dataclasses import replace

from ta_live.models import TradeSide, TradeSignal


def fuse_signal(ai_signal: TradeSignal, quant_sides: list[TradeSide]) -> TradeSignal:
    if ai_signal.side == TradeSide.HOLD:
        return ai_signal
    directional = [side for side in quant_sides if side != TradeSide.HOLD]
    if any(side != ai_signal.side for side in directional):
        return replace(
            ai_signal,
            side=TradeSide.HOLD,
            confidence=0.0,
            reason="quant filters conflict with AI signal",
        )
    return ai_signal
