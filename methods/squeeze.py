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

def bb_width_expansion_vote(df: pd.DataFrame, period: int = 20, mult: float = 2.0) -> float:
    """Bollinger Band width compression followed by breakout expansion."""
    if len(df) < period + 15:
        return 0.0

    c = df["close"]
    sma = c.rolling(period).mean()
    std = c.rolling(period).std()
    upper = sma + mult * std
    lower = sma - mult * std
    width = (upper - lower) / (sma.abs() + 1e-9)

    prev_min = float(width.iloc[-14:-2].min())
    prev_w = float(width.iloc[-2])
    curr_w = float(width.iloc[-1])
    price = float(c.iloc[-1])

    fired = (prev_w <= prev_min * 1.15) and (curr_w > prev_w * 1.20)
    if fired and price > float(upper.iloc[-1]):
        return 1.0
    if fired and price < float(lower.iloc[-1]):
        return -1.0
    return 0.0

    
    # Check if previous bar was in a squeeze and current bar broke out
    was_squeeze = (bb_upper.iloc[-2] < kc_upper.iloc[-2]) and (bb_lower.iloc[-2] > kc_lower.iloc[-2])
    if was_squeeze and c.iloc[-1] > bb_upper.iloc[-1]:
        return 1.0
    if was_squeeze and c.iloc[-1] < bb_lower.iloc[-1]:
        return -1.0

    # Otherwise give mild bias toward position inside the bands
    band_pos = (c.iloc[-1] - bb_lower.iloc[-1]) / ((bb_upper.iloc[-1] - bb_lower.iloc[-1]) + 1e-9)
    return float(np.clip((band_pos - 0.5) * 1.2, -0.5, 0.5))
