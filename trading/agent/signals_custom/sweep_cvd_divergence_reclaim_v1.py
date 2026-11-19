def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        plo=min(lows[i-lb:i]);pcvd=min(cvd_norm[i-lb:i])
        if lows[i]<plo and cvd_norm[i]>pcvd and closes[i]>closes[i-1] and taker_delta[i]>0:out[i]=1
        phh=max(highs[i-lb:i]);pcvdh=max(cvd_norm[i-lb:i])
        if highs[i]>phh and cvd_norm[i]<pcvdh and closes[i]<closes[i-1] and taker_delta[i]<0:out[i]=-1
    return out