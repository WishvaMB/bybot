import ccxt
import numpy as np


def orderbook_vote(ex: ccxt.Exchange, symbol: str, depth: int = 10) -> float:
    try:
        ob = ex.fetch_order_book(symbol, limit=20)
        bid_vol = sum(x[1] for x in ob.get("bids", [])[:depth])
        ask_vol = sum(x[1] for x in ob.get("asks", [])[:depth])
        total = bid_vol + ask_vol
        return float(np.clip((bid_vol - ask_vol) / total, -1.0, 1.0)) if total > 0 else 0.0
    except Exception:
        return 0.0


def fetch_funding(ex: ccxt.Exchange, symbol: str) -> float:
    try:
        fr = ex.fetch_funding_rate(symbol)
        return float(fr.get("fundingRate") or 0.0)
    except Exception:
        return 0.0
