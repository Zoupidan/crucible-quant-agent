def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']);sq=float(p['sq_ratio']);thr=float(p['thr']);out=[0]*len(closes)
    for i in range(2*n,len(closes)):
        rn=max(highs[i-n:i+1])-min(lows[i-n:i+1])
        rp=max(highs[i-2*n:i-n+1])-min(lows[i-2*n:i-n+1])
        if rp>0 and rn<rp*sq:
            if closes[i]>closes[i-1] and cvd_norm[i]>thr: out[i]=1
            elif closes[i]<closes[i-1] and cvd_norm[i]<-thr: out[i]=-1
    return out