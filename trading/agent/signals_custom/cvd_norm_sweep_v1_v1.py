def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=len(closes);out=[0]*n;lb=int(p['lb']);ext=float(p['ext'])
    for i in range(lb,n):
        w=max(highs[i-lb:i+1])-min(highs[i-lb:i+1])
        if w<=0:continue
        r=(closes[i]-lows[i])/w
        if r<ext and cvd_norm[i]>0.5*abs(min(cvd_norm[i-lb:i+1])):out[i]=1
        elif r>1-ext and cvd_norm[i]<-0.5*abs(max(cvd_norm[i-lb:i+1])):out[i]=-1
    return out