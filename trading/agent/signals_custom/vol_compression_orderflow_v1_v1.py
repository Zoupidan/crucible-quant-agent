def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p.get('lookback', 20))
    thr = float(p.get('squeeze_thr', 0.2))
    vm = float(p.get('vol_mult', 1.5))
    n = len(closes)
    out = [0] * n
    if n <= lb:
        return out

    bw = [0.0] * n
    for i in range(lb, n):
        sub = closes[i - lb:i]
        mean_c = sum(sub) / lb
        var = sum((c - mean_c) ** 2 for c in sub) / lb
        std = var ** 0.5
        bbl = mean_c - 2 * std
        bbu = mean_c + 2 * std
        if bbl > 0:
            bw[i] = (bbu - bbl) / bbl

    for i in range(lb, n):
        sub_bw = bw[max(0, i - lb):i + 1]
        bw_sorted = sorted(sub_bw)
        rk = sum(1 for v in bw_sorted if v <= bw[i]) / max(1, len(bw_sorted))
        sub = closes[i - lb:i]
        mean_c = sum(sub) / lb
        std = (sum((c - mean_c) ** 2 for c in sub) / lb) ** 0.5
        avg_v = sum(volumes[max(0, i - 20):i]) / max(1, min(20, i))
        av_t = sum(taker_delta[max(0, i - 20):i]) / max(1, min(20, i))
        if rk <= thr and closes[i] > mean_c + 2 * std and volumes[i] > avg_v * vm and taker_delta[i] > av_t * 1.5:
            out[i] = 1
        elif rk <= thr and closes[i] < mean_c - 2 * std and volumes[i] > avg_v * vm and taker_delta[i] < av_t * 1.5:
            out[i] = -1
    return out