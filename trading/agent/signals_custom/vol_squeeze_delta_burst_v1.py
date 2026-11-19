def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);mult=float(p['band_mult']);dt=float(p['delta_thresh'])
    out=[0]*len(closes)
    for i in range(lb,len(closes)):
        w=closes[i-lb+1:i+1]
        m=sum(w)/lb;sd=(sum((x-m)*(x-m) for x in w)/lb)**0.5
        if closes[i]>m+mult*sd and taker_delta[i]>dt:out[i]=1
        elif closes[i]<m-mult*sd and taker_delta[i]<-dt:out[i]=-1
    return out