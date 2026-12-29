import numpy as np
import pandas as pd


def trend_vote(df_primary: pd.DataFrame) -> float:
    c = df_primary["close"]
    ema_fast = c.ewm(span=20, adjust=False).mean().iloc[-1]
    ema_slow = c.ewm(span=100, adjust=False).mean().iloc[-1]
    return float(np.sign(ema_fast - ema_slow))


def mtf_vote(df_confirm: pd.DataFrame) -> float:
    c = df_confirm["close"]
    ema_fast = c.ewm(span=20, adjust=False).mean().iloc[-1]
    ema_slow = c.ewm(span=50, adjust=False).mean().iloc[-1]
    return float(np.sign(ema_fast - ema_slow))
def fetch_mtf_vote(
    ex,
    symbol: str,
    primary_tf: str,
    cache: dict[tuple[str, str], float] | None = None,
) -> float:
    mtf_map = {"5m": "1h", "15m": "1h", "30m": "4h", "1h": "4h", "2h": "4h", "4h": "1d"}
    htf = mtf_map.get(primary_tf, "4h")
    key = (symbol, htf)
    if cache is not None and key in cache:
        return cache[key]

    try:
        ohlcv = ex.fetch_ohlcv(symbol, timeframe=htf, limit=80)
        if not ohlcv or len(ohlcv) < 55:
            vote = 0.0
        else:
            df_htf = pd.DataFrame(ohlcv, columns=["timestamp", "open", "high", "low", "close", "volume"])
            vote = mtf_vote(df_htf)
    except Exception:
        vote = 0.0

    if cache is not None:
        cache[key] = vote
    return vote
