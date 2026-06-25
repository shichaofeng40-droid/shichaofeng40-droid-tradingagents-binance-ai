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
    quantity = (
        0.0
        if signal.side.value == "HOLD"
        else settings.max_order_notional_usdt / market.mark_price
    )
    request = OrderRequest(symbol=signal.symbol, side=signal.side, quantity=quantity)
    risk = RiskEngine(settings).check_order(request, market, positions)
    order = exchange.place_market_order(request) if risk.allowed else None
    result = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "mode": (
            settings.trading_mode.value
            if isinstance(settings.trading_mode, TradingMode)
            else str(settings.trading_mode)
        ),
        "signal": _dataclass_dict(signal),
        "market": _dataclass_dict(market),
        "risk": _dataclass_dict(risk),
        "order": _dataclass_dict(order) if order else None,
    }
    output_file = report_path / "latest_run.json"
    output_file.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    return result
