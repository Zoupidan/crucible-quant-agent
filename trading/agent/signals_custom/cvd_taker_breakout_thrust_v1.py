def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        hi=max(highs[i-lb:i+1]);lo=min(lows[i-lb:i+1])
        vavg=sum(volumes[i-lb:i+1])/lb
        if closes[i]>hi and taker_delta[i]>0 and cvd_norm[i]>thr and volumes[i]>vavg:out[i]=1
        elif closes[i]<lo and taker_delta[i]<0 and cvd_norm[i]<-thr and volumes[i]>vavg:out[i]=-1
    return out