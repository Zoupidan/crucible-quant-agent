def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        dp=closes[i]-closes[i-lb];dc=cvd_norm[i]-cvd_norm[i-lb]
        if dp<0 and dc>0.1:out[i]=1
        elif dp>0 and dc<-0.1:out[i]=-1
    return out