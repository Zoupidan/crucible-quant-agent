def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']);thr=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        wh=max(highs[i-lb:i]);wl=min(lows[i-lb:i])
        if closes[i]>wh and cvd_norm[i]<-thr:out[i]=-1
        elif closes[i]<wl and cvd_norm[i]>thr:out[i]=1
    return out