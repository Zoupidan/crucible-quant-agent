def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);ct=float(p['cvd_sum']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        td=sum(taker_delta[i-lb:i]);cv=sum(cvd_norm[i-lb:i])
        if td>0 and cv>ct:out[i]=1
        elif td<0 and cv<-ct:out[i]=-1
    return out