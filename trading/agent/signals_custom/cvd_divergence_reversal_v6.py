def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); dt2 = float(p['div_thr']); out = [0]*len(closes)
    for i in range(lb, len(closes)):
        c_lo = min(closes[i-lb:i]); c_hi = max(closes[i-lb:i])
        cv_lo = min(cvd_norm[i-lb:i]); cv_hi = max(cvd_norm[i-lb:i])
        if closes[i] >= c_hi and cvd_norm[i] < cv_lo - dt2 and taker_delta[i] < 0:
            out[i] = -1
        elif closes[i] <= c_lo and cvd_norm[i] > cv_hi + dt2 and taker_delta[i] > 0:
            out[i] = 1
    return out