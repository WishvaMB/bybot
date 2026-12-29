import numpy as np
import pandas as pd


def compute_adx(df: pd.DataFrame, period: int = 14) -> float:
    h, l, c = df["high"], df["low"], df["close"]
    plus_dm = h.diff().clip(lower=0)
    minus_dm = (-l.diff()).clip(lower=0)
    plus_dm = plus_dm.where(plus_dm > minus_dm, 0.0)
    minus_dm = minus_dm.where(minus_dm > plus_dm, 0.0)

    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    atr = tr.rolling(period).mean().replace(0, 1e-9)

    plus_di = 100 * (plus_dm.rolling(period).mean() / atr)
    minus_di = 100 * (minus_dm.rolling(period).mean() / atr)
    dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, 1e-9)
    return float(dx.rolling(period).mean().iloc[-1])


def regime_vote(df: pd.DataFrame, adx_period: int = 14) -> tuple[float, float]:
    """Returns (directional_vote, adx_value). Filters choppy markets."""
    adx = compute_adx(df, adx_period)
    c = df["close"]
    # Direction via 20-bar net change
    er_change = float(c.iloc[-1] - c.iloc[-20])
    if adx < 20:
        return 0.0, adx  # Sideways/choppy regime
    strength = min((adx - 20) / 25.0, 1.0)
    return float(np.sign(er_change) * strength), adx
