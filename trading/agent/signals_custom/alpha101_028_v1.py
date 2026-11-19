def signal(closes, highs, lows, volumes, p):
    vw = int(p['vol_win'])
    cw = int(p['corr_win'])
    thr = float(p['threshold'])
    n = len(closes)
    out = [0] * n
    adv = [0.0] * n
    for i in range(vw - 1, n):
        adv[i] = sum(volumes[i-vw+1:i+1]) / vw
    for i in range(vw + cw - 1, n):
        xa = adv[i-cw+1:i+1]
        yl = lows[i-cw+1:i+1]
        mx = sum(xa) / cw
        my = sum(yl) / cw
        cov = sum((xa[k] - mx) * (yl[k] - my) for k in range(cw))
        vx = sum((xa[k] - mx) ** 2 for k in range(cw))
        vy = sum((yl[k] - my) ** 2 for k in range(cw))
        denom = math.sqrt(vx * vy)
        corr = cov / denom if denom > 1e-8 else 0.0
        mid = (highs[i] + lows[i]) / 2.0
        disp = (mid - closes[i]) / closes[i] if closes[i] else 0.0
        alpha = corr + disp * 50.0
        if alpha > thr:
            out[i] = 1
        elif alpha < -thr:
            out[i] = -1
    return out
