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
