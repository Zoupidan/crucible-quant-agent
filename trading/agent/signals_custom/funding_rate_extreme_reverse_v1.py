def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);extreme=float(p['extreme']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        if cvd_norm[i]>extreme and closes[i]<closes[i-1]:out[i]=-1
        elif cvd_norm[i]<-extreme and closes[i]>closes[i-1]:out[i]=1
    return out