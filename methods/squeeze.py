import numpy as np
import pandas as pd


def squeeze_vote(df: pd.DataFrame, period: int = 20) -> float:
    """Detects Bollinger Band vs Keltner Channel squeeze breakout."""
    c, h, l = df["close"], df["high"], df["low"]
    sma = c.rolling(period).mean()
    std = c.rolling(period).std()
    bb_upper = sma + 2.0 * std
    bb_lower = sma - 2.0 * std

    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    atr = tr.rolling(period).mean()
    kc_upper = sma + 1.5 * atr
    kc_lower = sma - 1.5 * atr

    # Check if previous bar was in a squeeze and current bar broke out
    was_squeeze = (bb_upper.iloc[-2] < kc_upper.iloc[-2]) and (bb_lower.iloc[-2] > kc_lower.iloc[-2])
    if was_squeeze and c.iloc[-1] > bb_upper.iloc[-1]:
        return 1.0
    if was_squeeze and c.iloc[-1] < bb_lower.iloc[-1]:
        return -1.0

    # Otherwise give mild bias toward position inside the bands
    band_pos = (c.iloc[-1] - bb_lower.iloc[-1]) / ((bb_upper.iloc[-1] - bb_lower.iloc[-1]) + 1e-9)
    return float(np.clip((band_pos - 0.5) * 1.2, -0.5, 0.5))
