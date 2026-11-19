def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);th=float(p['div_thresh'])
    out=[0]*len(closes)
    for i in range(lb,len(closes)):
        dp=closes[i]-closes[i-lb];dc=cvd_norm[i]-cvd_norm[i-lb]
        if dp>0 and dc<-th:out[i]=-1
        elif dp<0 and dc>th:out[i]=1
    return out