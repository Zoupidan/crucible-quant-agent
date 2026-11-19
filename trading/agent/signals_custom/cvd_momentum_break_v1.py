def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);vk=float(p['vol_mult']);thr=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(lb+1,len(closes)):
        win_high=max(highs[i-lb:i]);win_low=min(lows[i-lb:i]);va=sum(volumes[i-lb:i])/lb
        if highs[i]>win_high and volumes[i]>va*vk and cvd_norm[i]>thr:out[i]=1
        elif lows[i]<win_low and volumes[i]>va*vk and cvd_norm[i]<-thr:out[i]=-1
    return out