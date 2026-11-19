def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['vol_look']);m=float(p['mult']);out=[0]*len(closes)
    for i in range(n,len(closes)):
        vavg=sum(volumes[i-n:i])/n
        if volumes[i]>vavg*m:
            if highs[i]>=max(highs[i-n:i+1]) and taker_delta[i]<0:out[i]=-1
            elif lows[i]<=min(lows[i-n:i+1]) and taker_delta[i]>0:out[i]=1
    return out