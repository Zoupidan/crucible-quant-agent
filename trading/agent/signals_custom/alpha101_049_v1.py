def signal(closes, highs, lows, volumes, p):
    w = int(p['lookback'])
    thr = float(p['threshold'])
    n = len(closes)
    out = [0] * n
    half = w // 2
    for i in range(w, n):
        c_0 = closes[i]
        c_10 = closes[i - half]
        c_20 = closes[i - w]
        a = (c_20 - c_10) / half - (c_10 - c_0) / half
        curv = a / c_0 if c_0 else 0.0
        d_close = (c_0 - closes[i-1]) / closes[i-1] if closes[i-1] else 0.0
        if curv < -thr:
            out[i] = 1 if d_close > 0 else -1
        else:
            if d_close > thr:
                out[i] = -1
            elif d_close < -thr:
                out[i] = 1
    return out
