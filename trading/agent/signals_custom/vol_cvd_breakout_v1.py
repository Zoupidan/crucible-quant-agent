def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']);mult=float(p['vol_mult']);thr=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        vavg=sum(volumes[i-lb:i])/lb
        if volumes[i]>vavg*mult:
            if closes[i]>closes[i-1] and cvd_norm[i]>thr:out[i]=1
            elif closes[i]<closes[i-1] and cvd_norm[i]<-thr:out[i]=-1
    return out