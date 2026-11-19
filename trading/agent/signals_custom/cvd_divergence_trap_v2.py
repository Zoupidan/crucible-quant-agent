def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); cvd_th = float(p['cvd_threshold']); price_th = float(p['price_threshold'])
    out = [0] * len(closes)
    for i in range(lb, len(closes)):
        price_high = max(highs[i-lb:i+1]); price_low = min(lows[i-lb:i+1])
        cvd_high = max(cvd_norm[i-lb:i+1]); cvd_low = min(cvd_norm[i-lb:i+1])
        if highs[i] >= price_high * (1 - price_th) and cvd_norm[i] < cvd_high - cvd_th:
            out[i] = -1
        elif lows[i] <= price_low * (1 + price_th) and cvd_norm[i] > cvd_low + cvd_th:
            out[i] = 1
    return out