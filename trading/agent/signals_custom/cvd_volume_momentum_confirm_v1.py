def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['cvd_threshold']);vm=float(p['vol_mult']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        avg_vol=sum(volumes[i-lb:i])/lb
        if avg_vol<=0:continue
        vol_ratio=volumes[i]/avg_vol
        price_dir=1 if closes[i]>closes[i-1] else(-1 if closes[i]<closes[i-1] else 0)
        cvd_dir=1 if cvd_norm[i]>thr else(-1 if cvd_norm[i]<-thr else 0)
        taker_dir=1 if i<len(taker_delta) and taker_delta[i]>0 else(-1 if i<len(taker_delta) and taker_delta[i]<0 else 0)
        if vol_ratio>=vm and price_dir==cvd_dir and (taker_dir==0 or taker_dir==cvd_dir):out[i]=cvd_dir
    return out