def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        hh=max(highs[i-lb:i]);ll=min(lows[i-lb:i])
        up=closes[i]>hh and closes[i-1]<=hh
        dn=closes[i]<ll and closes[i-1]>=ll
        if up and cvd_norm[i]>thr and taker_delta[i]>0:out[i]=1
        elif dn and cvd_norm[i]<-thr and taker_delta[i]<0:out[i]=-1
    return out