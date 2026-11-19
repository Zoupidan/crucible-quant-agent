def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); out = [0]*len(closes)
    for i in range(lb, len(closes)):
        td = taker_delta[i-lb:i+1]
        if sum(td) > 0 and highs[i] >= max(highs[i-lb:i]) and closes[i] < closes[i-1]: out[i] = -1
        elif sum(td) < 0 and lows[i] <= min(lows[i-lb:i]) and closes[i] > closes[i-1]: out[i] = 1
    return out