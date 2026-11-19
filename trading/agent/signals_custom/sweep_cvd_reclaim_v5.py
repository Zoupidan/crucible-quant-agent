def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); vm=float(p['vol_mult']); n=len(closes); out=[0]*n
    for i in range(lb, n):
        lo=min(lows[i-lb:i-1]); hi=max(highs[i-lb:i-1]); av=sum(volumes[i-lb:i])/lb
        if lows[i]<lo and closes[i]>lo and volumes[i]>av*vm and cvd_norm[i]>0: out[i]=1
        elif highs[i]>hi and closes[i]<hi and volumes[i]>av*vm and cvd_norm[i]<0: out[i]=-1
    return out