def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        if abs(cvd_norm[i])<0.1:continue
        if cvd_norm[i]>thr and closes[i]>closes[i-1] and taker_delta[i]< -abs(taker_delta[i])*0.3:
            out[i]=-1
        elif cvd_norm[i]<-thr and closes[i]<closes[i-1] and taker_delta[i]>abs(taker_delta[i])*0.3:
            out[i]=1
    return out