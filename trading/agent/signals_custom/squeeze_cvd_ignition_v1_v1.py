def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    sb=int(p['short']); lb=int(p['long']); sq=float(p['squeeze']); ct=float(p['cvd_thr']); out=[0]*len(closes)
    for i in range(lb,len(closes)):
        srange=max(highs[i-sb:i+1])-min(lows[i-sb:i+1])
        lrange=max(highs[i-lb:i+1])-min(lows[i-lb:i+1])
        if lrange>0 and srange<lrange*sq:
            if closes[i]>max(highs[i-sb:i]) and cvd_norm[i]>cvd_norm[i-lb]+ct: out[i]=1
            elif closes[i]<min(lows[i-sb:i]) and cvd_norm[i]<cvd_norm[i-lb]-ct: out[i]=-1
    return out