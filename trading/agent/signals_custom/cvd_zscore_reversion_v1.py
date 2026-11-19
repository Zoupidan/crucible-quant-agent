def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);z=float(p['z']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        seg=cvd_norm[max(0,i-lb):i+1];n=len(seg);m=sum(seg)/n
        var=sum((x-m)*(x-m) for x in seg)/n
        if var<=0:continue
        zs=(cvd_norm[i]-m)/var**0.5
        if zs<-z and closes[i]<closes[i-lb]:out[i]=1
        elif zs>z and closes[i]>closes[i-lb]:out[i]=-1
    return out