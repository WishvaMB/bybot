import hashlib
import json
import os
from pathlib import Path
import requests

import config
from engine import evaluate_symbol
from exchange_client import get_momentum_symbols, make_exchange

STATE_FILE = Path(".last_alert_state.json")


def _escape_html(text: str) -> str:
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def _split_chunks(lines: list[str], limit: int = 3800) -> list[str]:
    chunks, current = [], ""
    for line in lines:
        candidate = f"{current}\n{line}" if current else line
        if len(candidate) > limit:
            if current:
                chunks.append(current)
            current = line[:limit]
        else:
            current = candidate
    if current:
        chunks.append(current)
    return chunks


def send_channel_message(text: str) -> None:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    channel_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not channel_id:
        raise RuntimeError("Missing TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID")

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    for chunk in _split_chunks(text.splitlines()):
        resp = requests.post(
            url,
            json={
                "chat_id": channel_id,
                "text": chunk,
                "parse_mode": "HTML",
                "disable_web_page_preview": True,
            },
            timeout=20,
        )
        if not resp.ok:
            raise RuntimeError(f"Telegram API error {resp.status_code}: {resp.text}")


def _load_state() -> dict:
    if not STATE_FILE.exists():
        return {}
    try:
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _save_state(state: dict) -> None:
    STATE_FILE.write_text(json.dumps(state), encoding="utf-8")


def main() -> None:
    ex = make_exchange()
    symbols = get_momentum_symbols(ex)
    alerts = []
    for sym in symbols:
        rec = evaluate_symbol(ex, sym)
        if rec and rec.get("side") in ("LONG", "SHORT"):
            alerts.append(rec)

    if not alerts:
        print("No LONG/SHORT signals on this run.")
        return

    dedupe = os.environ.get("DEDUPE_ALERTS", "true").lower() in ("1", "true", "yes")
    state = _load_state()
    fresh_alerts = []

    for r in alerts:
        sig_key = f"{r['symbol']}:{r['side']}:{r.get('timing', '')}"
        digest = hashlib.sha256(sig_key.encode()).hexdigest()[:12]
        if dedupe and state.get(r["symbol"]) == digest:
            continue
        state[r["symbol"]] = digest
        fresh_alerts.append(r)

    if not fresh_alerts:
        print("Signals unchanged since last alert; skipped channel post.")
        return

    lines = [
        f"<b>Binance USDT-M Futures ({_escape_html(config.PRIMARY_TF)})</b>",
        f"UTC: {_escape_html(fresh_alerts[0]['utc'])}",
        "",
    ]
    for r in fresh_alerts:
        emoji = "🟢" if r["side"] == "LONG" else "🔴"
        lines.append(
            f"{emoji} <b>{_escape_html(r['symbol'])}</b> — <b>{_escape_html(r['side'])}</b> "
            f"({_escape_html(r.get('regime', ''))}, ADX {r.get('adx', '-')})\n"
            f"Score: <code>{r['score']}</code> ({r.get('agree', '')}) | RSI: <code>{r.get('rsi', '')}</code>\n"
            f"Entry: <code>{r['price']}</code> | SL: <code>{r['sl']}</code> | TP: <code>{r['tp']}</code>\n"
            f"Timing: <b>{_escape_html(r.get('timing', ''))}</b> — {_escape_html(r.get('timing_note', ''))}"
        )
        lines.append("")

    send_channel_message("\n".join(lines).strip())
    _save_state(state)
    print(f"Posted {len(fresh_alerts)} signal(s) to Telegram channel.")


if __name__ == "__main__":
    main()
