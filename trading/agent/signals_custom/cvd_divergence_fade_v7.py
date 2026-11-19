def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['div_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        seg=closes[i-lb:i+1]
        hi=seg.index(max(seg));lo=seg.index(min(seg))
        ph=max(seg);pl=min(seg)
        if closes[i]>=ph*0.999 and cvd_norm[i]<cvd_norm[i-lb+hi]-thr:out[i]=-1
        elif closes[i]<=pl*1.001 and cvd_norm[i]>cvd_norm[i-lb+lo]+thr:out[i]=1
    return out