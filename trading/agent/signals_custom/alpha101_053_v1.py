def signal(closes, highs, lows, volumes, p):
    d = int(p['lookback'])
    thr = float(p['threshold'])
    n = len(closes)
    out = [0] * n
    clv = [0.0] * n
    for i in range(n):
        rng = highs[i] - lows[i]
        clv[i] = (2.0 * closes[i] - highs[i] - lows[i]) / (rng + 1e-8) if rng > 0 else 0.0
    for i in range(d, n):
        d_clv = clv[i] - clv[i-d]
        alpha = -1.0 * d_clv
        if alpha > thr:
            out[i] = 1
        elif alpha < -thr:
            out[i] = -1
    return out
