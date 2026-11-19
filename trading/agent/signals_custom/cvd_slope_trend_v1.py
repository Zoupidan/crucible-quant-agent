def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);t=float(p['cvd_thresh']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        slope=cvd_norm[i]-cvd_norm[i-lb]
        ma=sum(closes[i-lb:i])/lb
        if slope>t and closes[i]>ma:out[i]=1
        elif slope<-t and closes[i]<ma:out[i]=-1
    return out