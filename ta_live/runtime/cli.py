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
