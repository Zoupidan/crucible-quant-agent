def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    L=int(p['window']);vm=float(p['vol_mult']);cth=float(p['cvd_thr'])
    out=[0]*len(closes)
    for i in range(L,len(closes)):
        pre_lo=min(lows[i-L:i]);pre_hi=max(highs[i-L:i])
        vavg=sum(volumes[i-L:i])/L
        if lows[i]<pre_lo and closes[i]>pre_lo and volumes[i]>vm*vavg and taker_delta[i]>0 and cvd_norm[i]>-cth:out[i]=1
        elif highs[i]>pre_hi and closes[i]<pre_hi and volumes[i]>vm*vavg and taker_delta[i]<0 and cvd_norm[i]<cth:out[i]=-1
    return out