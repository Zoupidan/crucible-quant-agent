def signal(closes, highs, lows, volumes, p):
    d = int(p['lookback'])
    rw = int(p['rank_win'])
    thr = float(p['threshold'])
    n = len(closes)
    out = [0] * n
    opens = [closes[0]] + closes[:-1]
    rets = [0.0] * n
    for i in range(1, n):
        rets[i] = (closes[i] - closes[i-1]) / closes[i-1] if closes[i-1] else 0.0
    d_rets = [0.0] * n
    for i in range(3, n):
        d_rets[i] = rets[i] - rets[i-3]
    for i in range(rw + d + 3, n):
        wd = d_rets[i-rw+1:i+1]
        cur_d = d_rets[i]
        rk = sum(1 for x in wd if x <= cur_d) / rw - 0.5
        xo = opens[i-d+1:i+1]
        yv = volumes[i-d+1:i+1]
        mx = sum(xo) / d
        my = sum(yv) / d
        cov = sum((xo[k] - mx) * (yv[k] - my) for k in range(d))
        vx = sum((xo[k] - mx) ** 2 for k in range(d))
        vy = sum((yv[k] - my) ** 2 for k in range(d))
        denom = math.sqrt(vx * vy)
        corr = cov / denom if denom > 1e-8 else 0.0
        alpha = -1.0 * rk * corr
        if alpha > thr:
            out[i] = 1
        elif alpha < -thr:
            out[i] = -1
    return out
