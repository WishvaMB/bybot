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
