def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']); sq=float(p['squeeze_ratio']); ct=float(p['cvd_thr']); out=[0]*len(closes)
    n=len(closes)
    for i in range(2*lb,n):
        rn=max(highs[i-lb:i])-min(lows[i-lb:i])
        rp=max(highs[i-2*lb:i-lb])-min(lows[i-2*lb:i-lb])
        if rp>0 and rn<rp*sq:
            if highs[i]>max(highs[i-lb:i-1]) and cvd_norm[i]>ct: out[i]=1
            elif lows[i]<min(lows[i-lb:i-1]) and cvd_norm[i]<-ct: out[i]=-1
    return out