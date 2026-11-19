def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']);ct=float(p['cvd_thr']);cr=float(p['coil_ratio']);out=[0]*len(closes)
    for i in range(2*lb,len(closes)):
        rng=max(highs[i-lb:i])-min(lows[i-lb:i])
        prev=max(highs[i-2*lb:i-lb])-min(lows[i-2*lb:i-lb])
        if prev>0 and rng<prev*cr:
            if closes[i]>max(highs[i-lb:i-1]) and cvd_norm[i]>ct:out[i]=1
            elif closes[i]<min(lows[i-lb:i-1]) and cvd_norm[i]<-ct:out[i]=-1
    return out