def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lb']);out=[0]*len(closes);ds=0.0
    for i in range(lb,len(closes)):
        ds+=taker_delta[i-1]
        if i-lb-1>=0:ds-=taker_delta[i-lb-1]
        hi=max(closes[i-lb:i]);lo=min(closes[i-lb:i])
        if closes[i]>hi and ds<0:out[i]=-1
        elif closes[i]<lo and ds>0:out[i]=1
    return out