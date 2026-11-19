def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);k=int(p['conf']);dr=float(p['delta_ratio'])
    out=[0]*len(closes)
    for i in range(lb,len(closes)):
        hh=max(highs[i-lb:i]);ll=min(lows[i-lb:i])
        td=sum(taker_delta[i-k:i]);vv=sum(volumes[i-k:i])
        if vv<=0:continue
        if highs[i]>hh and td/vv>dr:out[i]=1
        elif lows[i]<ll and td/vv<-dr:out[i]=-1
    return out