def signal(closes, highs, lows, volumes, p):
    if not closes:
        return []
    lb = int(p['lookback'])
    sw = int(p['std_win'])
    thr = float(p['threshold'])
    n = len(closes)
    out = [0] * n
    rets = [0.0] * n
    for i in range(1, n):
        rets[i] = (closes[i] / closes[i-1] - 1.0) if closes[i-1] else 0.0
    vals = [0.0] * n
    for i in range(sw, n):
        w_r = rets[i-sw+1:i+1]
        m = sum(w_r) / sw
        var = sum((x - m) ** 2 for x in w_r) / sw
        sd = math.sqrt(var) if var > 0 else 0.0
        v = sd if rets[i] < 0 else closes[i]
        vals[i] = v * v
    for i in range(sw + lb, n):
        w_v = vals[i-lb+1:i+1]
        if max(w_v) - min(w_v) < 1e-12:
            score = 0.0
        else:
            max_idx = 0
            max_val = w_v[0]
            for k in range(1, lb):
                if w_v[k] > max_val:
                    max_val = w_v[k]
                    max_idx = k
            score = (max_idx / (lb - 1.0) if lb > 1 else 0.0) - 0.5
        if score > thr:
            out[i] = 1
        elif score < -thr:
            out[i] = -1
    return out
