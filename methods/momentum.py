import numpy as np
import pandas as pd


def compute_rsi(close: pd.Series, period: int = 14) -> float:
    delta = close.diff()
    gain = delta.clip(lower=0).rolling(period).mean()
    loss = (-delta.clip(upper=0)).rolling(period).mean().replace(0, 1e-9)
    return float((100 - (100 / (1 + gain / loss))).iloc[-1])


def momentum_vote(df: pd.DataFrame) -> tuple[float, float]:
    c, v = df["close"], df["volume"]
    rsi = compute_rsi(c, 14)
    vol_ratio = float(v.iloc[-1] / (v.rolling(20).mean().iloc[-1] + 1e-9))

    if 40 <= rsi <= 70:
        direction = 1.0
    elif 30 <= rsi <= 60:
        direction = -1.0
    else:
        direction = 0.0

    vote = float(np.clip(direction * min(vol_ratio / 1.5, 1.2), -1.0, 1.0))
    return vote, rsi
