def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['bb_len']); k=float(p['k']); sq=float(p['squeeze']); ct=float(p['cvd_th'])
    out=[0]*len(closes)
    for i in range(n,len(closes)):
        m=sum(closes[i-n:i])/n
        s=(sum((c-m)**2 for c in closes[i-n:i])/n)**0.5
        if s<=0: continue
        bw=2*s/m; up=m+k*s; dn=m-k*s
        if bw<sq:
            if closes[i]>up and cvd_norm[i]>ct: out[i]=1
            elif closes[i]<dn and cvd_norm[i]<-ct: out[i]=-1
    return out