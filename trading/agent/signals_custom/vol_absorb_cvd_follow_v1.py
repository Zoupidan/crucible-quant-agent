def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);vm=float(p['vol_mult']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        avgv=sum(volumes[i-lb:i])/lb
        if avgv<=0:continue
        br=(highs[i]-lows[i])/closes[i] if closes[i]>0 else 0
        if volumes[i]>avgv*vm and br<float(p['max_body']):
            if taker_delta[i]>0 and cvd_norm[i]>float(p['cvd_thr']):out[i]=1
            elif taker_delta[i]<0 and cvd_norm[i]<-float(p['cvd_thr']):out[i]=-1
    return out