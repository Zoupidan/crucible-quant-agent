def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);out=[0]*len(closes)
    for i in range(n,len(closes)):
        chg=(closes[i]-closes[i-n])/closes[i-n]
        if chg<-float(p['min_move']) and taker_delta[i]>0 and taker_delta[i-1]<=0:out[i]=1
        elif chg>float(p['min_move']) and taker_delta[i]<0 and taker_delta[i-1]>=0:out[i]=-1
    return out