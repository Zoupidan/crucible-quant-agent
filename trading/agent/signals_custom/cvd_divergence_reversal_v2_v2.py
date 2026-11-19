def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); thr=float(p['thr']); out=[0]*len(closes)
    for i in range(lb,len(closes)):
        hi=max(highs[i-lb:i+1]); lo=min(lows[i-lb:i+1])
        c_hi=max(cvd_norm[i-lb:i+1]); c_lo=min(cvd_norm[i-lb:i+1])
        if highs[i]>=hi and cvd_norm[i]<c_hi-thr: out[i]=-1
        elif lows[i]<=lo and cvd_norm[i]>c_lo+thr: out[i]=1
    return out