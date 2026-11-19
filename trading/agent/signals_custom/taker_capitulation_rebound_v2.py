def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    k=int(p['lookback']);cap=float(p['cap_k']);out=[0]*len(closes)
    for i in range(k,len(closes)):
        s=sum(taker_delta[i-k:i]);r=sum(abs(t) for t in taker_delta[i-k:i])+1e-9
        if s<-cap*r and closes[i]>closes[i-1]:out[i]=1
        elif s>cap*r and closes[i]<closes[i-1]:out[i]=-1
    return out