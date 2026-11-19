def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);sq=float(p['squeeze_ratio']);ct=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(2*lb,len(closes)):
        sd=[abs(closes[j]-closes[j-1]) for j in range(i-lb+1,i+1)]
        base=[abs(closes[j]-closes[j-1]) for j in range(i-2*lb+1,i-lb+1)]
        if sum(base)/lb<=0:continue
        if (sum(sd)/lb)/(sum(base)/lb)>sq:continue
        hi=max(highs[i-lb:i]);lo=min(lows[i-lb:i])
        if closes[i]>hi and cvd_norm[i]>ct:out[i]=1
        elif closes[i]<lo and cvd_norm[i]<-ct:out[i]=-1
    return out