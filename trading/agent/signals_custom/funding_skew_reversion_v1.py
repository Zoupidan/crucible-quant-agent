def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);skew_thr=float(p['skew_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        skew=sum(taker_delta[i-lb:i])/sum(volumes[i-lb:i])
        ret=(closes[i]-closes[i-1])/closes[i-1]
        if abs(skew)>skew_thr and ret>0.02:
            out[i]=-1
        elif abs(skew)>skew_thr and ret<-0.02:
            out[i]=1
    return out