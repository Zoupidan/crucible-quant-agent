def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    L = int(p['lookback']); k = int(p['ktaker']); thr = float(p['cvd_thr'])
    out = [0]*len(closes)
    for i in range(L, len(closes)):
        win = closes[i-L+1:i+1]
        td = sum(taker_delta[max(0,i-k+1):i+1])
        if closes[i] == max(win) and td < 0 and cvd_norm[i] < -thr: out[i] = -1
        if lows[i] == min(lows[i-L+1:i+1]) and td > 0 and cvd_norm[i] > thr: out[i] = 1
    return out