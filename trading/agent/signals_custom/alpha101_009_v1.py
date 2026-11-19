def signal(closes, highs, lows, volumes, p):
    w = int(p['lookback'])
    thr = float(p['threshold'])
    n = len(closes)
    out = [0] * n
    for i in range(w, n):
        deltas = [closes[k] - closes[k-1] for k in range(i-w+1, i+1)]
        d_last = deltas[-1]
        pct = d_last / closes[i-1] if closes[i-1] else 0.0
        min_d = min(deltas)
        max_d = max(deltas)
        if min_d > 0 and pct > thr:
            out[i] = 1
        elif max_d < 0 and pct < -thr:
            out[i] = -1
        else:
            if pct > thr:
                out[i] = -1
            elif pct < -thr:
                out[i] = 1
    return out
