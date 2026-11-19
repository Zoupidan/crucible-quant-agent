def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['delta_thr'])
    out=[0]*len(closes)
    for i in range(lb,len(closes)):
        ds=sum(taker_delta[j] for j in range(i-lb+1,i))
        if ds>thr and taker_delta[i]<-thr and closes[i]<closes[i-1]:out[i]=-1
        elif ds<-thr and taker_delta[i]>thr and closes[i]>closes[i-1]:out[i]=1
    return out