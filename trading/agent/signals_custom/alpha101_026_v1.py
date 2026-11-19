def signal(closes, highs, lows, volumes, p):
    d1 = int(p['lookback'])
    d2 = int(p['max_win'])
    thr = float(p['threshold'])
    n = len(closes)
    out = [0] * n
    rv = [0.0] * n
    rh = [0.0] * n
    for i in range(d1 - 1, n):
        wv = volumes[i-d1+1:i+1]
        wh = highs[i-d1+1:i+1]
        cv = volumes[i]
        ch = highs[i]
        rv[i] = sum(1 for x in wv if x <= cv) / d1
        rh[i] = sum(1 for x in wh if x <= ch) / d1
    corrs = [0.0] * n
    for i in range(2 * d1 - 1, n):
        xv = rv[i-d1+1:i+1]
        yh = rh[i-d1+1:i+1]
        mx = sum(xv) / d1
        my = sum(yh) / d1
        cov = sum((xv[k] - mx) * (yh[k] - my) for k in range(d1))
        vx = sum((xv[k] - mx) ** 2 for k in range(d1))
        vy = sum((yh[k] - my) ** 2 for k in range(d1))
        denom = math.sqrt(vx * vy)
        corrs[i] = cov / denom if denom > 1e-8 else 0.0
    for i in range(2 * d1 + d2 - 1, n):
        w_corr = corrs[i-d2+1:i+1]
        max_c = max(w_corr)
        alpha = -1.0 * max_c
        if alpha > thr:
            out[i] = 1
        elif alpha < -thr:
            out[i] = -1
    return out
