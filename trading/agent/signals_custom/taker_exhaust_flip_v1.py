def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        if closes[i]<min(closes[i-lb:i-1]) and taker_delta[i]>0>=taker_delta[i-1]:out[i]=1
        elif closes[i]>max(closes[i-lb:i-1]) and taker_delta[i]<0<=taker_delta[i-1]:out[i]=-1
    return out