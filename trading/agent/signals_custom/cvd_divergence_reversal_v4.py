def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);tol=float(p['pivot_tol']);thr=float(p['div_thr'])
    out=[0]*len(closes)
    for i in range(lb,len(closes)):
        lo0=i-lb;minl=lows[lo0];mj=lo0
        for x in range(lo0,i):
            if lows[x]<minl:minl=lows[x];mj=x
        if lows[i]<minl*(1-tol) and cvd_norm[i]>cvd_norm[mj]+thr:out[i]=1
        maxh=highs[lo0];mk=lo0
        for x in range(lo0,i):
            if highs[x]>maxh:maxh=highs[x];mk=x
        if highs[i]>maxh*(1+tol) and cvd_norm[i]<cvd_norm[mk]-thr:out[i]=-1
    return out