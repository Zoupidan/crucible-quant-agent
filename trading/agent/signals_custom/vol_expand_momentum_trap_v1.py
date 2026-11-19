def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);atr_lb=int(p['atr_lookback']);n=len(closes);out=[0]*n
    for i in range(max(lb,atr_lb)+5,n):
        h=max(highs[i-lb:i]);l=min(lows[i-lb:i])
        atr=sum(highs[j]-lows[j] for j in range(i-atr_lb,i))/atr_lb
        atr_prev=sum(highs[j]-lows[j] for j in range(i-atr_lb-lb,i-lb))/atr_lb if i>=lb+atr_lb else atr
        if atr_prev<=0:continue
        vol_ratio=atr/atr_prev
        if vol_ratio<1.3:continue
        mid=(h+l)/2
        if closes[i]>h and closes[i-1]>h and closes[i-2]<=h and cvd_norm[i]>0.02:out[i]=1
        elif closes[i]<l and closes[i-1]<l and closes[i-2]>=l and cvd_norm[i]<-0.02:out[i]=-1
    return out