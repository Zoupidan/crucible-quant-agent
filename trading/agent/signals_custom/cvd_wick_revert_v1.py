def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    thr=float(p['cvd_thr']); wr=float(p['wick_ratio']); out=[0]*len(closes)
    for i in range(1,len(closes)):
        body=highs[i]-lows[i]
        if body<=0: continue
        dn=min(closes[i],closes[i-1])-lows[i]; up=highs[i]-max(closes[i],closes[i-1])
        if cvd_norm[i]<-thr and dn>body*wr and taker_delta[i]>0: out[i]=1
        elif cvd_norm[i]>thr and up>body*wr and taker_delta[i]<0: out[i]=-1
    return out