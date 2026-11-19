def signal(closes,highs,lows,volumes,p):
    lb=int(p['lookback']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        ph=max(highs[i-lb:i]);pl=min(lows[i-lb:i])
        if highs[i]>ph and closes[i]<ph:out[i]=-1
        elif lows[i]<pl and closes[i]>pl:out[i]=1
    return out