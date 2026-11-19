def signal(closes, highs, lows, volumes, p):
    thr = float(p['threshold'])
    n = len(closes)
    out = [0] * n
    for i in range(1, n):
        d_vol = volumes[i] - volumes[i-1]
        d_close = (closes[i] - closes[i-1]) / closes[i-1] if closes[i-1] else 0.0
        s_vol = 1 if d_vol > 0 else (-1 if d_vol < 0 else 0)
        alpha = s_vol * (-1.0 * d_close)
        if alpha > thr:
            out[i] = 1
        elif alpha < -thr:
            out[i] = -1
    return out
