from datetime import datetime, timezone
from zoneinfo import ZoneInfo

LOCAL_TZ = ZoneInfo("Asia/Colombo")


def _minutes_to_next_funding(now_utc: datetime) -> int:
    # Standard 8h settlements: 00:00, 08:00, 16:00 UTC
    hour = now_utc.hour
    next_slot = ((hour // 8) + 1) * 8
    target = now_utc.replace(hour=0, minute=0, second=0, microsecond=0)
    if next_slot >= 24:
        target = target.replace(day=target.day)
        from datetime import timedelta
        target = target + timedelta(days=1)
    else:
        target = target.replace(hour=next_slot)
    return max(0, int((target - now_utc).total_seconds() // 60))


def session_info(now_utc: datetime | None = None) -> dict:
    now_utc = now_utc or datetime.now(timezone.utc)
    now_local = now_utc.astimezone(LOCAL_TZ)
    h = now_utc.hour
    is_weekend = now_utc.weekday() >= 5

    if 13 <= h < 17:
        session = "EU-US Overlap (Peak)"
        quality = "PRIME"
    elif 7 <= h < 13:
        session = "European Session"
        quality = "GOOD"
    elif 17 <= h < 21:
        session = "US Afternoon"
        quality = "GOOD"
    else:
        session = "Asian / Off-Peak"
        quality = "QUIET"

    mins_funding = _minutes_to_next_funding(now_utc)
    return {
        "utc_str": now_utc.strftime("%Y-%m-%d %H:%M UTC"),
        "local_str": now_local.strftime("%Y-%m-%d %H:%M %Z"),
        "session": session,
        "quality": quality,
        "is_weekend": is_weekend,
        "mins_to_funding": mins_funding,
    }


def entry_timing_verdict(
    side: str,
    score: float,
    rsi: float,
    funding: float,
    regime: str,
    now_utc: datetime | None = None,
) -> tuple[str, str]:
    """Returns (timing_badge, reason) for when to buy/sell/wait."""
    info = session_info(now_utc)

    # Funding squeeze / cost check near settlement
    if info["mins_to_funding"] <= 15:
        if (side == "LONG" and funding > 0.0005) or (side == "SHORT" and funding < -0.0005):
            return "AVOID_FUNDING", f"Settlement in {info['mins_to_funding']}m with crowded funding"

    if side == "LONG":
        if regime == "TREND" and rsi > 78:
            return "WAIT_PULLBACK", f"Overextended RSI ({rsi}) — wait for retest/pullback"
        if info["is_weekend"] and abs(score) < 0.65:
            return "WAIT_SESSION", "Weekend thin liquidity — prefer limit/smaller size"
        return "ENTER_NOW", f"{info['session']} aligned"

    if side == "SHORT":
        if regime == "TREND" and rsi < 22:
            return "WAIT_PULLBACK", f"Oversold RSI ({rsi}) — wait for bounce/rejection"
        if info["is_weekend"] and abs(score) < 0.65:
            return "WAIT_SESSION", "Weekend thin liquidity — prefer limit/smaller size"
        return "ENTER_NOW", f"{info['session']} aligned"

    # HOLD rows: show whether to watch for reversal/exit
    if rsi >= 75:
        return "WATCH_SELL_EXHAUSTION", f"High RSI ({rsi}) — watch for pullback/profit-taking"
    if rsi <= 25:
        return "WATCH_BUY_BOUNCE", f"Low RSI ({rsi}) — watch for mean-reversion bounce"
    return "WAIT", f"No edge ({info['session']})"


def program_start_recommendation(now_utc: datetime | None = None) -> str:
    info = session_info(now_utc)
    if info["is_weekend"]:
        return (
            f"Now is {info['local_str']} (Weekend). Best start: Monday **18:30–22:30 LK** "
            f"(13:00–17:00 UTC EU–US overlap) for full liquidity; if scanning now, use `4h` bias."
        )
    if info["quality"] == "PRIME":
        return f"Now is {info['local_str']} — **ideal time to run** ({info['session']})."
    return (
        f"Now is {info['local_str']} ({info['session']}). Good for range/watchlist prep; "
        f"peak breakout window is **18:30–22:30 LK** (13:00–17:00 UTC)."
    )
