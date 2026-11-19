def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    N=int(p['N']); M=int(p['M'])
    out=[0]*len(closes); n=len(closes)
    for i in range(max(N,M)+1,n):
        hh=max(closes[i-k] for k in range(1,N+1)); ll=min(closes[i-k] for k in range(1,N+1))
        tk=sum(taker_delta[j] for j in range(i-M+1,i+1))
        if closes[i]>=hh and tk<0: out[i]=-1
        elif closes[i]<=ll and tk>0: out[i]=1
    return out