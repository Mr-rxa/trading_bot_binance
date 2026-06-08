#!/usr/bin/env python3
"""
cli.py — Trading Bot CLI entry point.

Usage examples:
  python cli.py place --symbol BTCUSDT --side BUY  --type MARKET --quantity 0.001
  python cli.py place --symbol BTCUSDT --side SELL --type LIMIT  --quantity 0.001 --price 50000
  python cli.py place --symbol BTCUSDT --side BUY  --type STOP_MARKET --quantity 0.001 --stop-price 25000
  python cli.py account
  python cli.py open-orders --symbol BTCUSDT
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import textwrap
from typing import Optional

from bot.client import BinanceFuturesClient, BinanceAPIError, BinanceNetworkError
from bot.logging_config import setup_logging
from bot.orders import place_order


# ── Helpers ──────────────────────────────────────────────────────────────────

def get_credentials() -> tuple[str, str]:
    """
    Load API credentials from environment variables.
    BINANCE_TESTNET_API_KEY and BINANCE_TESTNET_API_SECRET must be set.
    """
    api_key = os.getenv("BINANCE_TESTNET_API_KEY", "").strip()
    api_secret = os.getenv("BINANCE_TESTNET_API_SECRET", "").strip()
    if not api_key or not api_secret:
        print(
            "\n❌  Missing credentials.\n"
            "    Set environment variables:\n"
            "      export BINANCE_TESTNET_API_KEY=<your-key>\n"
            "      export BINANCE_TESTNET_API_SECRET=<your-secret>\n",
            file=sys.stderr,
        )
        sys.exit(1)
    return api_key, api_secret


def build_client() -> BinanceFuturesClient:
    api_key, api_secret = get_credentials()
    return BinanceFuturesClient(api_key=api_key, api_secret=api_secret)


# ── Sub-command handlers ─────────────────────────────────────────────────────

def cmd_place(args: argparse.Namespace) -> int:
    client = build_client()
    try:
        result = place_order(
            client=client,
            symbol=args.symbol,
            side=args.side.upper(),
            order_type=args.type.upper(),
            quantity=str(args.quantity),
            price=str(args.price) if args.price else None,
            stop_price=str(args.stop_price) if args.stop_price else None,
        )
    except ValueError as exc:
        print(f"\n❌  Validation error: {exc}", file=sys.stderr)
        return 1
    except BinanceAPIError as exc:
        print(f"\n❌  API error [{exc.code}]: {exc.message}", file=sys.stderr)
        return 1
    except BinanceNetworkError as exc:
        print(f"\n❌  Network error: {exc}", file=sys.stderr)
        return 1

    print(f"\n✅  Order placed successfully!\n{result}")
    return 0


def cmd_account(args: argparse.Namespace) -> int:
    client = build_client()
    try:
        account = client.get_account()
    except (BinanceAPIError, BinanceNetworkError) as exc:
        print(f"\n❌  {exc}", file=sys.stderr)
        return 1

    assets = [a for a in account.get("assets", []) if float(a.get("walletBalance", 0)) > 0]
    print("\n📊  Account Balances (non-zero)")
    print("─" * 50)
    for a in assets:
        print(
            f"  {a['asset']:<10} wallet={float(a['walletBalance']):.4f}"
            f"  unrealised PnL={float(a['unrealizedProfit']):.4f}"
        )
    print("─" * 50)
    return 0


def cmd_open_orders(args: argparse.Namespace) -> int:
    client = build_client()
    try:
        orders = client.get_open_orders(symbol=args.symbol)
    except (BinanceAPIError, BinanceNetworkError) as exc:
        print(f"\n❌  {exc}", file=sys.stderr)
        return 1

    if not orders:
        print("\nℹ️   No open orders found.")
        return 0

    print(f"\n📋  Open Orders ({len(orders)})")
    print("─" * 60)
    for o in orders:
        print(
            f"  #{o['orderId']}  {o['symbol']}  {o['side']}  {o['type']}"
            f"  qty={o['origQty']}  price={o['price']}  status={o['status']}"
        )
    print("─" * 60)
    return 0


# ── Argument parser ───────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance Futures Testnet Trading Bot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent(
            """\
            Examples:
              python cli.py place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
              python cli.py place --symbol ETHUSDT --side SELL --type LIMIT  --quantity 0.1 --price 3000
              python cli.py place --symbol BTCUSDT --side BUY  --type STOP_MARKET --quantity 0.001 --stop-price 25000
              python cli.py account
              python cli.py open-orders --symbol BTCUSDT
            """
        ),
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Console log verbosity (default: INFO; file always DEBUG)",
    )

    sub = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    # ── place ────────────────────────────────────────────────────────────────
    place_p = sub.add_parser("place", help="Place a new order")
    place_p.add_argument("--symbol",     required=True, help="e.g. BTCUSDT")
    place_p.add_argument("--side",       required=True, choices=["BUY", "SELL", "buy", "sell"],
                         help="BUY or SELL")
    place_p.add_argument("--type",       required=True,
                         choices=["MARKET", "LIMIT", "STOP_MARKET",
                                  "market", "limit", "stop_market"],
                         metavar="TYPE", help="MARKET | LIMIT | STOP_MARKET")
    place_p.add_argument("--quantity",   required=True, type=float, help="Order quantity")
    place_p.add_argument("--price",      type=float, default=None,
                         help="Limit price (required for LIMIT)")
    place_p.add_argument("--stop-price", type=float, default=None, dest="stop_price",
                         help="Stop price (required for STOP_MARKET)")
    place_p.set_defaults(func=cmd_place)

    # ── account ──────────────────────────────────────────────────────────────
    acc_p = sub.add_parser("account", help="Show account balances")
    acc_p.set_defaults(func=cmd_account)

    # ── open-orders ──────────────────────────────────────────────────────────
    oo_p = sub.add_parser("open-orders", help="List open orders")
    oo_p.add_argument("--symbol", default=None, help="Filter by symbol")
    oo_p.set_defaults(func=cmd_open_orders)

    return parser


# ── Main ──────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    log = setup_logging(args.log_level)
    log.debug("CLI started | args=%s", vars(args))

    rc = args.func(args)
    sys.exit(rc)


if __name__ == "__main__":
    main()
