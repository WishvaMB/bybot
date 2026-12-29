import numpy as np
import pandas as pd


def compute_stochastic(df: pd.DataFrame, k_period: int = 14, d_period: int = 3) -> tuple[float, float]:
    h, l, c = df["high"], df["low"], df["close"]
    lowest_low = l.rolling(k_period).min()
    highest_high = h.rolling(k_period).max()
    k = 100 * (c - lowest_low) / ((highest_high - lowest_low) + 1e-9)
    d = k.rolling(d_period).mean()
    return float(k.iloc[-1]), float(d.iloc[-1])


def mean_reversion_vote(df: pd.DataFrame, adx: float, period: int = 20) -> float:
    """
    High-win-rate Mean Reversion (Stochastic + Bollinger %B fade).
    Only fires strongly when ADX < 25 (ranging market).
    """
    if adx > 25:
        return 0.0  # Disable in strong trends to avoid catching falling knives

    c = df["close"]
    sma = c.rolling(period).mean()
    std = c.rolling(period).std()
    bb_upper = sma + 2.0 * std
    bb_lower = sma - 2.0 * std
    bb_pct_b = float((c.iloc[-1] - bb_lower.iloc[-1]) / ((bb_upper.iloc[-1] - bb_lower.iloc[-1]) + 1e-9))

    k, d = compute_stochastic(df)

    # Oversold bounce setup (LONG)
    if bb_pct_b < 0.05 and k < 25 and k > d:
        return 1.0
    # Overbought fade setup (SHORT)
    if bb_pct_b > 0.95 and k > 75 and k < d:
        return -1.0

    # Mild bias if stretched
    if bb_pct_b < 0.15 and k < 30:
        return 0.5
    if bb_pct_b > 0.85 and k > 70:
        return -0.5

    return 0.0
