def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);vm=float(p['vol_mult']);thr=float(p['delta_thr']);out=[0]*len(closes);n=len(closes);vs=0.0
    for i in range(n):
        vs+=volumes[i]
        if i>=lb:vs-=volumes[i-lb]
        if i<lb:continue
        vma=vs/lb
        if vma<=0 or volumes[i]<=0:continue
        dn=taker_delta[i]/volumes[i]
        if highs[i]>max(highs[i-lb:i]) and volumes[i]>vma*vm and dn>thr:out[i]=1
        elif lows[i]<min(lows[i-lb:i]) and volumes[i]>vma*vm and dn<-thr:out[i]=-1
    return out