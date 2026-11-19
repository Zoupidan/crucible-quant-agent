def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']); thr=float(p['taker_thr']); cvd_thr=float(p['cvd_thr']); out=[0]*len(closes)
    td=[0.0]*len(closes)
    for i in range(1,len(taker_delta)):
        td[i]=td[i-1]*0.9+taker_delta[i]
    for i in range(lb,len(closes)):
        if closes[i]>max(closes[i-lb:i]) and td[i]>thr and cvd_norm[i]>cvd_thr:
            out[i]=1
        elif closes[i]<min(closes[i-lb:i]) and td[i]<-thr and cvd_norm[i]<-cvd_thr:
            out[i]=-1
    return out