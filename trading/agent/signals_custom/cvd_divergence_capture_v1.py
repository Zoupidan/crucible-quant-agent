def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']); thr=float(p['div_threshold']); out=[0]*len(closes)
    for i in range(lb,len(closes)):
        ph=max(highs[i-lb:i]); ch=closes[i]
        if ch>ph*0.998:
            avg_cv=sum(cvd_norm[i-lb:i])/lb
            if avg_cv<thr: out[i]=-1
        pl=min(closes[i-lb:i]); cl=closes[i]
        if cl<pl*1.002:
            avg_cv=sum(cvd_norm[i-lb:i])/lb
            if avg_cv>-thr: out[i]=1
    return out