def signal(closes, highs, lows, volumes, p):
    vw = int(p['vol_win'])
    rw = int(p['range_win'])
    thr = float(p['threshold'])
    n = len(closes)
    out = [0] * n
    opens = [closes[0]] + closes[:-1]
    rets = [0.0] * n
    for i in range(1, n):
        rets[i] = (closes[i] - closes[i-1]) / closes[i-1] if closes[i-1] else 0.0
    rng = [closes[i] + highs[i] - lows[i] for i in range(n)]
    max_w = max(vw, rw)
    for i in range(max_w - 1, n):
        wv = volumes[i-vw+1:i+1]
        wr = rng[i-rw+1:i+1]
        wret = rets[i-vw+1:i+1]
        rk_v = sum(1 for x in wv if x <= volumes[i]) / vw
        rk_r = sum(1 for x in wr if x <= rng[i]) / rw
        rk_ret = sum(1 for x in wret if x <= rets[i]) / vw
        alpha = rk_v * (1.0 - rk_r) * (1.0 - rk_ret)
        if alpha > thr:
            out[i] = 1 if closes[i] >= opens[i] else -1
    return out
