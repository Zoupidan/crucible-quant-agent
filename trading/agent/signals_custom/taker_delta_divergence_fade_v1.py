def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        if cvd_norm[i]<-thr and taker_delta[i]>0 and closes[i]<highs[i-lb]:
            if all(taker_delta[j]<0 for j in range(i-lb,i)):out[i]=1
        elif cvd_norm[i]>thr and taker_delta[i]<0 and closes[i]>lows[i-lb]:
            if all(taker_delta[j]>0 for j in range(i-lb,i)):out[i]=-1
    return out