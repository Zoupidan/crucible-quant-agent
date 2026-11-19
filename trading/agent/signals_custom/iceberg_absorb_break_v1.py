def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);vm=float(p['vol_mult']);thr=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        hi=max(highs[i-lb:i+1]);lo=min(lows[i-lb:i+1]);rng=hi-lo+1e-9;mid=(hi+lo)/2
        avgv=sum(volumes[i-lb:i])/lb
        if volumes[i]>avgv*vm and abs(closes[i]-mid)/rng<0.35:
            if closes[i]>=mid and cvd_norm[i]>thr:out[i]=1
            elif closes[i]<mid and cvd_norm[i]<-thr:out[i]=-1
    return out