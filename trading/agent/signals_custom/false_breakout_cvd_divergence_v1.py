def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']); cvd_pct=float(p['cvd_pct']); out=[0]*len(closes)
    for i in range(lb,len(closes)):
        hh=max(highs[i-lb:i]); ll=min(lows[i-lb:i])
        if hh<=ll: continue
        cvd_acc=sum(cvd_norm[i-lb:i+1])
        if closes[i]>hh:
            if cvd_acc<cvd_pct: out[i]=-1
            else: out[i]=1
        elif closes[i]<ll:
            if cvd_acc>-cvd_pct: out[i]=1
            else: out[i]=-1
    return out