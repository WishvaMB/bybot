import numpy as np
import pandas as pd


def vwap_vote(df: pd.DataFrame, window: int = 30) -> float:
    """Rolling VWAP bias combined with intra-candle buying/selling delta proxy."""
    h, l, c, v = df["high"], df["low"], df["close"], df["volume"]
    typical_price = (h + l + c) / 3.0
    rolling_vwap = (typical_price * v).rolling(window).sum() / (v.rolling(window).sum() + 1e-9)

    price_vs_vwap = 1.0 if c.iloc[-1] > rolling_vwap.iloc[-1] else -1.0

    # Candle delta proxy: close near high = buying pressure, close near low = selling pressure
    candle_pos = (c.iloc[-1] - l.iloc[-1]) / ((h.iloc[-1] - l.iloc[-1]) + 1e-9)
    delta_bias = (candle_pos - 0.5) * 2.0  # scales from -1 to +1

    return float(np.clip(0.60 * price_vs_vwap + 0.40 * delta_bias, -1.0, 1.0))
