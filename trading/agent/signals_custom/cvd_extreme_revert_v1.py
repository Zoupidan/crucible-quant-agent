def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);cth=float(p['cvd_thr']);wr=float(p['wick_ratio'])
    out=[0]*len(closes)
    for i in range(lb,len(closes)):
        body=highs[i]-lows[i]+1e-9
        upw=highs[i]-max(closes[i],closes[i-1]);dnw=min(closes[i],closes[i-1])-lows[i]
        if cvd_norm[i]>cth and dnw>body*wr:out[i]=-1
        elif cvd_norm[i]<-cth and upw>body*wr:out[i]=1
    return out