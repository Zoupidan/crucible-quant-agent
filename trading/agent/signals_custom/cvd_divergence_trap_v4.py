def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['div_thr']);n=len(closes);out=[0]*n
    for i in range(lb+2,n):
        ph=max(closes[i-lb-2:i-1]);pl=min(closes[i-lb-2:i-1])
        if ph>pl:
            s=sum(taker_delta[i-lb:i]);a=s/lb
            if closes[i]>=ph*0.998 and a<-thr*0.5 and cvd_norm[i]<-thr:out[i]=-1
            elif closes[i]<=pl*1.002 and a>thr*0.5 and cvd_norm[i]>thr:out[i]=1
    return out