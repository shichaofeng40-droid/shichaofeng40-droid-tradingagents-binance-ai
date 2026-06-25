# TradingAgents Binance AI Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a local, GitHub-ready `tradingagents-binance-ai` repository from `tauricresearch/TradingAgents` with paper trading, Binance Testnet/live plumbing, hard risk gates, and Chinese deployment docs.

**Architecture:** Preserve upstream TradingAgents as the research layer and add a separate `ta_live` production layer for signal adaptation, quant filters, exchange access, risk checks, runtime orchestration, and training utilities. Paper mode must run without API keys; Testnet and live modes must pass explicit preflight and risk checks before any order path is used.

**Tech Stack:** Python 3.10+, TradingAgents upstream `v0.3.0`, `requests`, `pandas`, `pytest`, Docker Compose, Git.

---

## File Structure

- Import upstream files from `tauricresearch/TradingAgents` into the workspace root, preserving `tradingagents/`, `cli/`, `tests/`, `Dockerfile`, `docker-compose.yml`, `pyproject.toml`, `.env.example`, `README.md`, `LICENSE`, and supporting assets.
- Create `UPSTREAM.md` to record the upstream source, commit, branch, and license.
- Create `ta_live/models.py` for shared dataclasses and enums: `TradeSide`, `TradingMode`, `TradeSignal`, `OrderRequest`, `OrderResult`, `MarketSnapshot`, `PositionSnapshot`, `RiskDecision`.
- Create `ta_live/config/settings.py` for environment-driven runtime settings and mode safety gates.
- Create `ta_live/signals/adapter.py` for converting TradingAgents decisions into `TradeSignal`.
- Create `ta_live/exchange/base.py`, `ta_live/exchange/paper.py`, and `ta_live/exchange/binance_usdm.py` for exchange abstractions, paper execution, and Binance USDT-M REST access.
- Create `ta_live/risk/engine.py` for pre-trade risk decisions.
- Create `ta_live/strategies/indicators.py`, `ta_live/strategies/filters.py`, and `ta_live/strategies/fusion.py` for deterministic quant filters.
- Create `ta_live/runtime/orchestrator.py` and `ta_live/runtime/cli.py` for non-interactive runs.
- Create `ta_live/training/backtest.py` for isolated historical signal evaluation.
- Create scripts: `scripts/run_paper.py`, `scripts/run_testnet.py`, `scripts/run_live.py`, and `scripts/smoke_binance.py`.
- Add tests for every new boundary:
  - `tests/test_ta_live_settings.py`
  - `tests/test_ta_live_signal_adapter.py`
  - `tests/test_ta_live_paper_exchange.py`
  - `tests/test_ta_live_risk_engine.py`
  - `tests/test_ta_live_quant_filters.py`
  - `tests/test_ta_live_runtime_guardrails.py`
  - `tests/test_ta_live_binance_client.py`
  - `tests/test_ta_live_training_backtest.py`
- Create Chinese docs:
  - `docs/deployment.md`
  - `docs/binance_setup.md`
  - `docs/risk_controls.md`
  - `docs/github_publish.md`

---

### Task 1: Import Upstream TradingAgents Baseline

**Files:**
- Create/modify: workspace root files copied from `/tmp/codex_tradingagents_upstream`
- Create: `UPSTREAM.md`
- Modify: `.gitignore`

- [ ] **Step 1: Verify upstream clone state**

Run:

```bash
git -C /tmp/codex_tradingagents_upstream rev-parse --short HEAD
git -C /tmp/codex_tradingagents_upstream describe --tags --always
```

Expected:

```text
85946c2
v0.3.0
```

- [ ] **Step 2: Copy upstream project into workspace**

Run:

```bash
rsync -a --exclude='.git' /tmp/codex_tradingagents_upstream/ /Users/a1/Documents/MIT\ Trading\ Agents项目部署/
```

Expected: upstream `README.md`, `pyproject.toml`, `tradingagents/`, `cli/`, `tests/`, `Dockerfile`, and `docker-compose.yml` appear in the workspace.

- [ ] **Step 3: Record upstream provenance**

Create `UPSTREAM.md` with:

```markdown
# Upstream Source

This repository is based on:

- Repository: https://github.com/tauricresearch/TradingAgents
- Branch: `main`
- Tag: `v0.3.0`
- Commit: `85946c2f60768ab2dae23a5a36cd927662feef94`
- License: Apache License 2.0

Local production additions live under `ta_live/`, `scripts/`, and project docs.
```

- [ ] **Step 4: Ensure generated artifacts stay out of Git**

Append these entries to `.gitignore` if they are absent:

```gitignore
.env
.env.local
.env.live
.env.testnet
logs/
artifacts/
run_reports/
*.sqlite
*.db
__pycache__/
.pytest_cache/
```

- [ ] **Step 5: Run upstream import smoke**

Run:

```bash
python -m pytest tests/test_signal_processing.py tests/test_crypto_asset_mode.py -q
```

Expected: both upstream test files pass.

- [ ] **Step 6: Commit**

Run:

```bash
git add .
git commit -m "chore: import TradingAgents upstream baseline"
```

Expected: one commit containing upstream baseline plus `UPSTREAM.md`.

---

### Task 2: Add Runtime Settings and Shared Models

**Files:**
- Create: `ta_live/__init__.py`
- Create: `ta_live/models.py`
- Create: `ta_live/config/__init__.py`
- Create: `ta_live/config/settings.py`
- Test: `tests/test_ta_live_settings.py`

- [ ] **Step 1: Write failing settings and model tests**

Create `tests/test_ta_live_settings.py`:

```python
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
```

- [ ] **Step 2: Run tests and verify failure**

Run:

```bash
python -m pytest tests/test_ta_live_settings.py -q
```

Expected: FAIL with `ModuleNotFoundError: No module named 'ta_live'`.

- [ ] **Step 3: Add shared models**

Create `ta_live/models.py`:

```python
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum


class TradingMode(str, Enum):
    PAPER = "paper"
    TESTNET = "testnet"
    LIVE = "live"


class TradeSide(str, Enum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


@dataclass(frozen=True)
class TradeSignal:
    symbol: str
    side: TradeSide
    confidence: float
    source_rating: str
    reason: str
    mode: TradingMode
    timestamp: datetime

    @classmethod
    def hold(cls, symbol: str, mode: TradingMode, reason: str) -> "TradeSignal":
        return cls(
            symbol=symbol.upper(),
            side=TradeSide.HOLD,
            confidence=0.0,
            source_rating="Hold",
            reason=reason,
            mode=mode,
            timestamp=datetime.now(timezone.utc),
        )


@dataclass(frozen=True)
class MarketSnapshot:
    symbol: str
    mark_price: float
    timestamp: datetime


@dataclass(frozen=True)
class PositionSnapshot:
    symbol: str
    side: TradeSide
    quantity: float
    notional_usdt: float
    unrealized_pnl_usdt: float = 0.0


@dataclass(frozen=True)
class OrderRequest:
    symbol: str
    side: TradeSide
    quantity: float
    reduce_only: bool = False


@dataclass(frozen=True)
class OrderResult:
    accepted: bool
    mode: TradingMode
    symbol: str
    side: TradeSide
    quantity: float
    order_id: str | None
    message: str
    raw: dict


@dataclass(frozen=True)
class RiskDecision:
    allowed: bool
    reason: str
```

Create `ta_live/__init__.py`:

```python
"""Production trading extensions for TradingAgents."""
```

- [ ] **Step 4: Add runtime settings**

Create `ta_live/config/settings.py`:

```python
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
    def from_env(cls) -> "RuntimeSettings":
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
        if self.trading_mode in {TradingMode.TESTNET, TradingMode.LIVE}:
            if not self.binance_api_key or not self.binance_api_secret:
                raise ValueError(f"{self.trading_mode.value} mode requires Binance API credentials")
```

Create `ta_live/config/__init__.py`:

```python
from ta_live.config.settings import RuntimeSettings

__all__ = ["RuntimeSettings"]
```

- [ ] **Step 5: Run tests and verify pass**

Run:

```bash
python -m pytest tests/test_ta_live_settings.py -q
```

Expected: `4 passed`.

- [ ] **Step 6: Commit**

Run:

```bash
git add ta_live tests/test_ta_live_settings.py
git commit -m "feat: add live runtime settings"
```

Expected: one commit for runtime settings and shared models.

---

### Task 3: Add TradingAgents Signal Adapter

**Files:**
- Create: `ta_live/signals/__init__.py`
- Create: `ta_live/signals/adapter.py`
- Test: `tests/test_ta_live_signal_adapter.py`

- [ ] **Step 1: Write failing adapter tests**

Create `tests/test_ta_live_signal_adapter.py`:

```python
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
```

- [ ] **Step 2: Run tests and verify failure**

Run:

```bash
python -m pytest tests/test_ta_live_signal_adapter.py -q
```

Expected: FAIL with `ModuleNotFoundError` for `ta_live.signals`.

- [ ] **Step 3: Implement adapter**

Create `ta_live/signals/adapter.py`:

```python
from __future__ import annotations

from datetime import datetime, timezone

from tradingagents.agents.utils.rating import parse_rating

from ta_live.models import TradeSide, TradeSignal, TradingMode


_RATING_TO_SIDE_CONFIDENCE = {
    "Buy": (TradeSide.BUY, 0.9),
    "Overweight": (TradeSide.BUY, 0.7),
    "Hold": (TradeSide.HOLD, 0.0),
    "Underweight": (TradeSide.SELL, 0.65),
    "Sell": (TradeSide.SELL, 0.9),
}


def yahoo_crypto_to_binance(symbol: str) -> str:
    cleaned = symbol.strip().upper()
    if cleaned.endswith("-USD"):
        return cleaned.replace("-USD", "USDT")
    return cleaned.replace("/", "").replace("-", "")


def adapt_decision_to_signal(symbol: str, decision_text: str, mode: TradingMode) -> TradeSignal:
    binance_symbol = yahoo_crypto_to_binance(symbol)
    rating = parse_rating(decision_text or "")
    side, confidence = _RATING_TO_SIDE_CONFIDENCE.get(rating, (TradeSide.HOLD, 0.0))
    reason = "decision rating parsed as Hold" if side == TradeSide.HOLD else decision_text.strip()
    return TradeSignal(
        symbol=binance_symbol,
        side=side,
        confidence=confidence,
        source_rating=rating,
        reason=reason[:500],
        mode=mode,
        timestamp=datetime.now(timezone.utc),
    )
```

Create `ta_live/signals/__init__.py`:

```python
from ta_live.signals.adapter import adapt_decision_to_signal, yahoo_crypto_to_binance

__all__ = ["adapt_decision_to_signal", "yahoo_crypto_to_binance"]
```

- [ ] **Step 4: Run tests and verify pass**

Run:

```bash
python -m pytest tests/test_ta_live_signal_adapter.py -q
```

Expected: `4 passed`.

- [ ] **Step 5: Commit**

Run:

```bash
git add ta_live/signals tests/test_ta_live_signal_adapter.py
git commit -m "feat: adapt TradingAgents decisions to trade signals"
```

Expected: one commit for signal adaptation.

---

### Task 4: Add Paper Exchange

**Files:**
- Create: `ta_live/exchange/__init__.py`
- Create: `ta_live/exchange/base.py`
- Create: `ta_live/exchange/paper.py`
- Test: `tests/test_ta_live_paper_exchange.py`

- [ ] **Step 1: Write failing paper exchange tests**

Create `tests/test_ta_live_paper_exchange.py`:

```python
from ta_live.exchange.paper import PaperExchange
from ta_live.models import OrderRequest, TradeSide, TradingMode


def test_paper_exchange_records_market_order():
    exchange = PaperExchange()
    result = exchange.place_market_order(OrderRequest("BTCUSDT", TradeSide.BUY, 0.01))

    assert result.accepted is True
    assert result.mode == TradingMode.PAPER
    assert result.order_id == "paper-1"
    assert result.raw["dry_run"] is True


def test_paper_exchange_rejects_hold_order():
    exchange = PaperExchange()
    result = exchange.place_market_order(OrderRequest("BTCUSDT", TradeSide.HOLD, 0.01))

    assert result.accepted is False
    assert result.message == "paper exchange does not place HOLD orders"
```

- [ ] **Step 2: Run tests and verify failure**

Run:

```bash
python -m pytest tests/test_ta_live_paper_exchange.py -q
```

Expected: FAIL with `ModuleNotFoundError` for `ta_live.exchange`.

- [ ] **Step 3: Implement exchange interface and paper exchange**

Create `ta_live/exchange/base.py`:

```python
from __future__ import annotations

from typing import Protocol

from ta_live.models import MarketSnapshot, OrderRequest, OrderResult, PositionSnapshot


class ExchangeClient(Protocol):
    def get_market_snapshot(self, symbol: str) -> MarketSnapshot:
        raise NotImplementedError

    def list_positions(self) -> list[PositionSnapshot]:
        raise NotImplementedError

    def place_market_order(self, request: OrderRequest) -> OrderResult:
        raise NotImplementedError
```

Create `ta_live/exchange/paper.py`:

```python
from __future__ import annotations

from datetime import datetime, timezone

from ta_live.models import (
    MarketSnapshot,
    OrderRequest,
    OrderResult,
    PositionSnapshot,
    TradeSide,
    TradingMode,
)


class PaperExchange:
    def __init__(self) -> None:
        self.orders: list[OrderResult] = []

    def get_market_snapshot(self, symbol: str) -> MarketSnapshot:
        return MarketSnapshot(symbol=symbol.upper(), mark_price=1.0, timestamp=datetime.now(timezone.utc))

    def list_positions(self) -> list[PositionSnapshot]:
        return []

    def place_market_order(self, request: OrderRequest) -> OrderResult:
        if request.side == TradeSide.HOLD:
            return OrderResult(
                accepted=False,
                mode=TradingMode.PAPER,
                symbol=request.symbol,
                side=request.side,
                quantity=request.quantity,
                order_id=None,
                message="paper exchange does not place HOLD orders",
                raw={"dry_run": True},
            )
        result = OrderResult(
            accepted=True,
            mode=TradingMode.PAPER,
            symbol=request.symbol.upper(),
            side=request.side,
            quantity=request.quantity,
            order_id=f"paper-{len(self.orders) + 1}",
            message="paper order accepted",
            raw={"dry_run": True},
        )
        self.orders.append(result)
        return result
```

Create `ta_live/exchange/__init__.py`:

```python
from ta_live.exchange.paper import PaperExchange

__all__ = ["PaperExchange"]
```

- [ ] **Step 4: Run tests and verify pass**

Run:

```bash
python -m pytest tests/test_ta_live_paper_exchange.py -q
```

Expected: `2 passed`.

- [ ] **Step 5: Commit**

Run:

```bash
git add ta_live/exchange tests/test_ta_live_paper_exchange.py
git commit -m "feat: add paper exchange"
```

Expected: one commit for paper execution.

---

### Task 5: Add Hard Pre-Trade Risk Engine

**Files:**
- Create: `ta_live/risk/__init__.py`
- Create: `ta_live/risk/engine.py`
- Test: `tests/test_ta_live_risk_engine.py`

- [ ] **Step 1: Write failing risk tests**

Create `tests/test_ta_live_risk_engine.py`:

```python
from dataclasses import replace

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
        MarketSnapshot("BTCUSDT", 50000.0, __import__("datetime").datetime.now(__import__("datetime").timezone.utc)),
        [],
    )

    assert decision.allowed is False
    assert decision.reason == "kill switch is enabled"


def test_symbol_must_be_allowlisted():
    engine = RiskEngine(settings(symbol_allowlist=("BTCUSDT",)))

    decision = engine.check_order(
        OrderRequest("DOGEUSDT", TradeSide.BUY, 1.0),
        MarketSnapshot("DOGEUSDT", 0.1, __import__("datetime").datetime.now(__import__("datetime").timezone.utc)),
        [],
    )

    assert decision.allowed is False
    assert decision.reason == "symbol DOGEUSDT is not allowlisted"


def test_max_order_notional_blocks_large_order():
    engine = RiskEngine(settings(max_order_notional_usdt=100.0))

    decision = engine.check_order(
        OrderRequest("BTCUSDT", TradeSide.BUY, 0.01),
        MarketSnapshot("BTCUSDT", 50000.0, __import__("datetime").datetime.now(__import__("datetime").timezone.utc)),
        [],
    )

    assert decision.allowed is False
    assert decision.reason == "order notional 500.00 exceeds limit 100.00"


def test_paper_order_within_limits_is_allowed():
    engine = RiskEngine(settings(max_order_notional_usdt=1000.0))

    decision = engine.check_order(
        OrderRequest("BTCUSDT", TradeSide.BUY, 0.01),
        MarketSnapshot("BTCUSDT", 50000.0, __import__("datetime").datetime.now(__import__("datetime").timezone.utc)),
        [PositionSnapshot("ETHUSDT", TradeSide.BUY, 0.1, 200.0)],
    )

    assert decision.allowed is True
    assert decision.reason == "risk checks passed"


def test_live_mode_requires_live_gate_even_if_settings_are_constructed_directly():
    unsafe = settings(trading_mode=TradingMode.LIVE, live_trading=False, binance_testnet=False)
    engine = RiskEngine(unsafe)

    decision = engine.check_order(
        OrderRequest("BTCUSDT", TradeSide.BUY, 0.001),
        MarketSnapshot("BTCUSDT", 50000.0, __import__("datetime").datetime.now(__import__("datetime").timezone.utc)),
        [],
    )

    assert decision.allowed is False
    assert decision.reason == "live trading gate is closed"
```

- [ ] **Step 2: Run tests and verify failure**

Run:

```bash
python -m pytest tests/test_ta_live_risk_engine.py -q
```

Expected: FAIL with `ModuleNotFoundError` for `ta_live.risk`.

- [ ] **Step 3: Implement risk engine**

Create `ta_live/risk/engine.py`:

```python
from __future__ import annotations

from ta_live.config.settings import RuntimeSettings
from ta_live.models import MarketSnapshot, OrderRequest, PositionSnapshot, RiskDecision, TradeSide, TradingMode


class RiskEngine:
    def __init__(self, settings: RuntimeSettings) -> None:
        self.settings = settings

    def check_order(
        self,
        request: OrderRequest,
        market: MarketSnapshot,
        positions: list[PositionSnapshot],
    ) -> RiskDecision:
        if request.side == TradeSide.HOLD:
            return RiskDecision(False, "HOLD signal does not create orders")
        if self.settings.kill_switch:
            return RiskDecision(False, "kill switch is enabled")
        if self.settings.trading_mode == TradingMode.LIVE and not self.settings.live_trading:
            return RiskDecision(False, "live trading gate is closed")
        symbol = request.symbol.upper()
        if symbol not in self.settings.symbol_allowlist:
            return RiskDecision(False, f"symbol {symbol} is not allowlisted")
        if len([p for p in positions if p.quantity != 0]) >= self.settings.max_open_positions:
            return RiskDecision(False, "maximum open positions reached")
        order_notional = abs(request.quantity * market.mark_price)
        if order_notional > self.settings.max_order_notional_usdt:
            return RiskDecision(
                False,
                f"order notional {order_notional:.2f} exceeds limit {self.settings.max_order_notional_usdt:.2f}",
            )
        total_exposure = sum(abs(position.notional_usdt) for position in positions) + order_notional
        if total_exposure > self.settings.max_total_exposure_usdt:
            return RiskDecision(
                False,
                f"total exposure {total_exposure:.2f} exceeds limit {self.settings.max_total_exposure_usdt:.2f}",
            )
        daily_pnl = sum(position.unrealized_pnl_usdt for position in positions)
        if daily_pnl <= -abs(self.settings.max_daily_loss_usdt):
            return RiskDecision(False, "daily loss limit reached")
        return RiskDecision(True, "risk checks passed")
```

Create `ta_live/risk/__init__.py`:

```python
from ta_live.risk.engine import RiskEngine

__all__ = ["RiskEngine"]
```

- [ ] **Step 4: Run tests and verify pass**

Run:

```bash
python -m pytest tests/test_ta_live_risk_engine.py -q
```

Expected: `5 passed`.

- [ ] **Step 5: Commit**

Run:

```bash
git add ta_live/risk tests/test_ta_live_risk_engine.py
git commit -m "feat: add pre-trade risk engine"
```

Expected: one commit for risk checks.

---

### Task 6: Add Deterministic Quant Filters and Fusion

**Files:**
- Create: `ta_live/strategies/__init__.py`
- Create: `ta_live/strategies/indicators.py`
- Create: `ta_live/strategies/filters.py`
- Create: `ta_live/strategies/fusion.py`
- Test: `tests/test_ta_live_quant_filters.py`

- [ ] **Step 1: Write failing quant filter tests**

Create `tests/test_ta_live_quant_filters.py`:

```python
from ta_live.models import TradeSide, TradingMode, TradeSignal
from ta_live.strategies.filters import mean_reversion_side, trend_side
from ta_live.strategies.fusion import fuse_signal


def signal(side):
    return TradeSignal.hold("BTCUSDT", TradingMode.PAPER, "seed").__class__(
        symbol="BTCUSDT",
        side=side,
        confidence=0.9,
        source_rating=side.value,
        reason="test",
        mode=TradingMode.PAPER,
        timestamp=TradeSignal.hold("BTCUSDT", TradingMode.PAPER, "seed").timestamp,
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
```

- [ ] **Step 2: Run tests and verify failure**

Run:

```bash
python -m pytest tests/test_ta_live_quant_filters.py -q
```

Expected: FAIL with `ModuleNotFoundError` for `ta_live.strategies`.

- [ ] **Step 3: Implement indicators and filters**

Create `ta_live/strategies/indicators.py`:

```python
from __future__ import annotations


def simple_moving_average(values: list[float], window: int) -> float:
    if window <= 0:
        raise ValueError("window must be positive")
    if len(values) < window:
        raise ValueError("not enough values for moving average")
    return sum(values[-window:]) / window


def z_score_last(values: list[float]) -> float:
    if len(values) < 2:
        return 0.0
    mean = sum(values) / len(values)
    variance = sum((value - mean) ** 2 for value in values) / len(values)
    if variance == 0:
        return 0.0
    return (values[-1] - mean) / (variance ** 0.5)
```

Create `ta_live/strategies/filters.py`:

```python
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
```

- [ ] **Step 4: Implement fusion**

Create `ta_live/strategies/fusion.py`:

```python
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
```

Create `ta_live/strategies/__init__.py`:

```python
from ta_live.strategies.filters import mean_reversion_side, trend_side
from ta_live.strategies.fusion import fuse_signal

__all__ = ["fuse_signal", "mean_reversion_side", "trend_side"]
```

- [ ] **Step 5: Run tests and verify pass**

Run:

```bash
python -m pytest tests/test_ta_live_quant_filters.py -q
```

Expected: `4 passed`.

- [ ] **Step 6: Commit**

Run:

```bash
git add ta_live/strategies tests/test_ta_live_quant_filters.py
git commit -m "feat: add deterministic quant filters"
```

Expected: one commit for quant filters and fusion.

---

### Task 7: Add Runtime Orchestrator and CLI

**Files:**
- Create: `ta_live/runtime/__init__.py`
- Create: `ta_live/runtime/orchestrator.py`
- Create: `ta_live/runtime/cli.py`
- Modify: `pyproject.toml`
- Test: `tests/test_ta_live_runtime_guardrails.py`

- [ ] **Step 1: Write failing runtime tests**

Create `tests/test_ta_live_runtime_guardrails.py`:

```python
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
    settings = replace(RuntimeSettings(), max_order_notional_usdt=1000.0)
    exchange = PaperExchange()
    seed = TradeSignal.hold("BTCUSDT", TradingMode.PAPER, "seed")
    signal = replace(seed, side=TradeSide.BUY, confidence=0.9, reason="test buy")

    result = run_once(settings=settings, exchange=exchange, signal=signal, report_dir=tmp_path)

    assert result["risk"]["allowed"] is True
    assert result["order"]["accepted"] is True
    assert result["order"]["order_id"] == "paper-1"
```

- [ ] **Step 2: Run tests and verify failure**

Run:

```bash
python -m pytest tests/test_ta_live_runtime_guardrails.py -q
```

Expected: FAIL with `ModuleNotFoundError` for `ta_live.runtime`.

- [ ] **Step 3: Implement orchestrator**

Create `ta_live/runtime/orchestrator.py`:

```python
from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from ta_live.config.settings import RuntimeSettings
from ta_live.exchange.base import ExchangeClient
from ta_live.models import OrderRequest, TradeSignal, TradingMode
from ta_live.risk.engine import RiskEngine


def _json_safe(value):
    if hasattr(value, "value"):
        return value.value
    if isinstance(value, datetime):
        return value.isoformat()
    return value


def _dataclass_dict(instance) -> dict:
    return {key: _json_safe(value) for key, value in asdict(instance).items()}


def run_once(
    settings: RuntimeSettings,
    exchange: ExchangeClient,
    signal: TradeSignal,
    report_dir: str | Path = "run_reports",
) -> dict:
    report_path = Path(report_dir)
    report_path.mkdir(parents=True, exist_ok=True)
    market = exchange.get_market_snapshot(signal.symbol)
    positions = exchange.list_positions()
    quantity = 0.0 if signal.side.value == "HOLD" else settings.max_order_notional_usdt / market.mark_price
    request = OrderRequest(symbol=signal.symbol, side=signal.side, quantity=quantity)
    risk = RiskEngine(settings).check_order(request, market, positions)
    order = exchange.place_market_order(request) if risk.allowed else None
    result = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "mode": settings.trading_mode.value if isinstance(settings.trading_mode, TradingMode) else str(settings.trading_mode),
        "signal": _dataclass_dict(signal),
        "market": _dataclass_dict(market),
        "risk": _dataclass_dict(risk),
        "order": _dataclass_dict(order) if order else None,
    }
    output_file = report_path / "latest_run.json"
    output_file.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    return result
```

Create `ta_live/runtime/__init__.py`:

```python
from ta_live.runtime.orchestrator import run_once

__all__ = ["run_once"]
```

- [ ] **Step 4: Implement CLI**

Create `ta_live/runtime/cli.py`:

```python
from __future__ import annotations

import argparse
import json

from ta_live.config.settings import RuntimeSettings
from ta_live.exchange.paper import PaperExchange
from ta_live.models import TradeSide, TradeSignal
from ta_live.runtime.orchestrator import run_once


def main() -> None:
    parser = argparse.ArgumentParser(description="Run TradingAgents live-extension pipeline once.")
    parser.add_argument("--symbol", default="BTCUSDT")
    parser.add_argument("--side", choices=["BUY", "SELL", "HOLD"], default="HOLD")
    parser.add_argument("--reason", default="manual runtime smoke")
    args = parser.parse_args()

    settings = RuntimeSettings.from_env()
    exchange = PaperExchange()
    signal = TradeSignal.hold(args.symbol, settings.trading_mode, args.reason)
    signal = signal.__class__(
        symbol=signal.symbol,
        side=TradeSide(args.side),
        confidence=0.9 if args.side != "HOLD" else 0.0,
        source_rating=args.side.title(),
        reason=args.reason,
        mode=settings.trading_mode,
        timestamp=signal.timestamp,
    )
    print(json.dumps(run_once(settings, exchange, signal), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
```

Modify `pyproject.toml` under `[project.scripts]`:

```toml
tradingagents = "cli.main:app"
ta-live = "ta_live.runtime.cli:main"
```

- [ ] **Step 5: Run runtime tests**

Run:

```bash
python -m pytest tests/test_ta_live_runtime_guardrails.py -q
```

Expected: `2 passed`.

- [ ] **Step 6: Run CLI smoke in paper mode**

Run:

```bash
TRADING_MODE=paper LIVE_TRADING=false python -m ta_live.runtime.cli --symbol BTCUSDT --side HOLD
```

Expected output contains:

```json
"side": "HOLD"
"order": null
```

- [ ] **Step 7: Commit**

Run:

```bash
git add ta_live/runtime pyproject.toml tests/test_ta_live_runtime_guardrails.py
git commit -m "feat: add paper runtime orchestrator"
```

Expected: one commit for runtime orchestration.

---

### Task 8: Add Binance USDT-M Client With Testnet/Live Separation

**Files:**
- Create: `ta_live/exchange/binance_usdm.py`
- Test: `tests/test_ta_live_binance_client.py`
- Modify: `ta_live/exchange/__init__.py`

- [ ] **Step 1: Write failing Binance client tests**

Create `tests/test_ta_live_binance_client.py`:

```python
from ta_live.exchange.binance_usdm import BinanceUSDMClient
from ta_live.models import OrderRequest, TradeSide


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


class FakeSession:
    def __init__(self):
        self.calls = []

    def get(self, url, params=None, timeout=None, headers=None):
        self.calls.append(("GET", url, params, headers))
        if url.endswith("/fapi/v1/premiumIndex"):
            return FakeResponse({"symbol": "BTCUSDT", "markPrice": "50000"})
        if url.endswith("/fapi/v2/positionRisk"):
            return FakeResponse([])
        return FakeResponse({"symbols": [{"symbol": "BTCUSDT"}]})

    def post(self, url, params=None, timeout=None, headers=None):
        self.calls.append(("POST", url, params, headers))
        return FakeResponse({"orderId": 123, "symbol": params["symbol"], "side": params["side"]})


def test_testnet_base_url_is_used():
    client = BinanceUSDMClient("key", "secret", testnet=True, session=FakeSession())

    assert client.base_url == "https://testnet.binancefuture.com"


def test_market_snapshot_reads_mark_price():
    session = FakeSession()
    client = BinanceUSDMClient("key", "secret", testnet=True, session=session)

    snapshot = client.get_market_snapshot("BTCUSDT")

    assert snapshot.symbol == "BTCUSDT"
    assert snapshot.mark_price == 50000.0


def test_place_market_order_posts_signed_payload():
    session = FakeSession()
    client = BinanceUSDMClient("key", "secret", testnet=True, session=session)

    result = client.place_market_order(OrderRequest("BTCUSDT", TradeSide.BUY, 0.01))

    assert result.accepted is True
    assert result.order_id == "123"
    method, url, params, headers = session.calls[-1]
    assert method == "POST"
    assert url.endswith("/fapi/v1/order")
    assert params["type"] == "MARKET"
    assert params["side"] == "BUY"
    assert "signature" in params
    assert headers["X-MBX-APIKEY"] == "key"
```

- [ ] **Step 2: Run tests and verify failure**

Run:

```bash
python -m pytest tests/test_ta_live_binance_client.py -q
```

Expected: FAIL with `ModuleNotFoundError` for `ta_live.exchange.binance_usdm`.

- [ ] **Step 3: Implement Binance client**

Create `ta_live/exchange/binance_usdm.py`:

```python
from __future__ import annotations

import hashlib
import hmac
import time
from datetime import datetime, timezone
from urllib.parse import urlencode

import requests

from ta_live.models import MarketSnapshot, OrderRequest, OrderResult, PositionSnapshot, TradeSide, TradingMode


class BinanceUSDMClient:
    def __init__(
        self,
        api_key: str,
        api_secret: str,
        testnet: bool = True,
        session: requests.Session | None = None,
    ) -> None:
        self.api_key = api_key
        self.api_secret = api_secret.encode("utf-8")
        self.base_url = "https://testnet.binancefuture.com" if testnet else "https://fapi.binance.com"
        self.mode = TradingMode.TESTNET if testnet else TradingMode.LIVE
        self.session = session or requests.Session()

    def _headers(self) -> dict[str, str]:
        return {"X-MBX-APIKEY": self.api_key}

    def _signed_params(self, params: dict) -> dict:
        payload = dict(params)
        payload["timestamp"] = int(time.time() * 1000)
        query = urlencode(payload)
        payload["signature"] = hmac.new(self.api_secret, query.encode("utf-8"), hashlib.sha256).hexdigest()
        return payload

    def get_market_snapshot(self, symbol: str) -> MarketSnapshot:
        response = self.session.get(
            f"{self.base_url}/fapi/v1/premiumIndex",
            params={"symbol": symbol.upper()},
            timeout=10,
        )
        response.raise_for_status()
        payload = response.json()
        return MarketSnapshot(
            symbol=payload["symbol"],
            mark_price=float(payload["markPrice"]),
            timestamp=datetime.now(timezone.utc),
        )

    def list_positions(self) -> list[PositionSnapshot]:
        response = self.session.get(
            f"{self.base_url}/fapi/v2/positionRisk",
            params=self._signed_params({}),
            headers=self._headers(),
            timeout=10,
        )
        response.raise_for_status()
        positions = []
        for item in response.json():
            quantity = float(item.get("positionAmt", 0.0))
            if quantity == 0:
                continue
            side = TradeSide.BUY if quantity > 0 else TradeSide.SELL
            positions.append(
                PositionSnapshot(
                    symbol=item["symbol"],
                    side=side,
                    quantity=abs(quantity),
                    notional_usdt=abs(float(item.get("notional", 0.0))),
                    unrealized_pnl_usdt=float(item.get("unRealizedProfit", 0.0)),
                )
            )
        return positions

    def place_market_order(self, request: OrderRequest) -> OrderResult:
        if request.side == TradeSide.HOLD:
            return OrderResult(False, self.mode, request.symbol, request.side, request.quantity, None, "HOLD not sent to Binance", {})
        params = self._signed_params(
            {
                "symbol": request.symbol.upper(),
                "side": request.side.value,
                "type": "MARKET",
                "quantity": request.quantity,
            }
        )
        response = self.session.post(
            f"{self.base_url}/fapi/v1/order",
            params=params,
            headers=self._headers(),
            timeout=10,
        )
        response.raise_for_status()
        payload = response.json()
        return OrderResult(
            accepted=True,
            mode=self.mode,
            symbol=payload.get("symbol", request.symbol.upper()),
            side=request.side,
            quantity=request.quantity,
            order_id=str(payload.get("orderId")),
            message="binance market order accepted",
            raw=payload,
        )
```

Modify `ta_live/exchange/__init__.py`:

```python
from ta_live.exchange.binance_usdm import BinanceUSDMClient
from ta_live.exchange.paper import PaperExchange

__all__ = ["BinanceUSDMClient", "PaperExchange"]
```

- [ ] **Step 4: Run tests and verify pass**

Run:

```bash
python -m pytest tests/test_ta_live_binance_client.py -q
```

Expected: `3 passed`.

- [ ] **Step 5: Commit**

Run:

```bash
git add ta_live/exchange tests/test_ta_live_binance_client.py
git commit -m "feat: add Binance USDT-M exchange client"
```

Expected: one commit for Binance exchange plumbing.

---

### Task 9: Add Scripts, Docker Services, and Environment Template

**Files:**
- Create: `scripts/run_paper.py`
- Create: `scripts/run_testnet.py`
- Create: `scripts/run_live.py`
- Create: `scripts/smoke_binance.py`
- Modify: `.env.example`
- Modify: `docker-compose.yml`

- [ ] **Step 1: Add runnable scripts**

Create `scripts/run_paper.py`:

```python
from ta_live.runtime.cli import main

if __name__ == "__main__":
    main()
```

Create `scripts/run_testnet.py`:

```python
from ta_live.runtime.cli import main

if __name__ == "__main__":
    main()
```

Create `scripts/run_live.py`:

```python
from ta_live.runtime.cli import main

if __name__ == "__main__":
    main()
```

Create `scripts/smoke_binance.py`:

```python
from ta_live.config.settings import RuntimeSettings
from ta_live.exchange.binance_usdm import BinanceUSDMClient


def main() -> None:
    settings = RuntimeSettings.from_env()
    client = BinanceUSDMClient(
        settings.binance_api_key,
        settings.binance_api_secret,
        testnet=settings.binance_testnet,
    )
    for symbol in settings.symbol_allowlist:
        snapshot = client.get_market_snapshot(symbol)
        print(f"{snapshot.symbol} mark={snapshot.mark_price}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Extend `.env.example`**

Append:

```dotenv
# TradingAgents Binance AI runtime
TRADING_MODE=paper
LIVE_TRADING=false
BINANCE_TESTNET=true
BINANCE_API_KEY=
BINANCE_API_SECRET=
BINANCE_SYMBOL_ALLOWLIST=BTCUSDT,ETHUSDT
MAX_ORDER_NOTIONAL_USDT=50
MAX_TOTAL_EXPOSURE_USDT=200
MAX_LEVERAGE=1
MAX_OPEN_POSITIONS=3
MAX_DAILY_LOSS_USDT=25
MAX_DRAWDOWN_PCT=5
KILL_SWITCH=false
```

- [ ] **Step 3: Add Docker Compose services**

Modify `docker-compose.yml` to include:

```yaml
  ta-paper:
    build: .
    env_file:
      - .env
    environment:
      - TRADING_MODE=paper
      - LIVE_TRADING=false
      - BINANCE_TESTNET=true
    command: ["ta-live", "--symbol", "BTCUSDT", "--side", "HOLD"]
    volumes:
      - tradingagents_data:/home/appuser/.tradingagents

  ta-testnet:
    build: .
    env_file:
      - .env
    environment:
      - TRADING_MODE=testnet
      - LIVE_TRADING=false
      - BINANCE_TESTNET=true
    command: ["python", "scripts/smoke_binance.py"]
    volumes:
      - tradingagents_data:/home/appuser/.tradingagents
    profiles:
      - testnet
```

Do not add a default live service. Live mode must be run manually with explicit environment settings.

- [ ] **Step 4: Run local script smoke**

Run:

```bash
TRADING_MODE=paper LIVE_TRADING=false python scripts/run_paper.py --symbol BTCUSDT --side HOLD
```

Expected output contains:

```json
"mode": "paper"
"order": null
```

- [ ] **Step 5: Run Docker config validation**

Run:

```bash
docker compose config >/tmp/tradingagents-compose.yml
```

Expected: command exits with status 0 and rendered config contains `ta-paper`.

- [ ] **Step 6: Commit**

Run:

```bash
git add scripts .env.example docker-compose.yml
git commit -m "feat: add runtime scripts and compose services"
```

Expected: one commit for scripts, env template, and Compose services.

---

### Task 10: Add Training Backtest Utility

**Files:**
- Create: `ta_live/training/__init__.py`
- Create: `ta_live/training/backtest.py`
- Test: `tests/test_ta_live_training_backtest.py`

- [ ] **Step 1: Write failing backtest tests**

Create `tests/test_ta_live_training_backtest.py`:

```python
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
```

- [ ] **Step 2: Run tests and verify failure**

Run:

```bash
python -m pytest tests/test_ta_live_training_backtest.py -q
```

Expected: FAIL with `ModuleNotFoundError` for `ta_live.training`.

- [ ] **Step 3: Implement backtest utility**

Create `ta_live/training/backtest.py`:

```python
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
```

Create `ta_live/training/__init__.py`:

```python
from ta_live.training.backtest import backtest_sides

__all__ = ["backtest_sides"]
```

- [ ] **Step 4: Run tests and verify pass**

Run:

```bash
python -m pytest tests/test_ta_live_training_backtest.py -q
```

Expected: `1 passed`.

- [ ] **Step 5: Commit**

Run:

```bash
git add ta_live/training tests/test_ta_live_training_backtest.py
git commit -m "feat: add isolated training backtest utility"
```

Expected: one commit for training utility.

---

### Task 11: Add Chinese Deployment Documentation

**Files:**
- Modify: `README.md`
- Create: `docs/deployment.md`
- Create: `docs/binance_setup.md`
- Create: `docs/risk_controls.md`
- Create: `docs/github_publish.md`

- [ ] **Step 1: Add README opening section**

At the top of `README.md`, add:

````markdown
# TradingAgents Binance AI

本仓库基于 `tauricresearch/TradingAgents`，新增 Binance USDT-M 模拟盘、测试网、受控实盘、风控和训练模块。

默认模式是 `paper`，不会执行真实下单。实盘必须同时满足：

- `TRADING_MODE=live`
- `LIVE_TRADING=true`
- `BINANCE_TESTNET=false`
- 交易对在 `BINANCE_SYMBOL_ALLOWLIST` 中
- 风控检查通过

快速启动：

```bash
cp .env.example .env
python -m ta_live.runtime.cli --symbol BTCUSDT --side HOLD
```

Docker 模拟盘：

```bash
docker compose run --rm ta-paper
```
````

- [ ] **Step 2: Create deployment doc**

Create `docs/deployment.md`:

````markdown
# 部署说明

## 1. 本地模拟盘

```bash
cp .env.example .env
TRADING_MODE=paper LIVE_TRADING=false python -m ta_live.runtime.cli --symbol BTCUSDT --side HOLD
```

预期结果：生成 `run_reports/latest_run.json`，并且 `order` 为 `null`。

## 2. Docker 模拟盘

```bash
docker compose run --rm ta-paper
```

默认不会运行实盘。

## 3. Binance 测试网

配置 `.env`：

```dotenv
TRADING_MODE=testnet
LIVE_TRADING=false
BINANCE_TESTNET=true
BINANCE_API_KEY=
BINANCE_API_SECRET=
```

运行：

```bash
docker compose --profile testnet run --rm ta-testnet
```
````

- [ ] **Step 3: Create Binance setup doc**

Create `docs/binance_setup.md`:

````markdown
# Binance 设置

## 模拟盘

模拟盘不需要 Binance key。

## 测试网

使用 Binance Futures Testnet key，保持：

```dotenv
TRADING_MODE=testnet
LIVE_TRADING=false
BINANCE_TESTNET=true
```

## 实盘

实盘必须显式设置：

```dotenv
TRADING_MODE=live
LIVE_TRADING=true
BINANCE_TESTNET=false
```

在没有完成测试网验证和风控日志审查之前，不要开启实盘。
````

- [ ] **Step 4: Create risk doc**

Create `docs/risk_controls.md`:

````markdown
# 风控说明

系统默认阻止实盘交易。下单前会检查：

- kill switch
- live trading gate
- 交易对白名单
- 最大持仓数量
- 单笔订单最大名义金额
- 总敞口
- 单日亏损限制

任何检查失败，结果都是不下单。
````

- [ ] **Step 5: Create GitHub publishing doc**

Create `docs/github_publish.md`:

````markdown
# GitHub 发布

目标仓库：

`shichaofeng40-droid/tradingagents-binance-ai`

当前环境没有 `gh` CLI，GitHub 连接器也不能直接创建新仓库。

发布步骤：

1. 在 GitHub 网页创建空仓库 `tradingagents-binance-ai`。
2. 本地添加远端：

```bash
git remote add origin https://github.com/shichaofeng40-droid/tradingagents-binance-ai.git
git push -u origin main
```
````

- [ ] **Step 6: Commit**

Run:

```bash
git add README.md docs/deployment.md docs/binance_setup.md docs/risk_controls.md docs/github_publish.md
git commit -m "docs: add Chinese deployment guide"
```

Expected: one commit for user-facing docs.

---

### Task 12: Final Verification and GitHub Readiness

**Files:**
- Modify only if verification exposes a concrete failure in previously added files.

- [ ] **Step 1: Run focused new test suite**

Run:

```bash
python -m pytest \
  tests/test_ta_live_settings.py \
  tests/test_ta_live_signal_adapter.py \
  tests/test_ta_live_paper_exchange.py \
  tests/test_ta_live_risk_engine.py \
  tests/test_ta_live_quant_filters.py \
  tests/test_ta_live_runtime_guardrails.py \
  tests/test_ta_live_binance_client.py \
  tests/test_ta_live_training_backtest.py \
  -q
```

Expected: all new tests pass.

- [ ] **Step 2: Run upstream smoke tests**

Run:

```bash
python -m pytest tests/test_signal_processing.py tests/test_crypto_asset_mode.py tests/test_structured_agents.py -q
```

Expected: upstream smoke tests pass.

- [ ] **Step 3: Run paper runtime smoke**

Run:

```bash
TRADING_MODE=paper LIVE_TRADING=false python -m ta_live.runtime.cli --symbol BTCUSDT --side HOLD
```

Expected output contains:

```json
"mode": "paper"
"side": "HOLD"
"order": null
```

- [ ] **Step 4: Build Docker image**

Run:

```bash
docker compose build ta-paper
```

Expected: build completes successfully.

- [ ] **Step 5: Check Git status**

Run:

```bash
git status --short --branch
```

Expected:

```text
## main
```

- [ ] **Step 6: Commit verification fixes only if needed**

If a verification command exposes a concrete failure and a fix is applied, commit the fix:

```bash
git add ta_live tests scripts docs README.md docker-compose.yml .env.example pyproject.toml
git commit -m "fix: complete deployment verification"
```

Expected: no commit is created when verification already passes.

- [ ] **Step 7: Report GitHub publishing requirement**

Report that the local repository is ready and that remote publishing needs the empty GitHub repository `shichaofeng40-droid/tradingagents-binance-ai` to exist, because this environment lacks a direct repository-creation tool.
