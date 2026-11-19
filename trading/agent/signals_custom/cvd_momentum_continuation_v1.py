def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); kt = int(p['k']); ct = float(p['cvd_thr'])
    out = [0]*len(closes)
    for i in range(lb+kt, len(closes)):
        hh = max(closes[i-lb:i]); rise = sum(1 for j in range(i-kt, i) if cvd_norm[j] > cvd_norm[j-1])
        if closes[i] > hh and rise >= kt-1 and cvd_norm[i] > ct: out[i] = 1
        else:
            ll = min(closes[i-lb:i]); fall = sum(1 for j in range(i-kt, i) if cvd_norm[j] < cvd_norm[j-1])
            if closes[i] < ll and fall >= kt-1 and cvd_norm[i] < -ct: out[i] = -1
    return out