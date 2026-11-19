def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);ext=float(p['extreme']);out=[0]*len(closes)
    for i in range(n,len(closes)):
        cmax=max(cvd_norm[i-n:i-1]);cmin=min(cvd_norm[i-n:i-1])
        if cvd_norm[i]>=ext and highs[i]<max(highs[i-n:i-1]) and taker_delta[i]<0:out[i]=-1
        elif cvd_norm[i]<=-ext and lows[i]>min(lows[i-n:i-1]) and taker_delta[i]>0:out[i]=1
    return out