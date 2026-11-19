def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);vt=float(p['vol_mult']);ct=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        vma=sum(volumes[i-lb:i])/lb
        if volumes[i]>vma*vt:
            if closes[i]>max(closes[i-lb:i-1]) and cvd_norm[i]>ct:out[i]=1
            elif closes[i]<min(closes[i-lb:i-1]) and cvd_norm[i]<-ct:out[i]=-1
    return out