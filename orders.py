"""
High-level order placement logic.

Bridges validated user input → BinanceFuturesClient, and formats
the response into a clean summary dict ready for display.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

from .client import BinanceFuturesClient, BinanceAPIError, BinanceNetworkError
from .validators import (
    validate_symbol,
    validate_side,
    validate_order_type,
    validate_quantity,
    validate_price,
    validate_stop_price,
)

logger = logging.getLogger("trading_bot.orders")


class OrderResult:
    """Normalised view of a Binance order response."""

    def __init__(self, raw: Dict[str, Any]) -> None:
        self.order_id: int = raw.get("orderId", 0)
        self.symbol: str = raw.get("symbol", "")
        self.side: str = raw.get("side", "")
        self.order_type: str = raw.get("type", "")
        self.status: str = raw.get("status", "")
        self.orig_qty: str = raw.get("origQty", "")
        self.executed_qty: str = raw.get("executedQty", "")
        self.avg_price: str = raw.get("avgPrice", "0")
        self.price: str = raw.get("price", "0")
        self.time_in_force: str = raw.get("timeInForce", "")
        self.raw = raw

    def __str__(self) -> str:
        lines = [
            "─" * 50,
            f"  Order ID     : {self.order_id}",
            f"  Symbol       : {self.symbol}",
            f"  Side         : {self.side}",
            f"  Type         : {self.order_type}",
            f"  Status       : {self.status}",
            f"  Orig Qty     : {self.orig_qty}",
            f"  Executed Qty : {self.executed_qty}",
            f"  Avg Price    : {self.avg_price}",
        ]
        if self.order_type == "LIMIT":
            lines.append(f"  Limit Price  : {self.price}")
        if self.time_in_force:
            lines.append(f"  TimeInForce  : {self.time_in_force}")
        lines.append("─" * 50)
        return "\n".join(lines)


def place_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: Optional[str] = None,
    stop_price: Optional[str] = None,
) -> OrderResult:
    """
    Validate inputs and place an order via the client.

    Returns an OrderResult on success.
    Raises ValueError (bad input), BinanceAPIError, or BinanceNetworkError.
    """
    # ── Validation ───────────────────────────────────────────────────────────
    symbol = validate_symbol(symbol)
    side = validate_side(side)
    order_type = validate_order_type(order_type)
    quantity = validate_quantity(quantity)
    price = validate_price(price, order_type)
    stop_price = validate_stop_price(stop_price, order_type)

    # ── Build API params ─────────────────────────────────────────────────────
    params: Dict[str, Any] = {
        "symbol": symbol,
        "side": side,
        "type": order_type,
        "quantity": quantity,
    }

    if order_type == "LIMIT":
        params["price"] = price
        params["timeInForce"] = "GTC"

    if order_type == "STOP_MARKET" and stop_price:
        params["stopPrice"] = stop_price

    # ── Print request summary ────────────────────────────────────────────────
    print("\n📋  Order Request Summary")
    print("─" * 50)
    for k, v in params.items():
        print(f"  {k:<20}: {v}")
    print("─" * 50)

    logger.info("Submitting order | %s", params)

    try:
        raw = client.place_order(**params)
    except BinanceAPIError as exc:
        logger.error("Order failed | %s", exc)
        raise
    except BinanceNetworkError as exc:
        logger.error("Network failure during order | %s", exc)
        raise

    return OrderResult(raw)
