# 🤖 Binance Futures Testnet Trading Bot

A clean, production-ready Python trading bot for placing orders on the Binance USDT-M Futures Testnet.

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Low-level Binance REST client (signing, HTTP, error handling)
│   ├── orders.py          # Order placement logic + OrderResult response model
│   ├── validators.py      # Input validation (symbol, side, type, qty, price)
│   └── logging_config.py  # Rotating file + console logger setup
├── cli.py                 # CLI entry point (argparse)
├── logs/
│   └── trading_bot.log    # Generated at runtime (sample included)
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Register on Binance Futures Testnet

1. Visit [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Sign in with GitHub or create an account
3. Navigate to **API Management** → generate API Key & Secret
4. Keep the secret safe — you won't see it again

### 2. Clone & install dependencies

```bash
git clone https://github.com/Mr-rxa/trading_bot_binance.git
cd trading_bot

python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate

pip install -r requirements.txt
```

### 3. Set credentials as environment variables

**Linux / macOS:**
```bash
export BINANCE_TESTNET_API_KEY=your_api_key_here
export BINANCE_TESTNET_API_SECRET=your_api_secret_here
```

**Windows (PowerShell):**
```powershell
$env:BINANCE_TESTNET_API_KEY = "your_api_key_here"
$env:BINANCE_TESTNET_API_SECRET = "your_api_secret_here"
```

> **Tip:** Add these to a `.env` file and source it, or use a secrets manager. Never commit credentials.

---

## How to Run

### Place a MARKET order

```bash
python cli.py place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

### Place a LIMIT order

```bash
python cli.py place --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 72000
```

### Place a STOP_MARKET order (Bonus)

```bash
python cli.py place --symbol ETHUSDT --side BUY --type STOP_MARKET --quantity 0.01 --stop-price 3200
```

### View account balances

```bash
python cli.py account
```

### List open orders

```bash
python cli.py open-orders --symbol BTCUSDT
```

### Increase log verbosity (DEBUG to console)

```bash
python cli.py --log-level DEBUG place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

---

## Sample Output

### Successful MARKET order

```
📋  Order Request Summary
──────────────────────────────────────────────────
  symbol              : BTCUSDT
  side                : BUY
  type                : MARKET
  quantity            : 0.001
──────────────────────────────────────────────────

✅  Order placed successfully!
──────────────────────────────────────────────────
  Order ID     : 3951680543
  Symbol       : BTCUSDT
  Side         : BUY
  Type         : MARKET
  Status       : FILLED
  Orig Qty     : 0.001
  Executed Qty : 0.001
  Avg Price    : 68421.50
──────────────────────────────────────────────────
```

### Validation error example

```
❌  Validation error: Price is required for LIMIT orders.
```

---

## Logging

All API interactions are written to `logs/trading_bot.log`:

- **File**: DEBUG level — every request, response payload, and error
- **Console**: INFO level by default (configurable via `--log-level`)
- Rotating: max 5 MB per file, keeps 3 backups

Sample log entries are included in `logs/trading_bot.log`.

---

## Assumptions

1. **Testnet only** — the base URL is hardcoded to `https://testnet.binancefuture.com`. To target production, instantiate `BinanceFuturesClient` with a different `base_url`.
2. **LIMIT orders** always use `timeInForce=GTC` (Good Till Cancelled). This is the safest default for testnet usage.
3. **Quantity precision** — Binance enforces per-symbol precision rules (`LOT_SIZE` filter). If you receive a `-1111` error, adjust quantity to the correct decimal places for that symbol (e.g. 3 decimals for BTCUSDT).
4. **Credentials** are loaded from environment variables, not config files, to avoid accidental exposure.

---

## Dependencies

| Package  | Purpose                         |
|----------|---------------------------------|
| requests | HTTP client for REST API calls  |

Python 3.8+ required (uses `from __future__ import annotations`).
