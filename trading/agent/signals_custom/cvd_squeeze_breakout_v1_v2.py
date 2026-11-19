def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    n=int(p['lookback']); bw_thr=float(p['bw']); cvd_thr=float(p['cvd']); out=[0]*len(closes)
    for i in range(n*2, len(closes)):
        seg=closes[i-n:i]
        m=sum(seg)/n
        sd=(sum((x-m)**2 for x in seg)/n)**0.5
        if sd<=0: continue
        hh=max(highs[i-n:i]); ll=min(lows[i-n:i])
        if 2*sd/m<bw_thr and highs[i]>hh and cvd_norm[i]>cvd_thr: out[i]=1
        elif 2*sd/m<bw_thr and lows[i]<ll and cvd_norm[i]<-cvd_thr: out[i]=-1
    return out