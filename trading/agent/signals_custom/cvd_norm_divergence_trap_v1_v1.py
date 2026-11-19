def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); div_thresh = float(p['div_thresh']); slope_lb = int(p['slope_lb'])
    n = len(closes); out = [0] * n
    for i in range(lb + slope_lb, n):
        price_high = max(highs[i-lb:i+1]); price_low = min(lows[i-lb:i+1])
        cvd_high = max(cvd_norm[i-lb:i+1]); cvd_low = min(cvd_norm[i-lb:i+1])
        price_slope = (closes[i] - closes[i-slope_lb]) / slope_lb
        cvd_slope = (cvd_norm[i] - cvd_norm[i-slope_lb]) / slope_lb
        if price_slope > 0 and cvd_slope < -div_thresh and highs[i] >= price_high * 0.999:
            out[i] = -1
        elif price_slope < 0 and cvd_slope > div_thresh and lows[i] <= price_low * 1.001:
            out[i] = 1
    return out