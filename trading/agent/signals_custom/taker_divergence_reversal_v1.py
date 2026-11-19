def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);thr=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(n,len(closes)):
        ll=min(lows[i-n:i]);hh=max(highs[i-n:i])
        td=sum(taker_delta[max(0,i-n):i+1])
        if lows[i]<=ll and td>0 and cvd_norm[i]>-thr:out[i]=1
        elif highs[i]>=hh and td<0 and cvd_norm[i]<thr:out[i]=-1
    return out