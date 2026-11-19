def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['cvd_thr']);n=len(closes);out=[0]*n
    for i in range(lb+5,n):
        ph=max(highs[i-lb:i]);pl=min(lows[i-lb:i])
        cvd_now=cvd_norm[i] if abs(cvd_norm[i])<=0.15 else 0.15*(1 if cvd_norm[i]>0 else -1)
        if closes[i]<pl and closes[i]>closes[i-1] and cvd_now>thr:out[i]=1
        elif closes[i]>ph and closes[i]<closes[i-1] and cvd_now<-thr:out[i]=-1
    return out