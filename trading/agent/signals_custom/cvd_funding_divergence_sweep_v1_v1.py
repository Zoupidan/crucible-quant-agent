def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    fp=float(p['fp']);lb=int(p['lb']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        if (cvd_norm[i]>fp and cvd_norm[i-lb]<-fp) or (cvd_norm[i]<-fp and cvd_norm[i-lb]>fp):
            out[i]=1 if closes[i]>closes[i-1] else -1
    return out