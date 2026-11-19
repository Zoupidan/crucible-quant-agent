def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lookback = int(p['lookback']); funding_thresh = float(p['funding_threshold']); cvd_div = float(p['cvd_divergence']); out = [0] * len(closes)
    for i in range(lookback, len(closes)):
        funding_proxy = (closes[i] - closes[i-1]) / closes[i-1] * 100
        price_nh = closes[i] > max(closes[i-lookback:i])
        price_nl = closes[i] < min(closes[i-lookback:i])
        cvd_nh = cvd_norm[i] < cvd_norm[i-1] - cvd_div
        cvd_nl = cvd_norm[i] > cvd_norm[i-1] + cvd_div
        funding_extreme_long = funding_proxy > funding_thresh
        funding_extreme_short = funding_proxy < -funding_thresh
        if price_nh and cvd_nh and funding_extreme_long: out[i] = -1
        elif price_nl and cvd_nl and funding_extreme_short: out[i] = 1
    return out