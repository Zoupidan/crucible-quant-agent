def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    n=int(p.get('n',48));ft=float(p.get('ft',1.5));bt=float(p.get('bt',0.98))
    out=[0]*len(closes)
    for i in range(n,len(closes)):
        if cvd_norm[i]>0.10 and abs(taker_delta[i])>abs(taker_delta[i-n])*ft:
            if closes[i]<min(closes[i-n:i])*bt:out[i]=1
        elif cvd_norm[i]<-0.10 and abs(taker_delta[i])>abs(taker_delta[i-n])*ft:
            if closes[i]>max(closes[i-n:i])*bt:out[i]=-1
    return out