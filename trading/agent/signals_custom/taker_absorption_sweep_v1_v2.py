def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);vol_lb=int(p['vol_lb']);wick_mult=float(p['wick_mult']);td_thr=float(p['td_thr']);out=[0]*len(closes)
    for i in range(max(lb,vol_lb),len(closes)):
        rng=highs[i]-lows[i];avg_vol=sum(volumes[i-vol_lb:i])/vol_lb
        if rng<=0 or volumes[i]<avg_vol*1.5:continue
        body=abs(closes[i]-closes[i-1]);lower_wick=min(closes[i],closes[i-1])-lows[i];upper_wick=highs[i]-max(closes[i],closes[i-1])
        td_sum=sum(taker_delta[i-lb:i])
        if lower_wick>body*wick_mult and td_sum>td_thr*avg_vol and closes[i]>closes[i-1]:out[i]=1
        elif upper_wick>body*wick_mult and td_sum<-td_thr*avg_vol and closes[i]<closes[i-1]:out[i]=-1
    return out