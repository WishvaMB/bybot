import os
import ccxt

import config


def make_exchange():
    """Create a ccxt exchange client configured for perpetual swaps (default: okx)."""
    config.load_runtime_config()
    exchange_id = (os.environ.get("EXCHANGE_ID") or "okx").strip().lower()

    if not hasattr(ccxt, exchange_id):
        raise ValueError(f"Unsupported EXCHANGE_ID: {exchange_id}")

    exchange_cls = getattr(ccxt, exchange_id)
    params = {
        "enableRateLimit": True,
        "options": {
            "defaultType": "swap",
        },
    }
    return exchange_cls(params)


def _quote_volume_usdt(ticker: dict, ex) -> float:
    qv = ticker.get("quoteVolume")
    if isinstance(qv, (int, float)) and qv > 0:
        return float(qv)

    info = ticker.get("info") or {}
    for key in ("volCcy24h", "turnover24h", "quoteVolume"):
        val = info.get(key)
        if val is not None:
            try:
                fval = float(val)
                if fval > 0:
                    return fval
            except (TypeError, ValueError):
                pass

    base_vol = ticker.get("baseVolume")
    last = ticker.get("last")
    if isinstance(base_vol, (int, float)) and isinstance(last, (int, float)):
        return float(base_vol) * float(last)

    return 0.0


def get_momentum_symbols(ex) -> list[str]:
    """Return top USDT perpetual swap symbols filtered by config.MIN_QUOTE_VOL_USDT and config.TOP_COINS."""
    cfg = config.load_runtime_config()
    top_n = cfg["TOP_COINS"]
    min_vol = cfg["MIN_QUOTE_VOL_USDT"]

    markets = ex.load_markets()
    tickers = ex.fetch_tickers()

    candidates: list[tuple[float, str]] = []
    for symbol, market in markets.items():
        if not market.get("active", True):
            continue
        if not market.get("swap"):
            continue
        if market.get("linear") is False:
            continue
        if market.get("quote") != "USDT":
            continue

        ticker = tickers.get(symbol)
        if not ticker:
            continue

        vol_usdt = _quote_volume_usdt(ticker, ex)
        if vol_usdt < min_vol:
            continue

        pct = ticker.get("percentage")
        rank_metric = abs(float(pct)) if isinstance(pct, (int, float)) else vol_usdt
        candidates.append((rank_metric, symbol))

    candidates.sort(key=lambda item: item[0], reverse=True)
    return [symbol for _, symbol in candidates[:top_n]]
