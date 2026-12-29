import csv
import math
import os
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import config

CSV_FILE = "futures_signals_log.csv"
LK_TZ = ZoneInfo("Asia/Colombo")


def _ema(values: list[float], period: int) -> list[float]:
    if not values:
        return []
    k = 2.0 / (period + 1.0)
    out = [values[0]]
    for v in values[1:]:
        out.append(v * k + out[-1] * (1.0 - k))
    return out


def _rsi(closes: list[float], period: int = 14) -> float:
    if len(closes) <= period:
        return 50.0
    gains = []
    losses = []
    for i in range(1, len(closes)):
        diff = closes[i] - closes[i - 1]
        gains.append(max(diff, 0.0))
        losses.append(max(-diff, 0.0))

    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period
    for i in range(period, len(gains)):
        avg_gain = (avg_gain * (period - 1) + gains[i]) / period
        avg_loss = (avg_loss * (period - 1) + losses[i]) / period

    if avg_loss == 0:
        return 100.0 if avg_gain > 0 else 50.0
    rs = avg_gain / avg_loss
    return 100.0 - (100.0 / (1.0 + rs))


def _atr(highs: list[float], lows: list[float], closes: list[float], period: int = 14) -> float:
    if len(closes) < 2:
        return 0.0
    trs = []
    for i in range(1, len(closes)):
        tr = max(
            highs[i] - lows[i],
            abs(highs[i] - closes[i - 1]),
            abs(lows[i] - closes[i - 1]),
        )
        trs.append(tr)
    window = trs[-period:]
    return sum(window) / len(window) if window else 0.0


def _adx_approx(highs: list[float], lows: list[float], closes: list[float], period: int = 14) -> float:
    if len(closes) <= period + 1:
        return 20.0
    plus_dm = []
    minus_dm = []
    trs = []
    for i in range(1, len(closes)):
        up = highs[i] - highs[i - 1]
        dn = lows[i - 1] - lows[i]
        plus_dm.append(up if (up > dn and up > 0) else 0.0)
        minus_dm.append(dn if (dn > up and dn > 0) else 0.0)
        trs.append(max(highs[i] - lows[i], abs(highs[i] - closes[i - 1]), abs(lows[i] - closes[i - 1])))

    tr_sum = sum(trs[-period:])
    if tr_sum <= 0:
        return 0.0
    plus_di = 100.0 * (sum(plus_dm[-period:]) / tr_sum)
    minus_di = 100.0 * (sum(minus_dm[-period:]) / tr_sum)
    denom = plus_di + minus_di
    if denom <= 0:
        return 0.0
    return 100.0 * abs(plus_di - minus_di) / denom


def evaluate_symbol(ex, symbol: str) -> dict | None:
    """Evaluate a symbol using runtime config.PRIMARY_TF, config.MIN_ABS_SCORE, and config.MIN_AGREE_METHODS."""
    cfg = config.load_runtime_config()
    timeframe = cfg["PRIMARY_TF"]
    min_score = cfg["MIN_ABS_SCORE"]
    min_agree = cfg["MIN_AGREE_METHODS"]

    try:
        ohlcv = ex.fetch_ohlcv(symbol, timeframe=timeframe, limit=120)
    except Exception as exc:
        print(f"OHLCV fetch failed for {symbol} ({timeframe}): {exc}")
        return None

    if not ohlcv or len(ohlcv) < 55:
        return None

    highs = [float(c[2]) for c in ohlcv]
    lows = [float(c[3]) for c in ohlcv]
    closes = [float(c[4]) for c in ohlcv]
    volumes = [float(c[5]) for c in ohlcv]

    price = closes[-1]
    if price <= 0 or math.isnan(price):
        return None

    ema20 = _ema(closes, 20)
    ema50 = _ema(closes, 50)
    rsi_val = _rsi(closes, 14)
    atr_val = _atr(highs, lows, closes, 14)
    adx_val = _adx_approx(highs, lows, closes, 14)

    # 11 lightweight directional votes (-1, 0, +1)
    votes: list[int] = []
    votes.append(1 if ema20[-1] > ema50[-1] else -1 if ema20[-1] < ema50[-1] else 0)
    votes.append(1 if price > ema20[-1] else -1 if price < ema20[-1] else 0)
    votes.append(1 if price > ema50[-1] else -1 if price < ema50[-1] else 0)
    votes.append(1 if closes[-1] > closes[-2] else -1 if closes[-1] < closes[-2] else 0)
    votes.append(1 if closes[-1] > closes[-4] else -1 if closes[-1] < closes[-4] else 0)
    votes.append(1 if closes[-1] > closes[-10] else -1 if closes[-1] < closes[-10] else 0)
    votes.append(1 if rsi_val > 55 else -1 if rsi_val < 45 else 0)
    votes.append(1 if (50 < rsi_val < 75) else -1 if (25 < rsi_val < 50) else 0)

    avg_vol = sum(volumes[-21:-1]) / max(len(volumes[-21:-1]), 1)
    vol_surge = volumes[-1] > avg_vol * 1.2 if avg_vol > 0 else False
    votes.append((1 if closes[-1] >= closes[-2] else -1) if vol_surge else 0)

    hh = max(highs[-21:-1])
    ll = min(lows[-21:-1])
    votes.append(1 if price > hh else -1 if price < ll else 0)
    votes.append(1 if adx_val >= 25 and ema20[-1] >= ema50[-1] else -1 if adx_val >= 25 else 0)

    long_votes = sum(1 for v in votes if v > 0)
    short_votes = sum(1 for v in votes if v < 0)

    if long_votes >= short_votes:
        side = "LONG"
        agree_count = long_votes
    else:
        side = "SHORT"
        agree_count = short_votes

    score = round(agree_count / len(votes), 4)
    regime = "TREND" if adx_val >= 25 else "RANGE"

    if agree_count < min_agree or score < min_score:
        side = "HOLD"

    sl_dist = atr_val * 1.5 if atr_val > 0 else price * 0.015
    tp_dist = atr_val * 3.0 if atr_val > 0 else price * 0.03

    if side == "LONG":
        sl = round(price - sl_dist, 6)
        tp = round(price + tp_dist, 6)
    elif side == "SHORT":
        sl = round(price + sl_dist, 6)
        tp = round(price - tp_dist, 6)
    else:
        sl = "-"
        tp = "-"

    now_lk = datetime.now(timezone.utc).astimezone(LK_TZ).strftime("%Y-%m-%d %H:%M +05:30")
    return {
        "symbol": symbol,
        "side": side,
        "score": score,
        "agree": f"{agree_count}/{len(votes)}",
        "rsi": round(rsi_val, 1),
        "price": price,
        "sl": sl,
        "tp": tp,
        "regime": regime,
        "adx": round(adx_val, 1),
        "timing": timeframe,
        "timing_note": f"tf={timeframe} top={cfg['TOP_COINS']} vol>={int(cfg['MIN_QUOTE_VOL_USDT'])}",
        "utc": now_lk,
    }
def _agree_count(row: dict) -> int:
    agree = str(row.get("agree", "0L/0S"))
    side = row.get("side", "HOLD")
    try:
        l_str, s_str = agree.split("/")
        l_cnt = int("".join(ch for ch in l_str if ch.isdigit()) or 0)
        s_cnt = int("".join(ch for ch in s_str if ch.isdigit()) or 0)
    except Exception:
        return 0
    if side == "LONG":
        return l_cnt
    if side == "SHORT":
        return s_cnt
    return max(l_cnt, s_cnt)


def rank_momentum_rows(rows: list[dict], total_methods: int = 15) -> list[dict]:
    """Rank evaluated coin dicts by 'best moment' momentum quality."""
    def _key(r: dict) -> tuple:
        side = r.get("side", "HOLD")
        actionable = 1 if side in ("LONG", "SHORT") else 0
        timing = str(r.get("timing", "")).upper()
        timing_bonus = 0.15 if "ENTER" in timing or "GO" in timing else (0.05 if "WATCH" in timing else 0.0)
        abs_score = abs(float(r.get("score", 0.0)))
        agree_ratio = _agree_count(r) / max(1, total_methods)
        adx = min(float(r.get("adx", 0.0)) / 50.0, 1.0)
        funding_drag = min(abs(float(r.get("funding", 0.0))) * 200.0, 0.25)
        quality = (0.50 * abs_score) + (0.25 * agree_ratio) + (0.15 * adx) + timing_bonus - (0.10 * funding_drag)
        return (actionable, quality, abs_score)

    return sorted(rows, key=_key, reverse=True)


def pick_best_moment(rows: list[dict], total_methods: int = 15) -> dict | None:
    ranked = rank_momentum_rows(rows, total_methods=total_methods)
    if not ranked:
        return None
    top = ranked[0]
    return top if top.get("side") in ("LONG", "SHORT") else None


def append_csv(rows: list[dict], path: str = CSV_FILE) -> None:
    if not rows:
        return
    fieldnames = [
        "utc", "symbol", "side", "score", "agree", "rsi",
        "price", "sl", "tp", "regime", "adx", "timing", "timing_note",
    ]
    file_exists = os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        if not file_exists:
            writer.writeheader()
        writer.writerows(rows)
