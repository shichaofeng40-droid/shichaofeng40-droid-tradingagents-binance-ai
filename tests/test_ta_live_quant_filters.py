from ta_live.models import TradeSide, TradeSignal, TradingMode
from ta_live.strategies.filters import mean_reversion_side, trend_side
from ta_live.strategies.fusion import fuse_signal


def signal(side):
    seed = TradeSignal.hold("BTCUSDT", TradingMode.PAPER, "seed")
    return seed.__class__(
        symbol="BTCUSDT",
        side=side,
        confidence=0.9,
        source_rating=side.value,
        reason="test",
        mode=TradingMode.PAPER,
        timestamp=seed.timestamp,
    )


def test_trend_side_detects_uptrend():
    assert trend_side([1, 2, 3, 4, 5, 6]) == TradeSide.BUY


def test_mean_reversion_detects_overbought_as_sell():
    assert mean_reversion_side([1, 1, 1, 1, 1, 2]) == TradeSide.SELL


def test_fusion_allows_when_ai_and_quant_agree():
    fused = fuse_signal(signal(TradeSide.BUY), [TradeSide.BUY, TradeSide.BUY])

    assert fused.side == TradeSide.BUY
    assert fused.confidence == 0.9


def test_fusion_blocks_when_quant_conflicts():
    fused = fuse_signal(signal(TradeSide.BUY), [TradeSide.SELL, TradeSide.BUY])

    assert fused.side == TradeSide.HOLD
    assert fused.reason == "quant filters conflict with AI signal"
