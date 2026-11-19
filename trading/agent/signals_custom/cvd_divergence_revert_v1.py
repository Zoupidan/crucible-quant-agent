def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);thr=float(p['div_thresh']);out=[0]*len(closes)
    for i in range(n,len(closes)):
        ph=max(highs[i-n:i]);pl=min(lows[i-n:i])
        if lows[i]<=pl and closes[i]>closes[i-n] and cvd_norm[i]>cvd_norm[i-n]+thr:out[i]=1
        elif highs[i]>=ph and closes[i]<closes[i-n] and cvd_norm[i]<cvd_norm[i-n]-thr:out[i]=-1
    return out