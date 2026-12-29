PRIMARY_TF = "4h"
CONFIRM_TF = "1h"
MIN_QUOTE_VOL_USDT = 50_000_000
TOP_COINS = 8
EXTRA_WATCHLIST = ["TRB/USDT:USDT"]

MIN_ABS_SCORE = 0.58
MIN_AGREE_METHODS = 5
ADX_RANGE_THRESHOLD = 22.0
LOG_FILE = "futures_signals_log.csv"

import json
import os

ALLOWED_TIMEFRAMES = {"5m", "15m", "30m", "1h", "2h", "4h"}


def apply_runtime_overrides() -> dict:
    raw = (os.environ.get("SCAN_OVERRIDES_JSON") or "").strip()
    applied = {}
    if not raw:
        return applied

    try:
        ov = json.loads(raw)
    except Exception as exc:
        print(f"Warning: invalid SCAN_OVERRIDES_JSON, keeping defaults: {exc}")
        return applied

    if not isinstance(ov, dict):
        return applied

    tf = ov.get("primary_tf")
    if isinstance(tf, str) and tf in ALLOWED_TIMEFRAMES:
        globals()["PRIMARY_TF"] = tf
        applied["PRIMARY_TF"] = tf

    top = ov.get("top_coins")
    if isinstance(top, (int, float)) and not isinstance(top, bool) and 1 <= top <= 100:
        globals()["TOP_COINS"] = int(round(top))
        applied["TOP_COINS"] = globals()["TOP_COINS"]

    vol = ov.get("min_vol")
    if isinstance(vol, (int, float)) and not isinstance(vol, bool) and vol >= 0:
        globals()["MIN_QUOTE_VOL_USDT"] = float(vol)
        applied["MIN_QUOTE_VOL_USDT"] = globals()["MIN_QUOTE_VOL_USDT"]

    score = ov.get("min_score")
    if isinstance(score, (int, float)) and not isinstance(score, bool) and 0.0 <= score <= 1.0:
        globals()["MIN_ABS_SCORE"] = float(score)
        applied["MIN_ABS_SCORE"] = globals()["MIN_ABS_SCORE"]

    agree = ov.get("min_agree")
    if isinstance(agree, (int, float)) and not isinstance(agree, bool) and 1 <= agree <= 11:
        globals()["MIN_AGREE_METHODS"] = int(round(agree))
        applied["MIN_AGREE_METHODS"] = globals()["MIN_AGREE_METHODS"]

    return applied


# Used when regime >= ADX_RANGE_THRESHOLD (TREND mode).
# In RANGE mode, engine.py uses its own regime-weighted profile.
WEIGHTS = {
    "trend": 0.14,
    "mtf": 0.10,
    "breakout": 0.10,
    "slope": 0.06,
    "smc": 0.16,
    "momentum": 0.08,
    "orderbook": 0.08,
    "regime": 0.10,
    "squeeze": 0.06,
    "vwap": 0.08,
    "mean_reversion": 0.06,
}

# Risk / Funding guardrails
FUNDING_PENALTY_THRESHOLD = 0.0008
FUNDING_PENALTY_FACTOR = 0.75
VOTE_AGREE_THRESHOLD = 0.25

TREND_SL_ATR_MULT = 1.5
TREND_TP_ATR_MULT = 3.75

RANGE_SL_ATR_MULT = 1.0
RANGE_TP_ATR_MULT = 1.2
