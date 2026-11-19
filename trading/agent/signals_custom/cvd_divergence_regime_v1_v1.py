def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        px_min=min(closes[i-lb:i+1]);px_max=max(closes[i-lb:i+1])
        if closes[i]<closes[i-lb] and cvd_norm[i]>0.02 and px_min==min(closes[i-lb:i+1]):out[i]=1
        elif closes[i]>closes[i-lb] and cvd_norm[i]<-0.02 and px_max==max(closes[i-lb:i+1]):out[i]=-1
    return out