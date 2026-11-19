def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['squeeze_lb']);thr=float(p['expansion_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        rng=max(highs[i-lb:i+1])-min(lows[i-lb:i+1])
        prev_rng=max(highs[i-lb:i])-min(lows[i-lb:i])
        if prev_rng<=0:continue
        expansion=(rng-prev_rng)/prev_rng
        vol_spike=volumes[i]/(sum(volumes[i-lb:i])/lb) if sum(volumes[i-lb:i])>0 else 0
        if expansion>thr and vol_spike>1.5 and closes[i]>closes[i-1] and cvd_norm[i]>0.01:out[i]=1
        elif expansion>thr and vol_spike>1.5 and closes[i]<closes[i-1] and cvd_norm[i]<-0.01:out[i]=-1
    return out