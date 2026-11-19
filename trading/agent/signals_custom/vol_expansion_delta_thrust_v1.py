def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['vol_win']);k=float(p['mult']);m=int(p['mom'])
    out=[0]*len(closes)
    for i in range(n+m,len(closes)):
        va=sum(volumes[i-n:i])/n
        if va<=0:continue
        ra=sum(highs[i-n:i])-sum(lows[i-n:i])
        if ra<=0:continue
        rng=highs[i]-lows[i]
        if volumes[i]>va*k and rng>(ra/n)*k:
            if closes[i]>closes[i-m] and taker_delta[i]>0:out[i]=1
            elif closes[i]<closes[i-m] and taker_delta[i]<0:out[i]=-1
    return out