PRIMARY_TF = "4h"
CONFIRM_TF = "1h"
MIN_QUOTE_VOL_USDT = 50_000_000
TOP_COINS = 8
EXTRA_WATCHLIST = ["TRB/USDT:USDT"]

MIN_ABS_SCORE = 0.58
MIN_AGREE_METHODS = 5
ADX_RANGE_THRESHOLD = 22.0
LOG_FILE = "futures_signals_log.csv"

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
