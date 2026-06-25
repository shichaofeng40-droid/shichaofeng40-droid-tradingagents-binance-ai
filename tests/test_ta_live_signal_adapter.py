from ta_live.models import TradeSide, TradingMode
from ta_live.signals.adapter import adapt_decision_to_signal, yahoo_crypto_to_binance


def test_yahoo_crypto_symbol_converts_to_binance():
    assert yahoo_crypto_to_binance("BTC-USD") == "BTCUSDT"
    assert yahoo_crypto_to_binance("eth-usd") == "ETHUSDT"


def test_buy_rating_maps_to_buy_signal():
    signal = adapt_decision_to_signal(
        symbol="BTC-USD",
        decision_text="**Rating**: Buy\n**Executive Summary**: momentum aligned.",
        mode=TradingMode.PAPER,
    )

    assert signal.symbol == "BTCUSDT"
    assert signal.side == TradeSide.BUY
    assert signal.confidence == 0.9
    assert signal.source_rating == "Buy"


def test_underweight_maps_to_sell_with_lower_confidence():
    signal = adapt_decision_to_signal(
        symbol="ETH-USD",
        decision_text="Rating: Underweight\nRisk skew is negative.",
        mode=TradingMode.PAPER,
    )

    assert signal.symbol == "ETHUSDT"
    assert signal.side == TradeSide.SELL
    assert signal.confidence == 0.65


def test_unparseable_decision_returns_hold():
    signal = adapt_decision_to_signal(
        symbol="BTCUSDT",
        decision_text="No clear directional signal.",
        mode=TradingMode.PAPER,
    )

    assert signal.side == TradeSide.HOLD
    assert signal.reason == "decision rating parsed as Hold"
