def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    bb_len = int(p['bb_len']); bb_mult = float(p['bb_mult']); squeeze_pct = float(p['squeeze_pct'])
    cvd_thresh = float(p['cvd_thresh']); atr_len = int(p['atr_len'])
    out = [0] * len(closes)
    bb_upper = [0.0] * len(closes); bb_lower = [0.0] * len(closes); bb_width = [0.0] * len(closes)
    atr = [0.0] * len(closes)
    for i in range(len(closes)):
        if i < bb_len:
            sma = sum(closes[:i+1]) / (i+1)
            std = (sum((c - sma)**2 for c in closes[:i+1]) / (i+1))**0.5
            tr = max(highs[i] - lows[i], abs(highs[i] - (closes[i-1] if i else closes[i])), abs(lows[i] - (closes[i-1] if i else closes[i])))
        else:
            window = closes[i-bb_len+1:i+1]
            sma = sum(window) / bb_len
            std = (sum((c - sma)**2 for c in window) / bb_len)**0.5
            tr = max(highs[i] - lows[i], abs(highs[i] - closes[i-1]), abs(lows[i] - closes[i-1]))
        bb_upper[i] = sma + bb_mult * std
        bb_lower[i] = sma - bb_mult * std
        bb_width[i] = (bb_upper[i] - bb_lower[i]) / sma if sma else 0
        atr[i] = (atr[i-1] * (atr_len-1) + tr) / atr_len if i else tr
    width_sorted = sorted(bb_width[max(0,i-250):i+1]) if i >= 10 else []
    for i in range(bb_len, len(closes)):
        if len(width_sorted) < 10: continue
        squeeze = bb_width[i] < width_sorted[int(len(width_sorted) * squeeze_pct)]
        cvd_bull = cvd_norm[i] > cvd_thresh and taker_delta[i] > 0
        cvd_bear = cvd_norm[i] < -cvd_thresh and taker_delta[i] < 0
        break_up = closes[i] > bb_upper[i] and squeeze and cvd_bull
        break_dn = closes[i] < bb_lower[i] and squeeze and cvd_bear
        if break_up: out[i] = 1
        elif break_dn: out[i] = -1
    return out