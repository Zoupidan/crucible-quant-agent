def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['div_thresh']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        seg=highs[i-lb:i];hi_idx=i-lb+seg.index(max(seg))
        segl=lows[i-lb:i];lo_idx=i-lb+segl.index(min(segl))
        if highs[i]>highs[hi_idx] and cvd_norm[i]<cvd_norm[hi_idx]-thr:out[i]=-1
        elif lows[i]<lows[lo_idx] and cvd_norm[i]>cvd_norm[lo_idx]+thr:out[i]=1
    return out