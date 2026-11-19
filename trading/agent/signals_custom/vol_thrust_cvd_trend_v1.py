def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); vt=float(p['vol_mult']); ks=int(p['cvd_win']); rt=float(p['rng_thresh']); out=[0]*len(closes)
    for i in range(lb+ks, len(closes)):
        vavg=sum(volumes[i-lb:i])/lb; rng=(highs[i]-lows[i])/closes[i-1]
        if volumes[i]>vavg*vt and rng>rt:
            if cvd_norm[i]-cvd_norm[i-ks]>0 and closes[i]>closes[i-1]: out[i]=1
            elif cvd_norm[i]-cvd_norm[i-ks]<0 and closes[i]<closes[i-1]: out[i]=-1
    return out