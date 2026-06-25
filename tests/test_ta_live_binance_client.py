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
