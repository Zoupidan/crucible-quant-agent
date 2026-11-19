def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);sq=float(p['sq_ratio']);cthr=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(2*lb,len(closes)):
        a=sum(closes[i-lb:i])/lb;sa=(sum((closes[j]-a)**2 for j in range(i-lb,i))/lb)**0.5
        b=sum(closes[i-2*lb:i-lb])/lb;sb=(sum((closes[j]-b)**2 for j in range(i-2*lb,i-lb))/lb)**0.5
        if sb>0 and sa<sq*sb:
            if closes[i]>max(closes[i-lb:i]) and cvd_norm[i]>cthr:out[i]=1
            elif closes[i]<min(closes[i-lb:i]) and cvd_norm[i]<-cthr:out[i]=-1
    return out