def signal(closes, highs, lows, volumes, p):
    lb = int(p['lookback']); wr = float(p['wick_ratio']); vm = float(p['vol_mult']); out = [0]*len(closes)
    for i in range(lb, len(closes)):
        body = highs[i] - lows[i]
        if body <= 0: continue
        dn = min(closes[i], closes[i-1]) - lows[i]
        up = highs[i] - max(closes[i], closes[i-1])
        avgv = sum(volumes[i-lb:i])/lb
        if volumes[i] > avgv*vm and dn > body*wr and closes[i] > closes[i-lb]:
            out[i] = 1
        elif volumes[i] > avgv*vm and up > body*wr and closes[i] < closes[i-lb]:
            out[i] = -1
    return out