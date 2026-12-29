import ccxt
import numpy as np
import pandas as pd
import config


import os
import ccxt


def make_exchange():
    exchange_id = os.environ.get("EXCHANGE_ID", "bybit").strip().lower()

    if exchange_id == "binanceusdm":
        ex = ccxt.binanceusdm({
            "enableRateLimit": True,
            "options": {"defaultType": "swap"},
        })
    elif exchange_id == "okx":
        ex = ccxt.okx({
            "enableRateLimit": True,
            "options": {"defaultType": "swap"},
        })
    else:
        ex = ccxt.bybit({
            "enableRateLimit": True,
            "options": {"defaultType": "linear"},
        })

    ex.load_markets()
    return ex


def get_momentum_symbols(ex: ccxt.Exchange) -> list[str]:
    tickers = ex.fetch_tickers()
    rows = []
    for sym, t in tickers.items():
        market = ex.markets.get(sym, {})
        if market.get("quote") != "USDT" or not market.get("linear"):
            continue
        qvol = float(t.get("quoteVolume") or 0.0)
        pct = float(t.get("percentage") or 0.0)
        if qvol >= config.MIN_QUOTE_VOL_USDT and abs(pct) >= 3.0:
            rows.append({"symbol": sym, "rank": abs(pct) * np.log10(max(qvol, 1.0))})

    picked = []
    if rows:
        df = pd.DataFrame(rows).sort_values("rank", ascending=False).head(config.TOP_COINS)
        picked = df["symbol"].tolist()
    for sym in config.EXTRA_WATCHLIST:
        if sym in ex.markets and sym not in picked:
            picked.append(sym)
    return picked
