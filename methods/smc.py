import numpy as np
import pandas as pd


def smc_vote(df: pd.DataFrame, swing_lookback: int = 10) -> float:
    c, h, l = df["close"], df["high"], df["low"]
    swing_high = h.shift(1).rolling(swing_lookback).max().iloc[-1]
    swing_low = l.shift(1).rolling(swing_lookback).min().iloc[-1]

    # Break of Structure (BOS)
    bos = 1.0 if c.iloc[-1] > swing_high else (-1.0 if c.iloc[-1] < swing_low else 0.0)

    # Liquidity sweep wick proxy
    sweep_bull = (l.iloc[-1] < swing_low) and (c.iloc[-1] > swing_low)
    sweep_bear = (h.iloc[-1] > swing_high) and (c.iloc[-1] < swing_high)
    sweep = 1.0 if sweep_bull else (-1.0 if sweep_bear else 0.0)

    # 3-candle Fair Value Gap (FVG)
    fvg = 0.0
    if len(df) >= 5:
        if l.iloc[-1] > h.iloc[-3]:
            fvg = 1.0
        elif h.iloc[-1] < l.iloc[-3]:
            fvg = -1.0

    return float(np.clip(0.50 * bos + 0.25 * sweep + 0.25 * fvg, -1.0, 1.0))
