def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); burst_mult = float(p['burst_mult']); cvd_align = float(p['cvd_align'])
    out = [0] * len(closes)
    for i in range(lb, len(closes)):
        td_avg = sum(abs(taker_delta[j]) for j in range(i-lb, i)) / lb
        td_now = taker_delta[i]; cvd_now = cvd_norm[i]
        if td_now > td_avg * burst_mult and cvd_now > cvd_align:
            out[i] = 1
        elif td_now < -td_avg * burst_mult and cvd_now < -cvd_align:
            out[i] = -1
    return out