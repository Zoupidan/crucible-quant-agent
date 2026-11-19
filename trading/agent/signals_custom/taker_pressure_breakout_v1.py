def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);thr=float(p['taker_thr']);out=[0]*len(closes)
    for i in range(n,len(closes)):
        cum=sum(taker_delta[i-n:i]);vol=sum(volumes[i-n:i])
        if vol>0 and cum>thr*vol and closes[i]>max(highs[i-n:i-1]):out[i]=1
        elif vol>0 and cum<-thr*vol and closes[i]<min(lows[i-n:i-1]):out[i]=-1
    return out