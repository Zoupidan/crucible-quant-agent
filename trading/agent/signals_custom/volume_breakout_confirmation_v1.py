def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);vr=float(p['vol_ratio']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        highest=max(highs[i-lb:i]);lowest=min(lows[i-lb:i])
        avg_vol=sum(volumes[i-lb:i+1])/(lb+1)
        cur_vol=volumes[i]
        cvd_ok=abs(cvd_norm[i])>0.1
        if cur_vol>avg_vol*vr and closes[i]>highest and cvd_ok:out[i]=1
        elif cur_vol>avg_vol*vr and closes[i]<lowest and cvd_ok:out[i]=-1
    return out