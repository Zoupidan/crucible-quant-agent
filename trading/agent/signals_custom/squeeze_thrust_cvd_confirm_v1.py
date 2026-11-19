def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    L=int(p['window']);k=float(p['thrust']);cth=float(p['cvd_thr'])
    out=[0]*len(closes)
    for i in range(2*L,len(closes)):
        lo=min(lows[i-L:i+1]);hi=max(highs[i-L:i+1]);rng=hi-lo
        if rng<=0:continue
        plo=min(lows[i-2*L:i-L+1]);phi=max(highs[i-2*L:i-L+1]);prng=phi-plo
        if prng>0 and rng<prng*0.5:
            body=abs(closes[i]-closes[i-1])
            if body>k*rng and closes[i]>closes[i-1] and cvd_norm[i]>cth and taker_delta[i]>0:out[i]=1
            elif body>k*rng and closes[i]<closes[i-1] and cvd_norm[i]<-cth and taker_delta[i]<0:out[i]=-1
    return out