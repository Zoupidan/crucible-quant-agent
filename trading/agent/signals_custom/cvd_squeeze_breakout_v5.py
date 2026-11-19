def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['cvd_thr']);er=float(p['expand_ratio']);out=[0]*len(closes)
    for i in range(lb*2,len(closes)):
        rng=max(highs[i-lb:i+1])-min(lows[i-lb:i+1])
        rng0=max(highs[i-lb*2:i-lb+1])-min(lows[i-lb*2:i-lb+1])
        if rng>rng0*er:
            if closes[i]>max(highs[i-lb:i]) and cvd_norm[i]>thr:out[i]=1
            elif closes[i]<min(lows[i-lb:i]) and cvd_norm[i]<-thr:out[i]=-1
    return out