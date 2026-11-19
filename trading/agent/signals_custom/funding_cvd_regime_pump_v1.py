def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p.get('n',20));ft=float(p.get('ft',0.015));ct=float(p.get('ct',0.1))
    out=[0]*len(closes)
    for i in range(n,len(closes)):
        chg=(closes[i]-closes[i-n])/closes[i-n]
        if chg>ft and cvd_norm[i]>ct and taker_delta[i]>0.3*abs(volumes[i]):out[i]=1
        elif chg<-ft*0.7 and cvd_norm[i]<-ct and taker_delta[i]<-0.3*abs(volumes[i]):out[i]=-1
    return out