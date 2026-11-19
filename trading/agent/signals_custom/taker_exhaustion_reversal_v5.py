def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    n = int(p['lookback']); out = [0]*len(closes)
    for i in range(n, len(closes)):
        avg = sum(taker_delta[i-n:i])/n
        if lows[i] <= min(lows[i-n:i]) and taker_delta[i] > 0 and avg < 0:
            out[i] = 1
        elif highs[i] >= max(highs[i-n:i]) and taker_delta[i] < 0 and avg > 0:
            out[i] = -1
    return out