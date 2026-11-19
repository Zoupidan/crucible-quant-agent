def signal(closes, highs, lows, volumes, p):
    if not closes:
        return []
    w = int(p['lookback'])
    thr = float(p['threshold'])
    n = len(closes)
    out = [0] * n
    opens = [closes[0]] + closes[:-1]
    diffs = [0.0] * n
    for i in range(n):
        diffs[i] = (opens[i] - closes[i]) / (closes[i] + 1e-8)
    for i in range(w - 1, n):
        wd = diffs[i-w+1:i+1]
        cd = diffs[i]
        if max(wd) - min(wd) < 1e-12:
            rk = 0.0
        else:
            rk = sum(1 for x in wd if x <= cd) / w - 0.5
        if rk > thr:
            out[i] = 1
        elif rk < -thr:
            out[i] = -1
    return out
