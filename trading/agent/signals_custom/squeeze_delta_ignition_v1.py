def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    bb_len = int(p['bb_len']); bb_mult = float(p['bb_mult']); delta_thr = float(p['delta_thr'])
    out = [0] * len(closes)
    for i in range(bb_len, len(closes)):
        ma = sum(closes[i-bb_len:i]) / bb_len
        std = (sum((c - ma) ** 2 for c in closes[i-bb_len:i]) / bb_len) ** 0.5
        upper = ma + bb_mult * std; lower = ma - bb_mult * std
        bw = (upper - lower) / ma if ma > 0 else 0
        if bw > float(p['bw_max']):
            continue
        d = taker_delta[i]; cvd = cvd_norm[i]
        if closes[i] > upper and d > delta_thr and cvd > 0:
            out[i] = 1
        elif closes[i] < lower and d < -delta_thr and cvd < 0:
            out[i] = -1
    return out