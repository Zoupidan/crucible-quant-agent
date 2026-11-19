def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);acc=float(p['acceleration']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        cvd_now=sum(taker_delta[i-lb:i])
        cvd_prev=sum(taker_delta[i-lb-1:i-1])
        if abs(cvd_prev)<1e-9: continue
        mom=(cvd_now-cvd_prev)/abs(cvd_prev)
        if mom>acc and closes[i]>closes[i-1]:
            out[i]=1
        elif mom<-acc and closes[i]<closes[i-1]:
            out[i]=-1
    return out