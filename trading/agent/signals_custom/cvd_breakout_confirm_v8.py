def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    w=int(p['window']);k=float(p['k']);ct=float(p['cvd_thr'])
    n=len(closes);out=[0]*n;sc=0.0;sc2=0.0
    for i in range(n):
        sc+=closes[i];sc2+=closes[i]*closes[i]
        if i>=w:sc-=closes[i-w];sc2-=closes[i-w]*closes[i-w]
        if i<w:continue
        m=sc/w;sd=max(0.0,sc2/w-m*m)**0.5
        if sd<=0:continue
        ch=(closes[i]-closes[i-1])/m
        if ch>k*sd/m and cvd_norm[i]>ct:out[i]=1
        elif ch<-k*sd/m and cvd_norm[i]<-ct:out[i]=-1
    return out