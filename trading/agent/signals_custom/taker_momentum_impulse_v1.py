def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        mom=closes[i]-closes[i-lb];tv=sum(taker_delta[i-lb:i+1]);vv=sum(volumes[i-lb:i+1])
        if vv>0 and tv>thr*vv and cvd_norm[i]>0:out[i]=1
        elif vv>0 and tv<-thr*vv and cvd_norm[i]<0:out[i]=-1
    return out