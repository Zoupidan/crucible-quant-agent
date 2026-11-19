def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['taker_thresh']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        hi=max(highs[i-lb:i]);lo=min(lows[i-lb:i])
        vol=max(sum(volumes[i-lb:i]),1e-9)
        td=sum(taker_delta[i-lb:i])/vol
        if closes[i]>hi and td>thr:out[i]=1
        elif closes[i]<lo and td<-thr:out[i]=-1
    return out