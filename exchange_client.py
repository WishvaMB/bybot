import os
import ccxt
import numpy as np
import pandas as pd
import config


def make_exchange() -> ccxt.Exchange:
    exchange_id = os.environ.get("EXCHANGE_ID", "okx").strip().lower()

    if exchange_id == "binanceusdm":
        ex = ccxt.binanceusdm({
            "enableRateLimit": True,
            "options": {"defaultType": "swap"},
        })
    elif exchange_id == "bybit":
        ex = ccxt.bybit({
            "enableRateLimit": True,
            "options": {"defaultType": "linear"},
        })
    elif exchange_id == "kucoin":
        ex = ccxt.kucoinfutures({
            "enableRateLimit": True,
        })
    elif exchange_id == "gateio":
        ex = ccxt.gateio({
            "enableRateLimit": True,
            "options": {"defaultType": "swap"},
        })
    else:
        ex = ccxt.okx({
            "enableRateLimit": True,
            "options": {"defaultType": "swap"},
        })

    ex.load_markets()
    return ex


def _resolve_market_symbol(ex: ccxt.Exchange, sym: str) -> str | None:
    if sym in ex.markets:
        return sym
    if ":" not in sym and sym.endswith("/USDT"):
        swap_sym = f"{sym}:USDT"
        if swap_sym in ex.markets:
            return swap_sym
    return None


def get_momentum_symbols(ex: ccxt.Exchange) -> list[str]:
    tickers = ex.fetch_tickers()
    rows = []
    for sym, t in tickers.items():
        market = ex.markets.get(sym, {})
        if market.get("active") is False:
            continue
        if market.get("quote") != "USDT":
            continue
        if market.get("linear") is False and market.get("swap") is not True:
            continue
        qvol = float(t.get("quoteVolume") or 0.0)
        pct = float(t.get("percentage") or 0.0)
        if qvol >= config.MIN_QUOTE_VOL_USDT and abs(pct) >= 3.0:
            rows.append({"symbol": sym, "rank": abs(pct) * np.log10(max(qvol, 1.0))})

    picked = []
    if rows:
        df = pd.DataFrame(rows).sort_values("rank", ascending=False).head(config.TOP_COINS)
        picked = df["symbol"].tolist()

    for sym in getattr(config, "EXTRA_WATCHLIST", []):
        resolved = _resolve_market_symbol(ex, sym)
        if resolved and resolved not in picked:
            picked.append(resolved)
    return picked
