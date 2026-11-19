def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    n = int(p['lookback']); out = [0]*len(closes)
    for i in range(n, len(closes)):
        ret = closes[i] - closes[i-n]
        d_win = taker_delta[i-n:i]; h = len(d_win)//2
        d_recent = sum(d_win[h:])/max(1, len(d_win[h:])); d_early = sum(d_win[:h])/max(1, len(d_win[:h]))
        if ret > 0 and closes[i] >= closes[i-1] and d_recent <= 0 and d_recent < d_early*0.3:
            out[i] = -1
        elif ret < 0 and closes[i] <= closes[i-1] and d_recent >= 0 and d_recent > d_early*0.3:
            out[i] = 1
    return out