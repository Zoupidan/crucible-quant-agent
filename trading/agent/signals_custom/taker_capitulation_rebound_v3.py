def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); vt=float(p['vol_mult']); out=[0]*len(closes)
    for i in range(lb, len(closes)):
        vavg=sum(volumes[i-lb:i])/lb; body=highs[i]-lows[i]
        if body<=0: continue
        up=highs[i]-max(closes[i],closes[i-1]); dn=min(closes[i],closes[i-1])-lows[i]
        if volumes[i]>vavg*vt and taker_delta[i]<0 and dn>body*0.6 and closes[i]>closes[i-1] and taker_delta[i]>taker_delta[i-1]: out[i]=1
        elif volumes[i]>vavg*vt and taker_delta[i]>0 and up>body*0.6 and closes[i]<closes[i-1] and taker_delta[i]<taker_delta[i-1]: out[i]=-1
    return out