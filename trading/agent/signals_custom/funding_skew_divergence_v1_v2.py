def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lb']);pct=float(p['pct']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        h=max(highs[i-lb:i+1]);l=min(lows[i-lb:i+1])
        rng=h-l
        if rng<=0:continue
        pos=(closes[i]-l)/rng
        net=sum(taker_delta[i-lb:i+1])/lb
        cv=cvd_norm[i]
        if pos>0.7 and net>0 and cv<pct*0.02:out[i]=1
        elif pos<0.3 and net<0 and cv<-pct*0.02:out[i]=-1
    return out