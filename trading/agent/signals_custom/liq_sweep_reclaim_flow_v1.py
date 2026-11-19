def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);thr=float(p['thr']);out=[0]*len(closes)
    for i in range(n,len(closes)):
        lo=min(lows[i-n:i]);hi=max(highs[i-n:i])
        td=sum(taker_delta[i-n:i+1])
        if lows[i]<lo and closes[i]>lo and td>0 and cvd_norm[i]>thr: out[i]=1
        elif highs[i]>hi and closes[i]<hi and td<0 and cvd_norm[i]<-thr: out[i]=-1
    return out