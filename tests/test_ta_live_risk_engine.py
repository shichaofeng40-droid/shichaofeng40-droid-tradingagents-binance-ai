from dataclasses import replace
from datetime import datetime, timezone

from ta_live.config.settings import RuntimeSettings
from ta_live.models import MarketSnapshot, OrderRequest, PositionSnapshot, TradeSide, TradingMode
from ta_live.risk.engine import RiskEngine


def settings(**overrides):
    base = RuntimeSettings()
    return replace(base, **overrides)


def test_kill_switch_blocks_every_order():
    engine = RiskEngine(settings(kill_switch=True))

    decision = engine.check_order(
        OrderRequest("BTCUSDT", TradeSide.BUY, 0.01),
        MarketSnapshot("BTCUSDT", 50000.0, datetime.now(timezone.utc)),
        [],
    )

    assert decision.allowed is False
    assert decision.reason == "kill switch is enabled"


def test_symbol_must_be_allowlisted():
    engine = RiskEngine(settings(symbol_allowlist=("BTCUSDT",)))

    decision = engine.check_order(
        OrderRequest("DOGEUSDT", TradeSide.BUY, 1.0),
        MarketSnapshot("DOGEUSDT", 0.1, datetime.now(timezone.utc)),
        [],
    )

    assert decision.allowed is False
    assert decision.reason == "symbol DOGEUSDT is not allowlisted"


def test_max_order_notional_blocks_large_order():
    engine = RiskEngine(settings(max_order_notional_usdt=100.0))

    decision = engine.check_order(
        OrderRequest("BTCUSDT", TradeSide.BUY, 0.01),
        MarketSnapshot("BTCUSDT", 50000.0, datetime.now(timezone.utc)),
        [],
    )

    assert decision.allowed is False
    assert decision.reason == "order notional 500.00 exceeds limit 100.00"


def test_paper_order_within_limits_is_allowed():
    engine = RiskEngine(
        settings(max_order_notional_usdt=1000.0, max_total_exposure_usdt=1000.0)
    )

    decision = engine.check_order(
        OrderRequest("BTCUSDT", TradeSide.BUY, 0.01),
        MarketSnapshot("BTCUSDT", 50000.0, datetime.now(timezone.utc)),
        [PositionSnapshot("ETHUSDT", TradeSide.BUY, 0.1, 200.0)],
    )

    assert decision.allowed is True
    assert decision.reason == "risk checks passed"


def test_live_mode_requires_live_gate_even_if_settings_are_constructed_directly():
    unsafe = settings(trading_mode=TradingMode.LIVE, live_trading=False, binance_testnet=False)
    engine = RiskEngine(unsafe)

    decision = engine.check_order(
        OrderRequest("BTCUSDT", TradeSide.BUY, 0.001),
        MarketSnapshot("BTCUSDT", 50000.0, datetime.now(timezone.utc)),
        [],
    )

    assert decision.allowed is False
    assert decision.reason == "live trading gate is closed"
