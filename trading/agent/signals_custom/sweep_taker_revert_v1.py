def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);tk=float(p['taker_frac']);se=float(p['sweep_eps']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        ll=min(lows[i-lb:i]);hh=max(highs[i-lb:i])
        tf=taker_delta[i]/volumes[i] if volumes[i]>0 else 0
        if lows[i]<ll*(1-se) and tf>tk:out[i]=1
        elif highs[i]>hh*(1+se) and tf<-tk:out[i]=-1
    return out