def signal(closes, highs, lows, volumes, p):
    thr = float(p['threshold'])
    n = len(closes)
    out = [0] * n
    for i in range(n):
        geo = math.sqrt(max(0.0, highs[i] * lows[i]))
        typ = (highs[i] + lows[i] + closes[i]) / 3.0
        diff = (geo - typ) / closes[i] if closes[i] else 0.0
        if diff > thr:
            out[i] = 1
        elif diff < -thr:
            out[i] = -1
    return out
