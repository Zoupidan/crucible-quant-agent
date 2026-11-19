def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); ignite_mult = float(p['ignite_multiplier']); persist = int(p['persist_bars']); out = [0] * len(closes)
    td_ma = [0] * len(closes)
    for i in range(lb, len(closes)):
        td_ma[i] = sum(abs(taker_delta[j]) for j in range(i-lb, i)) / lb
    for i in range(lb + persist, len(closes)):
        td_surge = abs(taker_delta[i]) > td_ma[i] * ignite_mult
        cvd_accel = abs(cvd_norm[i] - cvd_norm[i-persist]) > 0.2
        price_accel = abs(closes[i] - closes[i-persist]) / closes[i-persist] > 0.01
        td_long = taker_delta[i] > 0 and taker_delta[i-1] > 0
        td_short = taker_delta[i] < 0 and taker_delta[i-1] < 0
        if td_surge and cvd_accel and price_accel and td_long: out[i] = 1
        elif td_surge and cvd_accel and price_accel and td_short: out[i] = -1
    return out