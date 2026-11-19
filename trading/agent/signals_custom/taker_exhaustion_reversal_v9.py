def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    N=int(p['lookback']); zt=float(p['z_thr']); vm=float(p['vol_mult'])
    out=[0]*len(closes)
    for i in range(N,len(closes)):
        d=sum(taker_delta[i-N+1:i+1]); m=d/N
        var=sum((taker_delta[j]-m)**2 for j in range(i-N+1,i+1))/N; s=var**0.5
        z=(taker_delta[i]-m)/s if s>0 else 0; vma=sum(volumes[i-N+1:i+1])/N
        if volumes[i]>vma*vm and z>zt and closes[i]<closes[i-1]:
            out[i]=-1
        elif volumes[i]>vma*vm and z<-zt and closes[i]>closes[i-1]:
            out[i]=1
    return out