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
def funding_oi_vote(
    ex: ccxt.Exchange,
    symbol: str,
    timeframe: str = "1h",
    cache: dict[str, float] | None = None,
) -> float:
    if cache is not None and symbol in cache:
        return cache[symbol]

    fr = fetch_funding(ex, symbol)
    oi_delta = 0.0
    try:
        if hasattr(ex, "fetch_open_interest_history"):
            hist = ex.fetch_open_interest_history(symbol, timeframe=timeframe, limit=6)
            if hist and len(hist) >= 2:
                first_oi = float(hist[0].get("openInterestAmount") or hist[0].get("openInterestValue") or 0.0)
                last_oi = float(hist[-1].get("openInterestAmount") or hist[-1].get("openInterestValue") or 0.0)
                if first_oi > 0 and last_oi > 0:
                    oi_delta = (last_oi - first_oi) / first_oi
    except Exception:
        oi_delta = 0.0

    vote = 0.0
    if fr >= 0.0008:
        vote -= 0.7
    elif fr <= -0.0008:
        vote += 0.7
    if abs(oi_delta) >= 0.05:
        vote += 0.3 * (1.0 if oi_delta > 0 else -1.0)

    vote = float(np.clip(vote, -1.0, 1.0))
    if cache is not None:
        cache[symbol] = vote
    return vote
