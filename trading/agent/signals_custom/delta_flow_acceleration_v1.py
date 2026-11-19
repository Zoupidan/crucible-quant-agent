def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    fast = int(p['fast']); slow = int(p['slow']); th = float(p['accel_thresh'])
    out = [0] * len(closes)
    for i in range(slow, len(closes)):
        cvd_f = sum(cvd_norm[j] for j in range(i-fast, i)) / fast
        cvd_s = sum(cvd_norm[j] for j in range(i-slow, i)) / slow
        accel = cvd_f - cvd_s
        px_chg = (closes[i] - closes[i-1]) / closes[i-1]
        if accel > th and px_chg > 0:
            out[i] = 1
        elif accel < -th and px_chg < 0:
            out[i] = -1
    return out