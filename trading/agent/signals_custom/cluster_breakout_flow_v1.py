def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);br=float(p['break_ratio']);vr=float(p['vol_ratio']);cvd=float(p['cvd_min'])
    out=[0]*len(closes)
    for i in range(lb+5,len(closes)):
        cl=max(highs[i-lb:i]);sl=min(lows[i-lb:i])
        rng=cl-sl
        if rng<=0:continue
        cl5=max(highs[i-5:i]);sl5=min(lows[i-5:i])
        cr=cl5-sl5
        if cr/rng<0.35:
            dvf=0.0;dvt=0.0
            for j in range(i-lb+1,i+1):
                hi=highs[j]-lows[j];dvt+=volumes[j]
                if hi>0:
                    if closes[j]>lows[j]+hi/2:dvf+=volumes[j]
                    elif closes[j]<highs[j]-hi/2:dvf-=volumes[j]
            dr=dvf/dvt if dvt>0 else 0.0
            va=sum(volumes[i-lb+1:i+1])/lb
            if closes[i]>cl+rng*br and dr>cvd and volumes[i]>va*vr:out[i]=1
            elif closes[i]<sl-rng*br and dr<-cvd and volumes[i]>va*vr:out[i]=-1
    return out