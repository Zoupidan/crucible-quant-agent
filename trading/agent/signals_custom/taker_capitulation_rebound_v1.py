def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);k=float(p['cap_k']);out=[0]*len(closes)
    for i in range(n+1,len(closes)):
        ll=min(lows[i-n:i])
        if lows[i]<=ll and taker_delta[i-1]<-k*max(1.0,abs(taker_delta[i-2])) and taker_delta[i]>0 and cvd_norm[i]>cvd_norm[i-1]:
            out[i]=1
    return out