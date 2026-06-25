from ta_live.models import TradeSide
from ta_live.training.backtest import backtest_sides


def test_backtest_buy_then_hold_returns_metrics():
    metrics = backtest_sides(
        closes=[100.0, 110.0, 105.0],
        sides=[TradeSide.BUY, TradeSide.HOLD, TradeSide.HOLD],
    )

    assert metrics["trades"] == 1
    assert round(metrics["return_pct"], 2) == 5.0
    assert metrics["max_drawdown_pct"] >= 0
