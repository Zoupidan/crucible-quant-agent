def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);sq=float(p['squeeze']);lr=lb*3;out=[0]*len(closes)
    for i in range(lr,len(closes)):
        srange=max(highs[i-lb:i])-min(lows[i-lb:i])
        lrange=max(highs[i-lr:i])-min(lows[i-lr:i])
        if srange<=0 or srange>lrange*sq:continue
        if closes[i]>max(highs[i-lb:i]) and cvd_norm[i]>0:out[i]=1
        elif closes[i]<min(lows[i-lb:i]) and cvd_norm[i]<0:out[i]=-1
    return out