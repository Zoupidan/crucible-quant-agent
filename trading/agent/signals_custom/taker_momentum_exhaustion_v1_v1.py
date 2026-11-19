def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=p.get('lb',20);mult=float(p.get('mult',2.0));out=[0]*len(closes)
    td=[0.0]*len(closes);td[0]=taker_delta[0]
    for i in range(1,len(closes)):td[i]=0.9*td[i-1]+0.1*taker_delta[i]
    for i in range(lb,len(closes)):
        dev=sum(abs(taker_delta[i-j]-td[i]) for j in range(lb))/lb
        if dev>mult and cvd_norm[i]>0.02 and closes[i]>closes[i-1]:out[i]=-1
        elif dev>mult and cvd_norm[i]<-0.02 and closes[i]<closes[i-1]:out[i]=1
    return out