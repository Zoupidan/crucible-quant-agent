def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);eps=float(p['eps']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        hi=i-lb;lo=i-lb
        for j in range(i-lb+1,i+1):
            if highs[j]>highs[hi]:hi=j
            if lows[j]<lows[lo]:lo=j
        if highs[i]>=highs[hi] and cvd_norm[i]<cvd_norm[hi]-eps:out[i]=-1
        elif lows[i]<=lows[lo] and cvd_norm[i]>cvd_norm[lo]+eps:out[i]=1
    return out