import pandas as pd
import streamlit as st

import config
from engine import append_csv, evaluate_symbol
from exchange_client import get_momentum_symbols, make_exchange
from methods.timing import program_start_recommendation, session_info

st.set_page_config(page_title="Binance Futures Scanner", layout="wide")
st.title("Binance USDT-M Futures Scanner")

# Session & program start-time advisor
t_info = session_info()
st.info(program_start_recommendation())
m1, m2, m3, m4 = st.columns(4)
m1.metric("Local Time", t_info["local_str"].split(" ")[1] + " LK")
m2.metric("Session", t_info["session"])
m3.metric("Liquidity", t_info["quality"])
m4.metric("Next Funding", f"{t_info['mins_to_funding']} min")

# Sidebar controls
st.sidebar.header("Scanner Settings")
tf_options = ["15m", "1h", "4h", "1d"]
default_tf_idx = tf_options.index(config.PRIMARY_TF) if config.PRIMARY_TF in tf_options else 2
config.PRIMARY_TF = st.sidebar.selectbox("Primary Timeframe", tf_options, index=default_tf_idx)
config.TOP_COINS = st.sidebar.slider("Top Momentum Coins", 3, 20, config.TOP_COINS)
config.MIN_QUOTE_VOL_USDT = st.sidebar.number_input(
    "Min 24h Volume (USDT)",
    value=int(config.MIN_QUOTE_VOL_USDT),
    step=10_000_000,
)
config.MIN_ABS_SCORE = st.sidebar.slider(
    "Min Signal Score", 0.25, 0.90, float(config.MIN_ABS_SCORE), 0.02
)
config.MIN_AGREE_METHODS = st.sidebar.slider(
    "Min Agreeing Methods (of 11)", 2, 11, int(config.MIN_AGREE_METHODS)
)
config.ADX_RANGE_THRESHOLD = st.sidebar.slider(
    "ADX Range/Trend Cutoff", 15.0, 35.0, float(config.ADX_RANGE_THRESHOLD), 1.0
)

extra_default = ", ".join(config.EXTRA_WATCHLIST)
extra_raw = st.sidebar.text_input("Extra Watchlist (comma-separated)", extra_default)
config.EXTRA_WATCHLIST = [s.strip() for s in extra_raw.split(",") if s.strip()]


def color_side(val: str) -> str:
    if val == "LONG":
        return "background-color: #14532d; color: white; font-weight: bold;"
    if val == "SHORT":
        return "background-color: #7f1d1d; color: white; font-weight: bold;"
    return "color: gray;"


def color_timing(val: str) -> str:
    if val == "ENTER_NOW":
        return "background-color: #1e3a8a; color: white; font-weight: bold;"
    if val in ("AVOID_FUNDING", "WAIT_PULLBACK"):
        return "background-color: #78350f; color: white; font-weight: bold;"
    return ""


if st.button("Scan Market Now", type="primary"):
    with st.spinner("Scanning Binance USDⓈ-M Futures..."):
        ex = make_exchange()
        symbols = get_momentum_symbols(ex)
        rows = []
        for sym in symbols:
            rec = evaluate_symbol(ex, sym)
            if rec:
                rows.append(rec)

        if rows:
            df = pd.DataFrame(rows)
            append_csv(rows)

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Coins Scanned", len(df))
            c2.metric("LONG Signals", int((df["side"] == "LONG").sum()))
            c3.metric("SHORT Signals", int((df["side"] == "SHORT").sum()))
            c4.metric("Enter Now", int((df["timing"] == "ENTER_NOW").sum()))

            st.subheader("Live Scan Results")
            styled = (
                df.style.map(color_side, subset=["side"])
                .map(color_timing, subset=["timing"])
            )
            st.dataframe(styled, use_container_width=True, hide_index=True)
        else:
            st.warning("No qualifying futures setups found right now.")

st.divider()
st.subheader("Signal History Log")
try:
    hist = pd.read_csv(config.LOG_FILE)
    st.dataframe(hist.tail(50).iloc[::-1], use_container_width=True, hide_index=True)
except FileNotFoundError:
    st.info("No history yet — click 'Scan Market Now' to create your first log.")
