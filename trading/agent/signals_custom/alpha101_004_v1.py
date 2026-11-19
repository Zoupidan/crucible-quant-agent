def signal(closes, highs, lows, volumes, p):
    if not closes:
        return []
    d = int(p['lookback'])
    thr = float(p['threshold'])
    n = len(closes)
    out = [0] * n
    for i in range(d - 1, n):
        w = lows[i-d+1:i+1]
        cl = lows[i]
        if max(w) - min(w) < 1e-12:
            alpha = 0.0
        else:
            rk = sum(1 for x in w if x <= cl) / d
            alpha = -1.0 * (rk - 0.5)
        if alpha > thr:
            out[i] = 1
        elif alpha < -thr:
            out[i] = -1
    return out
