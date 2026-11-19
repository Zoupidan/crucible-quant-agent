def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb = int(p['lookback']); abs_mult = float(p['absorb_mult']); out = [0]*len(closes)
    for i in range(lb, len(closes)):
        hi = max(highs[i-lb:i]); lo = min(lows[i-lb:i])
        td_sum = sum(taker_delta[i-lb:i]); vol_sum = sum(volumes[i-lb:i])
        if vol_sum == 0: continue
        if closes[i] > hi and taker_delta[i] < -abs_mult * (vol_sum/lb): out[i] = 1
        elif closes[i] < lo and taker_delta[i] > abs_mult * (vol_sum/lb): out[i] = -1
    return out