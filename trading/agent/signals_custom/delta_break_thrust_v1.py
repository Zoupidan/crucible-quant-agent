def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']); kt=float(p['k']); out=[0]*len(closes)
    for i in range(lb,len(closes)):
        chg=(closes[i]-closes[i-lb])/closes[i-lb]
        s=sum(taker_delta[i-lb:i])
        if chg>kt and s>0: out[i]=1
        elif chg<-kt and s<0: out[i]=-1
    return out