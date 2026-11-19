def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['window']);k=int(p['flow']);thr=float(p['taker_thr']);out=[0]*len(closes)
    for i in range(n,len(closes)):
        hi=max(highs[i-n:i+1]);lo=min(lows[i-n:i+1])
        td=sum(taker_delta[max(0,i-k):i+1]);tv=max(sum(volumes[max(0,i-k):i+1]),1e-9)
        nf=td/tv
        if highs[i]>=hi and nf>thr:out[i]=1
        elif lows[i]<=lo and nf<-thr:out[i]=-1
    return out