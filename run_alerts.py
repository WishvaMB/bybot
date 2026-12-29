import hashlib
import json
import os
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
import requests

import config
from engine import append_csv, evaluate_symbol
from exchange_client import get_momentum_symbols, make_exchange

STATE_FILE = ".last_alert_state.json"
LK_TZ = ZoneInfo("Asia/Colombo")


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _load_state() -> dict:
    if not os.path.exists(STATE_FILE):
        return {}
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _save_state(state: dict) -> None:
    try:
        with open(STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2, sort_keys=True)
    except Exception as exc:
        print(f"Warning: failed to save {STATE_FILE}: {exc}")


def _signal_fingerprint(row: dict) -> str:
    payload = "|".join(
        str(row.get(k, ""))
        for k in ("symbol", "side", "regime", "timing", "sl", "tp")
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def send_telegram(text: str, parse_mode: str | None = "Markdown") -> bool:
    token = (os.environ.get("TELEGRAM_BOT_TOKEN") or "").strip()
    chat_id = (os.environ.get("TELEGRAM_CHAT_ID") or "").strip()
    if not token or not chat_id:
        print("Missing TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID; skipping Telegram post.")
        return False

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    chunks = [text[i : i + 3900] for i in range(0, len(text), 3900)] or [text]

    for chunk in chunks:
        payload = {
            "chat_id": chat_id,
            "text": chunk,
            "disable_web_page_preview": True,
        }
        if parse_mode:
            payload["parse_mode"] = parse_mode

        try:
            resp = requests.post(url, json=payload, timeout=20)
            if resp.status_code == 400 and parse_mode:
                payload.pop("parse_mode", None)
                resp = requests.post(url, json=payload, timeout=20)
            resp.raise_for_status()
        except Exception as exc:
            print(f"Telegram send failed: {exc}")
            return False

    return True


def _format_signal_card(row: dict, exchange_id: str) -> str:
    side = row.get("side", "HOLD")
    icon = "🟢" if side == "LONG" else "🔴" if side == "SHORT" else "⚪"
    note = f"\n_{row['timing_note']}_" if row.get("timing_note") else ""
    return (
        f"{icon} *{row['symbol']}* — *{side}* ({exchange_id.upper()})\n"
        f"Score: `{row.get('score', 'N/A')}` | Agree: `{row.get('agree', '')}` | RSI: `{row.get('rsi', 'N/A')}`\n"
        f"Regime: `{row.get('regime', 'N/A')}` (ADX `{row.get('adx', '-')}`) | Timing: `{row.get('timing', 'LK')}`\n"
        f"Entry: `{row.get('price', 'N/A')}` | SL: `{row.get('sl', '-')}` | TP: `{row.get('tp', '-')}`\n"
        f"LK Time: `{row.get('utc', '')}`{note}"
    )


def main() -> None:
    active_cfg = config.load_runtime_config()
    print(f"Active config: {active_cfg}")

    exchange_id = (os.environ.get("EXCHANGE_ID") or "okx").strip().lower()
    dedupe_enabled = _env_bool("DEDUPE_ALERTS", default=True)
    heartbeat_on_empty = _env_bool("HEARTBEAT_ON_EMPTY", default=False)
    save_csv = _env_bool("SAVE_CSV_LOG", default=False)

    ex = make_exchange()
    symbols = get_momentum_symbols(ex)
    print(
        f"Exchange: {exchange_id} | TF: {config.PRIMARY_TF} | "
        f"Top: {config.TOP_COINS} | MinVol: {config.MIN_QUOTE_VOL_USDT} | "
        f"MinScore: {config.MIN_ABS_SCORE} | MinAgree: {config.MIN_AGREE_METHODS} | "
        f"Candidates: {len(symbols)}"
    )

    rows: list[dict] = []
    for sym in symbols:
        rec = evaluate_symbol(ex, sym)
        if not rec:
            continue
        if rec.get("side") in ("LONG", "SHORT"):
            rows.append(rec)

    if save_csv and rows:
        append_csv(rows)

    prev_state = _load_state()
    new_state: dict[str, str] = {}
    to_post: list[dict] = []

    for row in rows:
        sym = str(row["symbol"])
        fp = _signal_fingerprint(row)
        new_state[sym] = fp
        if not dedupe_enabled or prev_state.get(sym) != fp:
            to_post.append(row)

    now_lk = datetime.now(timezone.utc).astimezone(LK_TZ).strftime("%Y-%m-%d %H:%M +05:30")

    if to_post:
        header = f"📡 *Hourly Scanner ({exchange_id.upper()})* — {now_lk}\n"
        body = "\n\n".join(_format_signal_card(r, exchange_id) for r in to_post[:10])
        extra = f"\n\n_+{len(to_post) - 10} more signal(s) omitted._" if len(to_post) > 10 else ""
        posted = send_telegram(header + body + extra)
        print(
            f"Posted {len(to_post)} signal(s) to Telegram channel."
            if posted
            else "Failed to post signals to Telegram channel."
        )
    elif rows and dedupe_enabled:
        msg = f"Signals unchanged since last alert; skipped channel post ({len(rows)} active)."
        print(msg)
        if heartbeat_on_empty:
            send_telegram(f"Hourly scan ({exchange_id.upper()}) @ {now_lk}: {len(rows)} active signal(s), unchanged.")
    else:
        print("No LONG/SHORT signals on this run.")
        if heartbeat_on_empty:
            send_telegram(f"Hourly scan ({exchange_id.upper()}) @ {now_lk}: no LONG/SHORT signals.")

    if dedupe_enabled:
        _save_state(new_state)


if __name__ == "__main__":
    main()
