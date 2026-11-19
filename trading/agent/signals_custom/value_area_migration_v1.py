def signal(closes, highs, lows, volumes, p):
    w = int(p['lookback'])
    z = float(p['z_enter'])
    hold_max = int(p['max_hold'])
    n = len(closes)
    out = [0] * n
    spv = [0.0] * (n + 1)
    spv2 = [0.0] * (n + 1)
    sv = [0.0] * (n + 1)
    for i in range(n):
        tp = (highs[i] + lows[i] + closes[i]) / 3.0
        v = volumes[i] if volumes[i] > 0 else 0.0
        spv[i + 1] = spv[i] + v * tp
        spv2[i + 1] = spv2[i] + v * tp * tp
        sv[i + 1] = sv[i] + v
    pos = 0
    hold = 0
    prev_lo = None
    prev_hi = None
    for i in range(n):
        m = 0.0
        s = 0.0
        j = i + 1 - w
        if j >= 0:
            vv = sv[i + 1] - sv[j]
            if vv > 0:
                m = (spv[i + 1] - spv[j]) / vv
                var = (spv2[i + 1] - spv2[j]) / vv - m * m
                s = math.sqrt(var) if var > 0 else 0.0
        if s > 0:
            lo = m - z * s
            hi = m + z * s
            if pos == 0:
                if prev_lo is not None:
                    if closes[i - 1] < prev_lo and closes[i] > lo:
                        pos = 1
                        hold = 0
                    elif closes[i - 1] > prev_hi and closes[i] < hi:
                        pos = -1
                        hold = 0
            else:
                hold += 1
                hit_mid = (pos == 1 and closes[i] >= m) or (pos == -1 and closes[i] <= m)
                if hit_mid or hold >= hold_max:
                    pos = 0
        out[i] = pos
        if s > 0:
            prev_lo = m - z * s
            prev_hi = m + z * s
    return out