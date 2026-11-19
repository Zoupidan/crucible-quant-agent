def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);vm=float(p['vol_mult']);tr=float(p['taker_ratio']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        av=sum(volumes[j] for j in range(i-lb+1,i+1))/lb
        vr=taker_delta[i]/volumes[i] if volumes[i]>0 else 0.0
        hi=max(highs[i-lb:i]);lo=min(lows[i-lb:i])
        if volumes[i]>vm*av and vr>tr and closes[i]>hi and cvd_norm[i]>0:out[i]=1
        elif volumes[i]>vm*av and vr<-tr and closes[i]<lo and cvd_norm[i]<0:out[i]=-1
    return out