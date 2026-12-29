import csv
import os
from datetime import datetime, timezone
import ccxt
import numpy as np
import pandas as pd

import config
from methods.trend import trend_vote, mtf_vote
from methods.breakout import breakout_vote, slope_vote
from methods.smc import smc_vote
from methods.momentum import momentum_vote
from methods.orderflow import orderbook_vote, fetch_funding
from methods.regime import regime_vote, compute_adx
from methods.squeeze import squeeze_vote
from methods.vwap import vwap_vote
from methods.mean_reversion import mean_reversion_vote
from methods.timing import entry_timing_verdict


def compute_atr(df: pd.DataFrame, period: int = 14) -> float:
    c, h, l = df["close"], df["high"], df["low"]
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    return float(tr.rolling(period).mean().iloc[-1])


def _normalize_weights(weights: dict[str, float], keys: list[str]) -> dict[str, float]:
    sub = {k: float(weights.get(k, 0.0)) for k in keys}
    total = sum(sub.values())
    if total <= 0:
        return {k: 1.0 / len(keys) for k in keys}
    return {k: v / total for k, v in sub.items()}


def _safe_orderbook_vote(ex: ccxt.Exchange, symbol: str) -> float:
    try:
        return float(orderbook_vote(ex, symbol))
    except Exception:
        return 0.0


def _safe_funding(ex: ccxt.Exchange, symbol: str) -> float:
    try:
        val = fetch_funding(ex, symbol)
        return 0.0 if val is None or np.isnan(val) else float(val)
    except Exception:
        return 0.0


def evaluate_symbol(ex: ccxt.Exchange, symbol: str) -> dict | None:
    try:
        ohlcv_primary = ex.fetch_ohlcv(symbol, timeframe=config.PRIMARY_TF, limit=160)
        ohlcv_confirm = ex.fetch_ohlcv(symbol, timeframe=config.CONFIRM_TF, limit=80)
    except Exception:
        return None
    if (
        not ohlcv_primary
        or len(ohlcv_primary) < 110
        or not ohlcv_confirm
        or len(ohlcv_confirm) < 30
    ):
        return None

    df = pd.DataFrame(ohlcv_primary, columns=["ts", "open", "high", "low", "close", "volume"])
    df1 = pd.DataFrame(ohlcv_confirm, columns=["ts", "open", "high", "low", "close", "volume"])

    v_mom, rsi = momentum_vote(df)
    v_regime, adx = regime_vote(df)
    if np.isnan(adx):
        adx = compute_adx(df, 14)

    v_mr = mean_reversion_vote(df, adx)

    votes = {
        "trend": trend_vote(df),
        "mtf": mtf_vote(df1),
        "breakout": breakout_vote(df),
        "slope": slope_vote(df),
        "smc": smc_vote(df),
        "momentum": v_mom,
        "orderbook": _safe_orderbook_vote(ex, symbol),
        "regime": v_regime,
        "squeeze": squeeze_vote(df),
        "vwap": vwap_vote(df),
        "mean_reversion": v_mr,
    }

    range_threshold = getattr(config, "ADX_RANGE_THRESHOLD", 22.0)
    is_ranging = adx < range_threshold

    if is_ranging:
        raw_weights = {
            "trend": 0.05,
            "mtf": 0.05,
            "breakout": 0.05,
            "slope": 0.05,
            "smc": 0.12,
            "momentum": 0.08,
            "orderbook": 0.12,
            "regime": 0.04,
            "squeeze": 0.06,
            "vwap": 0.10,
            "mean_reversion": 0.28,
        }
        sl_mult = getattr(config, "RANGE_SL_ATR_MULT", 1.0)
        tp_mult = getattr(config, "RANGE_TP_ATR_MULT", 1.2)
    else:
        raw_weights = getattr(config, "WEIGHTS", {})
        sl_mult = getattr(config, "TREND_SL_ATR_MULT", 1.5)
        tp_mult = getattr(config, "TREND_TP_ATR_MULT", 3.75)

    weights = _normalize_weights(raw_weights, list(votes.keys()))
    score = sum(weights[k] * votes[k] for k in votes)

    funding = _safe_funding(ex, symbol)
    funding_thresh = getattr(config, "FUNDING_PENALTY_THRESHOLD", 0.0008)
    funding_factor = getattr(config, "FUNDING_PENALTY_FACTOR", 0.75)
    if score > 0 and funding > funding_thresh:
        score *= funding_factor
    elif score < 0 and funding < -funding_thresh:
        score *= funding_factor

    price = float(df["close"].iloc[-1])
    atr = compute_atr(df, 14)

    agree_thresh = getattr(config, "VOTE_AGREE_THRESHOLD", 0.25)
    pos_votes = sum(1 for val in votes.values() if val > agree_thresh)
    neg_votes = sum(1 for val in votes.values() if val < -agree_thresh)

    min_score = getattr(config, "MIN_ABS_SCORE", 0.58)
    min_agree = getattr(config, "MIN_AGREE_METHODS", 5)

    if score >= min_score and pos_votes >= min_agree:
        side = "LONG"
        sl = price - sl_mult * atr
        tp = price + tp_mult * atr
    elif score <= -min_score and neg_votes >= min_agree:
        side = "SHORT"
        sl = price + sl_mult * atr
        tp = price - tp_mult * atr
    else:
        side, sl, tp = "HOLD", np.nan, np.nan

    regime_label = "RANGE" if is_ranging else "TREND"
    timing, timing_note = entry_timing_verdict(
        side=side,
        score=float(score),
        rsi=float(rsi),
        funding=float(funding),
        regime=regime_label,
    )

    return {
        "utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
        "symbol": symbol,
        "regime": regime_label,
        "adx": round(float(adx), 1),
        "side": side,
        "timing": timing,
        "score": round(float(score), 3),
        "agree": f"{pos_votes}L/{neg_votes}S",
        "price": round(price, 6),
        "sl": "" if np.isnan(sl) else round(float(sl), 6),
        "tp": "" if np.isnan(tp) else round(float(tp), 6),
        "funding": round(float(funding), 6),
        "rsi": round(float(rsi), 1),
        "timing_note": timing_note,
    }


def append_csv(rows: list[dict]) -> None:
    if not rows:
        return
    log_file = getattr(config, "LOG_FILE", "futures_signals_log.csv")
    exists = os.path.exists(log_file)
    fieldnames = list(rows[0].keys())
    with open(log_file, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        if not exists:
            w.writeheader()
        w.writerows(rows)
