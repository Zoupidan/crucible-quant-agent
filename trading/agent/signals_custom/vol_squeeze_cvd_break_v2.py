def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['cvd_thr']);sm=float(p['squeeze_mult']);out=[0]*len(closes)
    rs=[highs[i]-lows[i] for i in range(len(closes))]
    for i in range(lb,len(closes)):
        avg=sum(rs[i-lb:i])/lb
        if avg<=0: continue
        hi=max(highs[i-lb:i]);lo=min(lows[i-lb:i])
        if (hi-lo)<avg*sm and closes[i]>hi and cvd_norm[i]>thr: out[i]=1
        elif (hi-lo)<avg*sm and closes[i]<lo and cvd_norm[i]<-thr: out[i]=-1
    return out