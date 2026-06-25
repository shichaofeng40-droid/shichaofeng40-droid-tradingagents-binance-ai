from dataclasses import replace

from ta_live.config.settings import RuntimeSettings
from ta_live.exchange.paper import PaperExchange
from ta_live.models import TradeSide, TradeSignal, TradingMode
from ta_live.runtime.orchestrator import run_once


def test_runtime_does_not_order_on_hold(tmp_path):
    settings = RuntimeSettings()
    exchange = PaperExchange()
    signal = TradeSignal.hold("BTCUSDT", TradingMode.PAPER, "no edge")

    result = run_once(settings=settings, exchange=exchange, signal=signal, report_dir=tmp_path)

    assert result["risk"]["allowed"] is False
    assert result["order"] is None
    assert result["signal"]["side"] == "HOLD"


def test_runtime_places_paper_order_when_signal_and_risk_pass(tmp_path):
    settings = replace(
        RuntimeSettings(),
        max_order_notional_usdt=1000.0,
        max_total_exposure_usdt=1000.0,
    )
    exchange = PaperExchange()
    seed = TradeSignal.hold("BTCUSDT", TradingMode.PAPER, "seed")
    signal = replace(seed, side=TradeSide.BUY, confidence=0.9, reason="test buy")

    result = run_once(settings=settings, exchange=exchange, signal=signal, report_dir=tmp_path)

    assert result["risk"]["allowed"] is True
    assert result["order"]["accepted"] is True
    assert result["order"]["order_id"] == "paper-1"
