def signal(closes,highs,lows,volumes,p):
    n=len(closes);lb=int(p['lookback']);thr=float(p['div_threshold']);out=[0]*n
    cvd=[0.0]*n
    for i in range(1,n):
        delta=volumes[i]*(closes[i]-closes[i-1])/(abs(closes[i]-closes[i-1])+1e-9)
        cvd[i]=cvd[i-1]+delta
    for i in range(lb+1,n):
        price_hi=max(closes[i-lb:i+1]);price_lo=min(closes[i-lb:i+1])
        cvd_hi=max(cvd[i-lb:i+1]);cvd_lo=min(cvd[i-lb:i+1])
        if price_hi==price_lo or cvd_hi==cvd_lo:continue
        p_pct=(closes[i]-price_lo)/(price_hi-price_lo)
        c_pct=(cvd[i]-cvd_lo)/(cvd_hi-cvd_lo)
        if p_pct>0.9 and c_pct<0.5 and cvd[i]<cvd[i-lb]*thr:out[i]=-1
        elif p_pct<0.1 and c_pct>0.5 and cvd[i]>cvd[i-lb]*(2-thr):out[i]=1
    return out