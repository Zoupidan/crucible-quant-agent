def signal(closes, highs, lows, volumes, p):
    d = int(p['lookback'])
    rw = int(p['rank_win'])
    thr = float(p['threshold'])
    n = len(closes)
    out = [0] * n
    opens = [closes[0]] + closes[:-1]
    r_open = [0.0] * n
    r_vol = [0.0] * n
    for i in range(rw - 1, n):
        wo = opens[i-rw+1:i+1]
        wv = volumes[i-rw+1:i+1]
        co = opens[i]
        cv = volumes[i]
        r_open[i] = sum(1 for x in wo if x <= co) / rw
        r_vol[i] = sum(1 for x in wv if x <= cv) / rw
    for i in range(rw + d - 1, n):
        xo = r_open[i-d+1:i+1]
        yv = r_vol[i-d+1:i+1]
        mx = sum(xo) / d
        my = sum(yv) / d
        cov = sum((xo[k] - mx) * (yv[k] - my) for k in range(d))
        vx = sum((xo[k] - mx) ** 2 for k in range(d))
        vy = sum((yv[k] - my) ** 2 for k in range(d))
        denom = math.sqrt(vx * vy)
        corr = cov / (denom + 1e-9) if denom > 1e-9 else 0.0
        alpha = -1.0 * corr
        if alpha > thr:
            out[i] = 1
        elif alpha < -thr:
            out[i] = -1
    return out
