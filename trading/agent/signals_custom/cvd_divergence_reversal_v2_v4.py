def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); thr = float(p['thr']); out = [0]*len(closes)
    for i in range(lb, len(closes)):
        hj = i-lb; hv = highs[i-lb]; lj = i-lb; lv = lows[i-lb]
        for j in range(i-lb+1, i+1):
            if highs[j] > hv: hv = highs[j]; hj = j
            if lows[j] < lv: lv = lows[j]; lj = j
        if closes[i] >= hv*0.999 and cvd_norm[i] < cvd_norm[hj] - thr:
            out[i] = -1
        elif closes[i] <= lv*1.001 and cvd_norm[i] > cvd_norm[lj] + thr:
            out[i] = 1
    return out