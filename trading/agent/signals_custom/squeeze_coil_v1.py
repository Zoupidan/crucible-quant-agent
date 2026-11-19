def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['lookback']); k=float(p['k']); out=[0]*len(closes)
    for i in range(2*n,len(closes)):
        w=closes[i-n:i]; m=sum(w)/len(w)
        sd=(sum((x-m)**2 for x in w)/len(w))**0.5
        rw=closes[i-n//2:i]; rm=sum(rw)/len(rw)
        rsd=(sum((x-rm)**2 for x in rw)/len(rw))**0.5
        if rsd>sd*k:
            lo=min(closes[i-n:i-1]); hi=max(closes[i-n:i-1])
            if closes[i]>hi and cvd_norm[i]>0: out[i]=1
            elif closes[i]<lo and cvd_norm[i]<0: out[i]=-1
    return out