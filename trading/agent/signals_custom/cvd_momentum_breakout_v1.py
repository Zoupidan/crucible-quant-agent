def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);cvd_thr=float(p['cvd_threshold']);vol_mult=float(p['volume_mult']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        avg_vol=sum(volumes[j] for j in range(i-lb,i+1))/lb
        if avg_vol<=0:continue
        recent_high=max(highs[j] for j in range(i-lb,i))
        recent_low=min(lows[j] for j in range(i-lb,i))
        if closes[i]>recent_high and volumes[i]>avg_vol*vol_mult and cvd_norm[i]>cvd_thr:out[i]=1
        elif closes[i]<recent_low and volumes[i]>avg_vol*vol_mult and cvd_norm[i]<-cvd_thr:out[i]=-1
    return out