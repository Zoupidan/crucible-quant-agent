def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']); thr=float(p['range_thr']); vm=float(p['vol_mult']); cf=float(p['cvd_thr']); out=[0]*len(closes)
    for i in range(lb,len(closes)):
        rng=max(highs[i-lb:i])-min(lows[i-lb:i]); va=sum(volumes[i-lb:i])/lb
        if rng<=0: continue
        if closes[i]>max(highs[i-lb:i]) and volumes[i]>va*vm and taker_delta[i]>0 and cvd_norm[i]>cf: out[i]=1
        elif closes[i]<min(lows[i-lb:i]) and volumes[i]>va*vm and taker_delta[i]<0 and cvd_norm[i]<-cf: out[i]=-1
    return out