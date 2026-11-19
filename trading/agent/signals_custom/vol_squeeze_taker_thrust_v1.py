def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p['len']); sq=float(p['squeeze']); dt=float(p['delta_th']); vm=float(p['vol_mult'])
    out=[0]*len(closes)
    for i in range(n+1,len(closes)):
        m=sum(closes[i-n:i])/n; s=(sum((c-m)**2 for c in closes[i-n:i])/n)**0.5
        if s<=0: continue
        bw=2*s/m
        mp=sum(closes[i-n-1:i-1])/n; sp=(sum((c-mp)**2 for c in closes[i-n-1:i-1])/n)**0.5
        bwp=2*sp/mp if mp>0 else 9
        vma=sum(volumes[i-n:i])/n
        if bwp<sq and bw>=sq and volumes[i]>vma*vm:
            if taker_delta[i]>dt: out[i]=1
            elif taker_delta[i]<-dt: out[i]=-1
    return out