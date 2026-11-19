def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);ct=float(p['cvd_th'])
    out=[0]*len(closes)
    for i in range(lb,len(closes)):
        ds=sum(taker_delta[i-lb:i+1])
        if ds>0 and closes[i]>closes[i-lb] and cvd_norm[i]>ct:out[i]=1
        elif ds<0 and closes[i]<closes[i-lb] and cvd_norm[i]<-ct:out[i]=-1
    return out