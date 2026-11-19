def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lb']);tk=int(p['tk']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        tsum=sum(taker_delta[i-lb:i+1]);csum=sum(cvd_norm[i-lb:i+1])
        if tsum>tk and csum>0.02 and highs[i]>highs[i-lb]:out[i]=1
        elif tsum<-tk and csum<0 and lows[i]<lows[i-lb]:out[i]=-1
    return out