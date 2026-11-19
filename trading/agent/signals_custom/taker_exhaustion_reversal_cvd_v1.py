def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    w=int(p['window']);ct=float(p['cvd_thr'])
    n=len(closes);out=[0]*n
    for i in range(w,n):
        if closes[i]>closes[i-w] and taker_delta[i]<0 and taker_delta[i-1]<0 and cvd_norm[i]<-ct and closes[i]>=max(highs[i-w:i]):out[i]=-1
        elif closes[i]<closes[i-w] and taker_delta[i]>0 and taker_delta[i-1]>0 and cvd_norm[i]>ct and closes[i]<=min(lows[i-w:i]):out[i]=1
    return out