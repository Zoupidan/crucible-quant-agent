def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lb']);wr=float(p['wick_ratio'])
    out=[0]*len(closes)
    for i in range(lb,len(closes)):
        rh=max(highs[i-lb:i]);rl=min(lows[i-lb:i])
        bd=abs(closes[i]-closes[i-1]) if closes[i]!=closes[i-1] else 0.0001
        uw=highs[i]-max(closes[i],closes[i-1])
        lw=min(closes[i],closes[i-1])-lows[i]
        if lows[i]<rl and lw>bd*wr and cvd_norm[i]<-0.02:out[i]=1
        elif highs[i]>rh and uw>bd*wr and cvd_norm[i]>0.02:out[i]=-1
    return out