import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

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
