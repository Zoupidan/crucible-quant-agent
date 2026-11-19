def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        ph=max(highs[i-lb:i]);pl=min(lows[i-lb:i])
        ch=sum(cvd_norm[i-lb:i])/lb
        if closes[i]>ph and cvd_norm[i]>ch and taker_delta[i]>0:out[i]=1
        elif closes[i]<pl and cvd_norm[i]<ch and taker_delta[i]<0:out[i]=-1
    return out