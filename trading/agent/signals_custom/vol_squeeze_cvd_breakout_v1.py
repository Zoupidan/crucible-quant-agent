def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); ct=float(p['cvd_thr']); out=[0]*len(closes)
    for i in range(2*lb, len(closes)):
        hi=max(highs[i-lb:i]); lo=min(lows[i-lb:i]); rng=hi-lo
        if rng<=0: continue
        phi=max(highs[i-2*lb:i-lb]); plo=min(lows[i-2*lb:i-lb])
        if rng < (phi-plo)*0.5:
            if closes[i]>hi and cvd_norm[i]>ct: out[i]=1
            elif closes[i]<lo and cvd_norm[i]<-ct: out[i]=-1
    return out