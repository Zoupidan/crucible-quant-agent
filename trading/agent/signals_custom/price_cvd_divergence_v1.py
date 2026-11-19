def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);out=[0]*len(closes)
    for i in range(n,len(closes)):
        ph=max(highs[i-n:i]);pl=min(lows[i-n:i]);cm=max(cvd_norm[i-n:i]);ck=min(cvd_norm[i-n:i])
        if highs[i]>=ph and cvd_norm[i]<cm*0.5 and closes[i]<closes[i-1]:out[i]=-1
        if lows[i]<=pl and cvd_norm[i]>ck*0.5 and closes[i]>closes[i-1]:out[i]=1
    return out