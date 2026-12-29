def opening_range_vote(df: pd.DataFrame, or_bars: int = 4, vol_mult: float = 1.25) -> float:
    """Opening Range breakout with volume confirmation (expects UTC timestamp column/index if present)."""
    if len(df) < max(or_bars + 2, 22):
        return 0.0

    h, l, c, v = df["high"], df["low"], df["close"], df["volume"]
    avg_vol = float(v.iloc[-21:-1].mean() + 1e-9)
    vol_surge = float(v.iloc[-1]) >= avg_vol * vol_mult

    or_high = float(h.iloc[:or_bars].max())
    or_low = float(l.iloc[:or_bars].min())
    if "timestamp" in df.columns:
        ts = pd.to_datetime(df["timestamp"], unit="ms", utc=True, errors="coerce")
        if ts.notna().all():
            last_day = ts.iloc[-1].floor("D")
            day_df = df[ts.dt.floor("D") == last_day]
            if len(day_df) >= or_bars + 1:
                or_high = float(day_df["high"].iloc[:or_bars].max())
                or_low = float(day_df["low"].iloc[:or_bars].min())

    price = float(c.iloc[-1])
    if price > or_high and vol_surge:
        return 1.0
    if price < or_low and vol_surge:
        return -1.0
    return 0.0
