def signal(closes, highs, lows, volumes, p):
    lb = int(p['lookback'])
    nb = int(p['bins'])
    st = int(p['stride'])
    vf = float(p['va_frac'])
    pr = float(p['pierce'])
    n = len(closes)
    out = [0] * n
    if lb < 8 or nb < 4 or st < 1 or vf <= 0.0 or vf >= 1.0:
        return out
    vlo = 0.0
    vhi = 0.0
    got = 0
    for i in range(lb - 1, n):
        if got == 0 or i % st == 0:
            s0 = i + 1 - lb
            lo = lows[s0]
            hi = highs[s0]
            for j in range(s0 + 1, i + 1):
                w = lows[j]
                if w < lo:
                    lo = w
                w = highs[j]
                if w > hi:
                    hi = w
            got = 0
            rng = hi - lo
            if rng > 0.0:
                wd = rng / nb
                hist = [0.0] * nb
                for j in range(s0, i + 1):
                    tp = (highs[j] + lows[j] + closes[j]) / 3.0
                    b = int((tp - lo) / wd)
                    if b < 0:
                        b = 0
                    if b >= nb:
                        b = nb - 1
                    hist[b] += volumes[j]
                tot = 0.0
                for k in range(nb):
                    tot += hist[k]
                if tot > 0.0:
                    poc = 0
                    for k in range(1, nb):
                        if hist[k] > hist[poc]:
                            poc = k
                    need = tot * vf
                    acc = hist[poc]
                    a0 = poc
                    b1 = poc
                    while acc < need and (a0 > 0 or b1 < nb - 1):
                        up = hist[b1 + 1] if b1 < nb - 1 else -1.0
                        dn = hist[a0 - 1] if a0 > 0 else -1.0
                        if up >= dn:
                            b1 += 1
                            acc += up
                        else:
                            a0 -= 1
                            acc += dn
                    vlo = lo + a0 * wd
                    vhi = lo + (b1 + 1) * wd
                    got = 1
        if got == 0:
            continue
        h = highs[i]
        l = lows[i]
        c = closes[i]
        rg = h - l
        if rg <= 0.0:
            continue
        if h > vhi and c < vhi and (h - c) >= rg * pr:
            out[i] = -1
        elif l < vlo and c > vlo and (c - l) >= rg * pr:
            out[i] = 1
    return out
