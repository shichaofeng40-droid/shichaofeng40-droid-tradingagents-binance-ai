from __future__ import annotations

import hashlib
import hmac
import time
from datetime import datetime, timezone
from urllib.parse import urlencode

import requests

from ta_live.models import (
    MarketSnapshot,
    OrderRequest,
    OrderResult,
    PositionSnapshot,
    TradeSide,
    TradingMode,
)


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
        payload["signature"] = hmac.new(
            self.api_secret,
            query.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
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
            return OrderResult(
                False,
                self.mode,
                request.symbol,
                request.side,
                request.quantity,
                None,
                "HOLD not sent to Binance",
                {},
            )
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
