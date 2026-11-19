def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);out=[0]*len(closes)
    for i in range(n,len(closes)):
        if highs[i]>max(highs[i-n:i-1]) and cvd_norm[i]<min(cvd_norm[i-n:i-1]):out[i]=-1
        elif lows[i]<min(lows[i-n:i-1]) and cvd_norm[i]>max(cvd_norm[i-n:i-1]):out[i]=1
    return out