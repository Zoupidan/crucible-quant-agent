def signal(closes, highs, lows, volumes, p):
    if not closes:
        return []
    w = int(p['lookback'])
    thr = float(p['threshold'])
    n = len(closes)
    out = [0] * n
    opens = [closes[0]] + closes[:-1]
    gh = [0.0] * n
    gl = [0.0] * n
    for i in range(1, n):
        gh[i] = opens[i] - highs[i-1]
        gl[i] = opens[i] - lows[i-1]
    for i in range(w, n):
        w_gh = gh[i-w+1:i+1]
        w_gl = gl[i-w+1:i+1]
        c_gh = gh[i]
        c_gl = gl[i]
        rk_h = 0.0 if max(w_gh) - min(w_gh) < 1e-12 else (sum(1 for x in w_gh if x <= c_gh) / w - 0.5)
        rk_l = 0.0 if max(w_gl) - min(w_gl) < 1e-12 else (sum(1 for x in w_gl if x <= c_gl) / w - 0.5)
        dir_alpha = -1.0 * (rk_h + rk_l)
        if dir_alpha > thr:
            out[i] = 1
        elif dir_alpha < -thr:
            out[i] = -1
    return out
