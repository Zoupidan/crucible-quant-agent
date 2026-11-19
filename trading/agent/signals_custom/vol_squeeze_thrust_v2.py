def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); sq=float(p['squeeze_ratio']); thr=float(p['cvd_thr']); out=[0]*len(closes)
    for i in range(2*lb, len(closes)):
        rvol=max(highs[i-lb:i+1])-min(lows[i-lb:i+1])
        pvol=max(highs[i-2*lb:i-lb+1])-min(lows[i-2*lb:i-lb+1])
        if pvol<=0 or rvol>pvol*sq: continue
        up=closes[i]>max(highs[i-lb:i]); dn=closes[i]<min(lows[i-lb:i])
        if up and cvd_norm[i]>thr: out[i]=1
        elif dn and cvd_norm[i]<-thr: out[i]=-1
    return out