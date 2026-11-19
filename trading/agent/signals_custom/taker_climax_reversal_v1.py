def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    n = int(p['lookback']); z = float(p['zscore'])
    out = [0]*len(closes)
    for i in range(n, len(closes)):
        avg = sum(taker_delta[i-n:i])/n
        var = sum((taker_delta[j]-avg)**2 for j in range(i-n,i))/n
        sd = var**0.5
        if sd <= 0: continue
        td = taker_delta[i]
        if td > avg+z*sd and highs[i] <= max(highs[i-n:i-1]): out[i]=-1
        elif td < avg-z*sd and lows[i] >= min(lows[i-n:i-1]): out[i]=1
    return out