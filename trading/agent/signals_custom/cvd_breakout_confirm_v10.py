def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);thr=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(n,len(closes)):
        ch=max(highs[i-n:i]);cl=min(lows[i-n:i])
        if closes[i]>ch and cvd_norm[i]>thr:out[i]=1
        elif closes[i]<cl and cvd_norm[i]<-thr:out[i]=-1
    return out