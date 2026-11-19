def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']);sr=float(p['squeeze_ratio']);im=float(p['ignite_mult']);ct=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(lb*2,len(closes)):
        long_r=max(highs[i-lb*2:i])-min(lows[i-lb*2:i])
        short_r=max(highs[i-lb:i])-min(lows[i-lb:i])
        if short_r<long_r*sr:
            avg_r=short_r/lb;cur_r=highs[i]-lows[i]
            if cur_r>avg_r*im and cvd_norm[i]>ct:out[i]=1
            elif cur_r>avg_r*im and cvd_norm[i]<-ct:out[i]=-1
    return out