def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    trend_len = int(p['trend_len']); pullback_len = int(p['pullback_len']); cvd_dip = float(p['cvd_dip'])
    n = len(closes); out = [0]*n
    for i in range(trend_len + pullback_len, n):
        # Trend direction via CVD norm slope
        cvd_slope = cvd_norm[i-pullback_len] - cvd_norm[i-trend_len-pullback_len]
        trend_up = cvd_slope > 0.15; trend_down = cvd_slope < -0.15
        if not trend_up and not trend_down: continue
        # Pullback detection: CVD norm dips counter-trend
        cvd_now = cvd_norm[i]; cvd_peak = max(cvd_norm[i-pullback_len:i]) if trend_up else min(cvd_norm[i-pullback_len:i])
        cvd_pulled = (cvd_peak - cvd_now) > cvd_dip if trend_up else (cvd_now - cvd_peak) > cvd_dip
        # Price pullback
        px_peak = max(highs[i-pullback_len:i]) if trend_up else min(lows[i-pullback_len:i])
        px_pulled = (px_peak - closes[i])/px_peak > 0.005 if trend_up else (closes[i] - px_peak)/px_peak > 0.005
        # Taker delta reversal confirmation
        td_rev = taker_delta[i] > 0 if trend_up else taker_delta[i] < 0
        if trend_up and cvd_pulled and px_pulled and td_rev:
            out[i] = 1
        elif trend_down and cvd_pulled and px_pulled and td_rev:
            out[i] = -1
    return out