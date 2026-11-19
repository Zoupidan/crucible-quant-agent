def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);thr=float(p['vol_spike']);rtp=float(p['reversal_tp_ratio']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        h=max(highs[i-lb:i]);lo=min(lows[i-lb:i])
        if h<=lo:continue
        rng=h-lo;vsum=sum(volumes[i-lb:i]);vavg=vsum/lb
        if vavg<=0:continue
        vr=volumes[i]/vavg
        if vr>=thr:
            if rng>0:
                up_pct=(closes[i]-lo)/rng;dn_pct=(h-closes[i])/rng
                if up_pct>=0.85 and dn_pct<(1-up_pct)*rtp:out[i]=-1
                elif dn_pct>=0.85 and up_pct<(1-dn_pct)*rtp:out[i]=1
    return out