def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    n = int(p['bb']); cthr = float(p['cvd_thr']); q = int(p['sq_n']); out = [0]*len(closes)
    widths = [0.0]*len(closes)
    for i in range(n, len(closes)):
        m = sum(closes[i-n:i])/n
        var = sum((c-m)*(c-m) for c in closes[i-n:i])/n
        sd = var**0.5
        widths[i] = (2.0*sd)/m if m != 0 else 0.0
    for i in range(n+q, len(closes)):
        m = sum(closes[i-n:i])/n
        var = sum((c-m)*(c-m) for c in closes[i-n:i])/n
        sd = var**0.5
        up = m + 2.0*sd; dn = m - 2.0*sd
        sw = sorted(widths[i-q:i]); med = sw[len(sw)//2]
        if widths[i] <= med and closes[i] > up and cvd_norm[i] > cthr:
            out[i] = 1
        elif widths[i] <= med and closes[i] < dn and cvd_norm[i] < -cthr:
            out[i] = -1
    return out