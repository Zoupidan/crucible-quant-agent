def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);wick_r=float(p['wick_ratio']);flow_thr=float(p['flow_threshold'])
    out=[0]*len(closes);n=len(closes)
    for i in range(lb+1,n):
        body=abs(closes[i]-closes[i-1])
        if body<=0:body=0.0001
        full_range=highs[i]-lows[i]
        if full_range<=0:continue
        upper_wick=highs[i]-max(closes[i],closes[i-1])
        lower_wick=min(closes[i],closes[i-1])-lows[i]
        cvd_magnitude=abs(cvd_norm[i])
        if lower_wick>body*wick_r and cvd_magnitude>flow_thr:
            net_taker=taker_delta[i]
            if net_taker>0 and closes[i]>closes[i-1]:out[i]=1
        elif upper_wick>body*wick_r and cvd_magnitude>flow_thr:
            net_taker=taker_delta[i]
            if net_taker<0 and closes[i]<closes[i-1]:out[i]=-1
    return out