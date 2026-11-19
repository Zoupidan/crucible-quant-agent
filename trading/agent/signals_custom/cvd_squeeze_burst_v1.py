def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); cthr=float(p['cvd_thr']); sr=float(p['squeeze_ratio']); out=[0]*len(closes)
    for i in range(lb,len(closes)):
        hi=max(highs[i-lb:i]); lo=min(lows[i-lb:i]); rng=hi-lo
        rngs=[max(highs[j],closes[j])-min(lows[j],closes[j]) for j in range(i-lb,i)]
        if rng>=sum(rngs)/lb*sr: continue
        if highs[i]>hi and cvd_norm[i]>cthr and taker_delta[i]>0: out[i]=1
        elif lows[i]<lo and cvd_norm[i]<-cthr and taker_delta[i]<0: out[i]=-1
    return out