def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['n']);m=int(p['m']);ratio=float(p['sqz_ratio']);thr=float(p['cvd_thr']);out=[0]*len(closes)
    ss=0.0;sl=0.0
    for i in range(len(closes)):
        r=highs[i]-lows[i];ss+=r;sl+=r
        if i>=m:ss-=highs[i-m]-lows[i-m]
        if i>=n:sl-=highs[i-n]-lows[i-n]
        if i<n:continue
        if ss/m<sl/n*ratio:
            lo=min(lows[i-n:i]);hi=max(highs[i-n:i])
            if closes[i]>hi and cvd_norm[i]>thr:out[i]=1
            elif closes[i]<lo and cvd_norm[i]<-thr:out[i]=-1
    return out