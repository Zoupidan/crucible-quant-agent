def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); ct = float(p['cvd_thr']); tt = float(p['taker_thr'])
    out = [0]*len(closes)
    for i in range(lb, len(closes)):
        hh = max(closes[i-lb:i]); ll = min(closes[i-lb:i])
        if closes[i] > hh and taker_delta[i] > tt and cvd_norm[i] > ct: out[i] = 1
        elif closes[i] < ll and taker_delta[i] < -tt and cvd_norm[i] < -ct: out[i] = -1
    return out