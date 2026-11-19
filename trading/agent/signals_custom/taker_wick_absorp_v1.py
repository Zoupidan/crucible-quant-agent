def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); wr = float(p['wick_ratio']); tt = float(p['taker_thr']); out = [0]*len(closes)
    for i in range(lb, len(closes)):
        rng = highs[i]-lows[i]
        if rng <= 0: continue
        dn = min(closes[i],closes[i-1])-lows[i]
        up = highs[i]-max(closes[i],closes[i-1])
        tr = taker_delta[i]/volumes[i] if volumes[i] > 0 else 0
        if dn > rng*wr and tr < -tt and closes[i] > closes[i-lb]: out[i] = 1
        elif up > rng*wr and tr > tt and closes[i] < closes[i-lb]: out[i] = -1
    return out