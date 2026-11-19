def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);k=float(p['div_thresh']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        ch=max(closes[i-lb:i]);cl=min(closes[i-lb:i])
        if closes[i]>ch and cvd_norm[i]<max(cvd_norm[i-lb:i])-k:out[i]=-1
        if closes[i]<cl and cvd_norm[i]>min(cvd_norm[i-lb:i])+k:out[i]=1
    return out