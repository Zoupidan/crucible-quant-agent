def signal(closes, highs, lows, volumes, p):
    d = int(p['lookback'])
    thr = float(p['threshold'])
    n = len(closes)
    out = [0] * n
    opens = [closes[0]] + closes[:-1]
    for i in range(d - 1, n):
        w = closes[i-d+1:i+1]
        cc = closes[i]
        rk = sum(1 for x in w if x <= cc) / d - 0.5
        push = (closes[i] - opens[i]) / opens[i] if opens[i] else 0.0
        alpha = -1.0 * rk * push
        if alpha > thr:
            out[i] = 1
        elif alpha < -thr:
            out[i] = -1
    return out
