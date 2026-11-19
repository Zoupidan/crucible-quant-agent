def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    n = int(p['lookback']); em = float(p['expand_mult']); ct = float(p['cvd_thr'])
    out = [0]*len(closes)
    for i in range(n, len(closes)):
        avg_r = sum(highs[j]-lows[j] for j in range(i-n,i))/n
        rng = highs[i]-lows[i]
        if rng > avg_r*em:
            mid = (max(highs[i-n:i])+min(lows[i-n:i]))/2.0
            if closes[i] > mid and cvd_norm[i] > ct: out[i]=1
            elif closes[i] < mid and cvd_norm[i] < -ct: out[i]=-1
    return out