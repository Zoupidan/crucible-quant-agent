def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);bw=float(p['bw_thresh']);vr=float(p['vol_ratio']);cvd=float(p['cvd_min'])
    out=[0]*len(closes)
    for i in range(lb,len(closes)):
        h=max(highs[i-lb:i]);l=min(lows[i-lb:i])
        if h<=0:continue
        rng=h-l
        bb=0.5*(max(highs[i-4:i+1])-min(lows[i-4:i+1]))/h
        ma=sum(closes[i-lb+1:i+1])/lb
        va=sum(volumes[i-lb+1:i+1])/lb
        if bb<bw and rng/ma<0.04:
            if closes[i]>h and closes[i-1]<=h and volumes[i]>va*vr and cvd_norm[i]>cvd:out[i]=1
            elif closes[i]<l and closes[i-1]>=l and volumes[i]>va*vr and cvd_norm[i]<-cvd:out[i]=-1
    return out