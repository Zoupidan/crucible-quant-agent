def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=len(closes);lb=int(p['lb']);dt=int(p['dt']);ct=float(p['ct']);out=[0]*n
    td=[0]*n;cv=[0]*n
    for i in range(lb,n):
        s=0
        for j in range(i-dt+1,i+1):s+=taker_delta[j]
        td[i]=s/abs(sum(abs(taker_delta[j]) for j in range(i-dt+1,i+1))+1e-9)
        cv[i]=cvd_norm[i]
        if cv[i]>ct and td[i]>ct and closes[i]>closes[i-lb]:out[i]=1
        elif cv[i]<-ct and td[i]<-ct and closes[i]<closes[i-lb]:out[i]=-1
    return out