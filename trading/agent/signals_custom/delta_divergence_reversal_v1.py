def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);out=[0]*len(closes);n=len(closes);h=max(2,lb//2)
    for i in range(lb,n):
        d_now=sum(taker_delta[i-h:i]);d_prev=sum(taker_delta[i-lb:i-h])
        if lows[i]<min(lows[i-lb:i-1]) and closes[i]<closes[i-1] and d_now>d_prev and d_now>0:out[i]=1
        elif highs[i]>max(highs[i-lb:i-1]) and closes[i]>closes[i-1] and d_now<d_prev and d_now<0:out[i]=-1
    return out