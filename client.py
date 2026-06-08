"""
Low-level Binance Futures Testnet client.

Handles:
  - HMAC-SHA256 request signing
  - Timestamping
  - HTTP request/response lifecycle
  - Structured logging of every API interaction
  - Error categorisation (API errors vs network failures)
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests

logger = logging.getLogger("trading_bot.client")

TESTNET_BASE_URL = "https://testnet.binancefuture.com"
DEFAULT_TIMEOUT = 10  # seconds


class BinanceAPIError(Exception):
    """Raised when the Binance API returns an error payload."""

    def __init__(self, code: int, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(f"Binance API error {code}: {message}")


class BinanceNetworkError(Exception):
    """Raised on connection/timeout failures."""


class BinanceFuturesClient:
    """
    Thin wrapper around the Binance USDT-M Futures REST API.

    All public methods log their request parameters at DEBUG level and
    log the full response (or error) before returning / raising.
    """

    def __init__(self, api_key: str, api_secret: str, base_url: str = TESTNET_BASE_URL) -> None:
        if not api_key or not api_secret:
            raise ValueError("api_key and api_secret must not be empty.")
        self._api_key = api_key
        self._api_secret = api_secret.encode()
        self._base_url = base_url.rstrip("/")
        self._session = requests.Session()
        self._session.headers.update(
            {
                "X-MBX-APIKEY": self._api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )
        logger.debug("BinanceFuturesClient initialised | base_url=%s", self._base_url)

    # ── Internal helpers ────────────────────────────────────────────────────

    def _sign(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Append a timestamp and HMAC-SHA256 signature to *params* in-place."""
        params["timestamp"] = int(time.time() * 1000)
        query = urlencode(params)
        sig = hmac.new(self._api_secret, query.encode(), hashlib.sha256).hexdigest()
        params["signature"] = sig
        return params

    def _request(
        self,
        method: str,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        signed: bool = True,
    ) -> Dict[str, Any]:
        url = f"{self._base_url}{path}"
        params = params or {}

        if signed:
            params = self._sign(params)

        logger.debug(
            "→ %s %s | params=%s",
            method.upper(),
            path,
            {k: v for k, v in params.items() if k not in ("signature",)},
        )

        try:
            if method.upper() in ("GET", "DELETE"):
                resp = self._session.request(
                    method, url, params=params, timeout=DEFAULT_TIMEOUT
                )
            else:
                resp = self._session.request(
                    method, url, data=params, timeout=DEFAULT_TIMEOUT
                )
        except requests.exceptions.Timeout as exc:
            logger.error("Network timeout: %s %s", method, url)
            raise BinanceNetworkError(f"Request timed out: {exc}") from exc
        except requests.exceptions.ConnectionError as exc:
            logger.error("Connection error: %s %s | %s", method, url, exc)
            raise BinanceNetworkError(f"Connection failed: {exc}") from exc

        logger.debug("← %s %s | status=%s", method.upper(), path, resp.status_code)

        try:
            data = resp.json()
        except ValueError:
            logger.error("Non-JSON response: %s", resp.text[:500])
            resp.raise_for_status()
            return {}

        if isinstance(data, dict) and "code" in data and data["code"] != 200:
            # Binance error payloads look like {"code": -1121, "msg": "..."}
            code = data.get("code", 0)
            msg = data.get("msg", "Unknown error")
            logger.error("API error | code=%s msg=%s", code, msg)
            raise BinanceAPIError(code, msg)

        logger.debug("Response payload: %s", data)
        return data

    # ── Public API methods ──────────────────────────────────────────────────

    def get_exchange_info(self) -> Dict[str, Any]:
        """Fetch exchange metadata (no auth required)."""
        return self._request("GET", "/fapi/v1/exchangeInfo", signed=False)

    def get_account(self) -> Dict[str, Any]:
        """Fetch account information."""
        return self._request("GET", "/fapi/v2/account")

    def place_order(self, **kwargs: Any) -> Dict[str, Any]:
        """
        Place a new order.

        Accepted kwargs mirror the Binance API parameters:
          symbol, side, type, quantity, price, stopPrice, timeInForce, ...
        """
        logger.info(
            "Placing order | symbol=%s side=%s type=%s qty=%s price=%s",
            kwargs.get("symbol"),
            kwargs.get("side"),
            kwargs.get("type"),
            kwargs.get("quantity"),
            kwargs.get("price", "N/A"),
        )
        result = self._request("POST", "/fapi/v1/order", params=dict(kwargs))
        logger.info(
            "Order placed | orderId=%s status=%s executedQty=%s avgPrice=%s",
            result.get("orderId"),
            result.get("status"),
            result.get("executedQty"),
            result.get("avgPrice", "N/A"),
        )
        return result

    def cancel_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """Cancel an open order by ID."""
        params = {"symbol": symbol, "orderId": order_id}
        logger.info("Cancelling order | symbol=%s orderId=%s", symbol, order_id)
        return self._request("DELETE", "/fapi/v1/order", params=params)

    def get_open_orders(self, symbol: Optional[str] = None) -> list:
        """List open orders, optionally filtered by symbol."""
        params = {}
        if symbol:
            params["symbol"] = symbol
        return self._request("GET", "/fapi/v1/openOrders", params=params)
