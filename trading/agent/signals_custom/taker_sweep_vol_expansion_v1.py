def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lb']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        if volumes[i]<volumes[i-1]*p['vol_mult']:continue
        dn=min(closes[i],closes[i-1])-lows[i]
        if taker_delta[i]>0 and cvd_norm[i]>float(p['cvd_thr']):out[i]=1
    return out