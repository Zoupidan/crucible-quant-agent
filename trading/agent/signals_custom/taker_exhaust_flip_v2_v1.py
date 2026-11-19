def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); nthr=float(p['net_thr']); out=[0]*len(closes)
    for i in range(lb+1,len(closes)):
        dr=[taker_delta[j]/max(volumes[j],1) for j in range(i-lb,i)]
        net=sum(dr); cur=taker_delta[i]/max(volumes[i],1)
        if net>nthr and cur<-0.1: out[i]=-1
        elif net<-nthr and cur>0.1: out[i]=1
    return out