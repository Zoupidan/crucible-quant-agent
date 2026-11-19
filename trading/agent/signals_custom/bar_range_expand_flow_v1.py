def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);k=float(p['expand']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        rng=highs[i]-lows[i];avr=sum(highs[j]-lows[j] for j in range(i-lb,i))/lb
        if rng>k*avr and taker_delta[i]>0 and closes[i]>closes[i-1]:out[i]=1
        elif rng>k*avr and taker_delta[i]<0 and closes[i]<closes[i-1]:out[i]=-1
    return out