def signal(closes, highs, lows, volumes, p):
    d = int(p['lookback'])
    thr = float(p['threshold'])
    n = len(closes)
    out = [0] * n
    opens = [closes[0]] + closes[:-1]
    for i in range(d - 1, n):
        xo = opens[i-d+1:i+1]
        yv = volumes[i-d+1:i+1]
        mx = sum(xo) / d
        my = sum(yv) / d
        cov = sum((xo[k] - mx) * (yv[k] - my) for k in range(d))
        vx = sum((xo[k] - mx) ** 2 for k in range(d))
        vy = sum((yv[k] - my) ** 2 for k in range(d))
        denom = math.sqrt(vx * vy)
        corr = cov / denom if denom > 1e-8 else 0.0
        alpha = -1.0 * corr
        if alpha > thr:
            out[i] = 1
        elif alpha < -thr:
            out[i] = -1
    return out
