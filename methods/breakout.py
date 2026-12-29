import numpy as np
import pandas as pd


def breakout_vote(df: pd.DataFrame, period: int = 20) -> float:
    c, h, l = df["close"], df["high"], df["low"]
    hh = h.shift(1).rolling(period).max().iloc[-1]
    ll = l.shift(1).rolling(period).min().iloc[-1]
    if c.iloc[-1] > hh:
        return 1.0
    if c.iloc[-1] < ll:
        return -1.0
    return 0.0


def slope_vote(df: pd.DataFrame, period: int = 40) -> float:
    c = df["close"]
    y = c.iloc[-period:].to_numpy()
    slope = np.polyfit(np.arange(len(y)), y, 1)[0]
    return float(np.clip(slope / (c.iloc[-1] * 0.002 + 1e-9), -1.0, 1.0))
