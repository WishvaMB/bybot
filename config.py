import json
import os

# Base defaults (can be overridden at runtime via SCAN_OVERRIDES_JSON)
PRIMARY_TF = "1h"
TOP_COINS = 25
MIN_QUOTE_VOL_USDT = 5_000_000.0
MIN_ABS_SCORE = 0.55
MIN_AGREE_METHODS = 5

ALLOWED_TIMEFRAMES = ("5m", "15m", "30m", "1h", "2h", "4h")


def load_runtime_config(apply_to_module: bool = True) -> dict:
    """Parse SCAN_OVERRIDES_JSON and optionally apply values onto the config module."""
    cfg = {
        "PRIMARY_TF": PRIMARY_TF,
        "TOP_COINS": TOP_COINS,
        "MIN_QUOTE_VOL_USDT": MIN_QUOTE_VOL_USDT,
        "MIN_ABS_SCORE": MIN_ABS_SCORE,
        "MIN_AGREE_METHODS": MIN_AGREE_METHODS,
    }

    raw = (os.environ.get("SCAN_OVERRIDES_JSON") or "").strip()
    if not raw:
        if apply_to_module:
            globals().update(cfg)
        return cfg

    try:
        ov = json.loads(raw)
    except Exception as exc:
        print(f"Warning: invalid SCAN_OVERRIDES_JSON, keeping defaults: {exc}")
        if apply_to_module:
            globals().update(cfg)
        return cfg

    if not isinstance(ov, dict):
        if apply_to_module:
            globals().update(cfg)
        return cfg

    tf = ov.get("primary_tf")
    if isinstance(tf, str) and tf in ALLOWED_TIMEFRAMES:
        cfg["PRIMARY_TF"] = tf

    top = ov.get("top_coins")
    if isinstance(top, (int, float)) and not isinstance(top, bool) and 1 <= top <= 100:
        cfg["TOP_COINS"] = int(round(top))

    vol = ov.get("min_vol")
    if isinstance(vol, (int, float)) and not isinstance(vol, bool) and vol >= 0:
        cfg["MIN_QUOTE_VOL_USDT"] = float(vol)

    score = ov.get("min_score")
    if isinstance(score, (int, float)) and not isinstance(score, bool) and 0.0 <= score <= 1.0:
        cfg["MIN_ABS_SCORE"] = float(score)

    agree = ov.get("min_agree")
    if isinstance(agree, (int, float)) and not isinstance(agree, bool) and 1 <= agree <= 11:
        cfg["MIN_AGREE_METHODS"] = int(round(agree))

    if apply_to_module:
        globals().update(cfg)

    return cfg
