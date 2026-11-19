def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    L=int(p['short']); N=int(p['long']); sq=float(p['sq_thr']); cth=float(p['cvd_thr'])
    out=[0]*len(closes); n=len(closes)
    for i in range(max(L,N)+1,n):
        sv=sum(abs(closes[j]-closes[j-1]) for j in range(i-L+1,i+1))
        lv=sum(abs(closes[j]-closes[j-1]) for j in range(i-N+1,i+1))
        if lv<=0 or sv>lv*sq: continue
        hh=max(closes[i-k] for k in range(1,N+1)); ll=min(closes[i-k] for k in range(1,N+1))
        if closes[i]>hh and cvd_norm[i]>cth: out[i]=1
        elif closes[i]<ll and cvd_norm[i]<-cth: out[i]=-1
    return out