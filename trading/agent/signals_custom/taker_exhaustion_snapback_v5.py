def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); out = [0]*len(closes)
    for i in range(lb, len(closes)):
        td = sum(taker_delta[i-lb:i+1])
        if td < 0 and taker_delta[i] > 0 and closes[i] < closes[i-lb]: out[i] = 1
        elif td > 0 and taker_delta[i] < 0 and closes[i] > closes[i-lb]: out[i] = -1
    return out