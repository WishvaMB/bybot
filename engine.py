from datetime import datetime, timezone


def normalize_signal(rec: dict | None, symbol: str) -> dict | None:
    if not rec:
        return None
    side = str(rec.get("side", "")).upper()
    if side not in ("LONG", "SHORT"):
        return None

    return {
        "symbol": rec.get("symbol") or symbol,
        "side": side,
        "score": rec.get("score", "N/A"),
        "agree": rec.get("agree", ""),
        "rsi": rec.get("rsi", "N/A"),
        "price": rec.get("price", "N/A"),
        "sl": rec.get("sl", "N/A"),
        "tp": rec.get("tp", "N/A"),
        "regime": rec.get("regime", "N/A"),
        "adx": rec.get("adx", "-"),
        "timing": rec.get("timing", "UTC"),
        "timing_note": rec.get("timing_note", ""),
        "utc": rec.get("utc") or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    }
