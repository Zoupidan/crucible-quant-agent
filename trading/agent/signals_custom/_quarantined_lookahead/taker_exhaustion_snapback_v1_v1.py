def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lookback = int(p['lookback']); spike_mult = float(p['spike_mult']); recovery_bars = int(p['recovery_bars'])
    n = len(closes); out = [0]*n
    for i in range(lookback, n):
        # Rolling taker_delta stats
        td_window = taker_delta[i-lookback:i]
        td_mean = sum(td_window)/lookback
        td_std = (sum((x-td_mean)**2 for x in td_window)/lookback)**0.5
        if td_std <= 0: continue
        # Extreme spike (liquidation cascade)
        spike_down = taker_delta[i] < td_mean - spike_mult * td_std
        spike_up = taker_delta[i] > td_mean + spike_mult * td_std
        # Quick CVD normalization (flow exhaustion)
        cvd_now = cvd_norm[i]; cvd_prev = cvd_norm[i-1] if i>0 else 0
        # Recovery: price snaps back + CVD normalizes + taker_delta reverses
        if spike_down and i+1 < n:
            # Check recovery over next few bars
            recovered = False
            for k in range(1, min(recovery_bars+1, n-i)):
                if closes[i+k] > closes[i] and cvd_norm[i+k] > cvd_now * 0.5 and taker_delta[i+k] > 0:
                    recovered = True; break
            if recovered and volumes[i] > sum(volumes[i-lookback:i])/lookback * 1.3:
                out[i+1] = 1
        elif spike_up and i+1 < n:
            recovered = False
            for k in range(1, min(recovery_bars+1, n-i)):
                if closes[i+k] < closes[i] and cvd_norm[i+k] < cvd_now * 0.5 and taker_delta[i+k] < 0:
                    recovered = True; break
            if recovered and volumes[i] > sum(volumes[i-lookback:i])/lookback * 1.3:
                out[i+1] = -1
    return out