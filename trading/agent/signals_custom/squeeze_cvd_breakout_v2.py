def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);cr=float(p['compress']);ct=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(lb*2,len(closes)):
        rng=max(highs[i-lb:i])-min(lows[i-lb:i])
        lrng=max(highs[i-lb*2:i-lb])-min(lows[i-lb*2:i-lb])
        if lrng>0 and rng/lrng<cr:
            if closes[i]>max(highs[i-lb:i-1]) and cvd_norm[i]>ct and taker_delta[i]>0:out[i]=1
            elif closes[i]<min(lows[i-lb:i-1]) and cvd_norm[i]<-ct and taker_delta[i]<0:out[i]=-1
    return out