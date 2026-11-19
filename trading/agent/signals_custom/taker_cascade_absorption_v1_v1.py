def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lb']);at=int(p['at']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        s=sum(taker_delta[i-lb:i])/lb
        if abs(s)<1e-9:continue
        r=abs(s)/abs(sum(taker_delta[i-lb:i-lb+1]or 1))
        if r>at and cvd_norm[i]*s<0:out[i]=1 if s<0 else -1
    return out