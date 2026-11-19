def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        pHi=max(closes[i-lb:i+1]);pLo=min(closes[i-lb:i+1])
        if closes[i]<=pLo*1.003 and cvd_norm[i]>thr:out[i]=1
        elif closes[i]>=pHi*0.997 and cvd_norm[i]<-thr:out[i]=-1
    return out