def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);rm=float(p['range_mult']);tr=float(p['taker_ratio']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        rng=max(highs[i-lb:i+1])-min(lows[i-lb:i+1])
        ar=sum(highs[j]-lows[j] for j in range(i-lb+1,i+1))/lb
        vr=taker_delta[i]/volumes[i] if volumes[i]>0 else 0.0
        if rng>rm*ar and vr>tr and cvd_norm[i]>0:out[i]=1
        elif rng>rm*ar and vr<-tr and cvd_norm[i]<0:out[i]=-1
    return out