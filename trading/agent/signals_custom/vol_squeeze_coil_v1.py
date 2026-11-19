def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    sb=int(p['short']);lb=int(p['long']);ct=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        sr=max(highs[i-sb:i])-min(lows[i-sb:i]);lr=max(highs[i-lb:i])-min(lows[i-lb:i])
        if lr>0 and sr/lr<0.4 and closes[i]>closes[i-1] and cvd_norm[i]>ct:out[i]=1
        elif lr>0 and sr/lr<0.4 and closes[i]<closes[i-1] and cvd_norm[i]<-ct:out[i]=-1
    return out