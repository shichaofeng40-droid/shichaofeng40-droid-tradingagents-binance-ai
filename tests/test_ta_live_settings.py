import pytest

from ta_live.config.settings import RuntimeSettings
from ta_live.models import TradingMode


def test_defaults_are_paper_and_not_live(monkeypatch):
    monkeypatch.delenv("TRADING_MODE", raising=False)
    monkeypatch.delenv("LIVE_TRADING", raising=False)

    settings = RuntimeSettings.from_env()

    assert settings.trading_mode == TradingMode.PAPER
    assert settings.live_trading is False
    assert settings.binance_testnet is True
    assert settings.symbol_allowlist == ("BTCUSDT", "ETHUSDT")


def test_live_mode_requires_explicit_live_flag(monkeypatch):
    monkeypatch.setenv("TRADING_MODE", "live")
    monkeypatch.setenv("LIVE_TRADING", "false")

    with pytest.raises(ValueError, match="LIVE_TRADING=true"):
        RuntimeSettings.from_env()


def test_live_mode_rejects_testnet_endpoint(monkeypatch):
    monkeypatch.setenv("TRADING_MODE", "live")
    monkeypatch.setenv("LIVE_TRADING", "true")
    monkeypatch.setenv("BINANCE_TESTNET", "true")

    with pytest.raises(ValueError, match="BINANCE_TESTNET=false"):
        RuntimeSettings.from_env()


def test_allowlist_parses_and_uppercases(monkeypatch):
    monkeypatch.setenv("BINANCE_SYMBOL_ALLOWLIST", "btcusdt, ethusdt ")

    settings = RuntimeSettings.from_env()

    assert settings.symbol_allowlist == ("BTCUSDT", "ETHUSDT")
