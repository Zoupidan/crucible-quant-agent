def signal(closes,highs,lows,volumes,p):
    intv=int(p['open_bars']);th=float(p['vol_ratio']);out=[0]*len(closes)
    for i in range(intv+20,len(closes)):
        if volumes[i-intv]<=0:continue
        vr=volumes[i]/volumes[i-intv]
        rngi=highs[i]-lows[i]
        rng_ref=highs[i-intv]-lows[i-intv]
        if rng_ref<=0:continue
        if vr>=th and rngi>rng_ref*1.5:
            mid_ref=(highs[i-intv]+lows[i-intv])/2
            if closes[i]>mid_ref:out[i]=1
            elif closes[i]<mid_ref:out[i]=-1
    return out