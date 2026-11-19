def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);ct=float(p['cvd_thr']);cmp=float(p['compress'])
    out=[0]*len(closes)
    for i in range(2*lb,len(closes)):
        r1=max(highs[i-lb:i])-min(lows[i-lb:i])
        r0=max(highs[i-2*lb:i-lb])-min(lows[i-2*lb:i-lb])
        if r0>0 and r1<r0*cmp:
            if closes[i]>max(highs[i-lb:i]) and cvd_norm[i]>ct: out[i]=1
            elif closes[i]<min(lows[i-lb:i]) and cvd_norm[i]<-ct: out[i]=-1
    return out