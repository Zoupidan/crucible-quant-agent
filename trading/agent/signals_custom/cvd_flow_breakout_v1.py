def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);thr=float(p['cvd_thr']);out=[0]*len(closes);pos=0
    for i in range(n,len(closes)):
        hh=max(closes[i-n:i]);ll=min(closes[i-n:i])
        if pos<=0 and closes[i]>hh and cvd_norm[i]>thr:pos=1
        elif pos>=0 and closes[i]<ll and cvd_norm[i]<-thr:pos=-1
        elif pos==1 and closes[i]<ll:pos=0
        elif pos==-1 and closes[i]>hh:pos=0
        out[i]=pos
    return out