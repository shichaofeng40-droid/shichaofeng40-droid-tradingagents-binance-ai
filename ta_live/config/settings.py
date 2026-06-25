from __future__ import annotations

import os
from dataclasses import dataclass

from ta_live.models import TradingMode


def _bool_env(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None or raw == "":
        return default
    value = raw.strip().lower()
    if value in {"true", "1", "yes", "on"}:
        return True
    if value in {"false", "0", "no", "off"}:
        return False
    raise ValueError(f"{name} must be true or false, got {raw!r}")


def _float_env(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None or raw == "":
        return default
    return float(raw)


def _int_env(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or raw == "":
        return default
    return int(raw)


def _allowlist_env() -> tuple[str, ...]:
    raw = os.getenv("BINANCE_SYMBOL_ALLOWLIST", "BTCUSDT,ETHUSDT")
    symbols = tuple(part.strip().upper() for part in raw.split(",") if part.strip())
    if not symbols:
        raise ValueError("BINANCE_SYMBOL_ALLOWLIST must contain at least one symbol")
    return symbols


@dataclass(frozen=True)
class RuntimeSettings:
    trading_mode: TradingMode = TradingMode.PAPER
    live_trading: bool = False
    binance_testnet: bool = True
    binance_api_key: str = ""
    binance_api_secret: str = ""
    symbol_allowlist: tuple[str, ...] = ("BTCUSDT", "ETHUSDT")
    max_order_notional_usdt: float = 50.0
    max_total_exposure_usdt: float = 200.0
    max_leverage: int = 1
    max_open_positions: int = 3
    max_daily_loss_usdt: float = 25.0
    max_drawdown_pct: float = 5.0
    kill_switch: bool = False

    @classmethod
    def from_env(cls) -> RuntimeSettings:
        mode = TradingMode(os.getenv("TRADING_MODE", TradingMode.PAPER.value).strip().lower())
        settings = cls(
            trading_mode=mode,
            live_trading=_bool_env("LIVE_TRADING", False),
            binance_testnet=_bool_env("BINANCE_TESTNET", True),
            binance_api_key=os.getenv("BINANCE_API_KEY", ""),
            binance_api_secret=os.getenv("BINANCE_API_SECRET", ""),
            symbol_allowlist=_allowlist_env(),
            max_order_notional_usdt=_float_env("MAX_ORDER_NOTIONAL_USDT", 50.0),
            max_total_exposure_usdt=_float_env("MAX_TOTAL_EXPOSURE_USDT", 200.0),
            max_leverage=_int_env("MAX_LEVERAGE", 1),
            max_open_positions=_int_env("MAX_OPEN_POSITIONS", 3),
            max_daily_loss_usdt=_float_env("MAX_DAILY_LOSS_USDT", 25.0),
            max_drawdown_pct=_float_env("MAX_DRAWDOWN_PCT", 5.0),
            kill_switch=_bool_env("KILL_SWITCH", False),
        )
        settings.validate_mode_gates()
        return settings

    def validate_mode_gates(self) -> None:
        if self.trading_mode == TradingMode.LIVE and not self.live_trading:
            raise ValueError("live mode requires LIVE_TRADING=true")
        if self.trading_mode == TradingMode.LIVE and self.binance_testnet:
            raise ValueError("live mode requires BINANCE_TESTNET=false")
        if (
            self.trading_mode in {TradingMode.TESTNET, TradingMode.LIVE}
            and (not self.binance_api_key or not self.binance_api_secret)
        ):
            raise ValueError(
                f"{self.trading_mode.value} mode requires Binance API credentials"
            )
