def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);vt=float(p['vol_mult']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        vma=sum(volumes[i-lb:i])/lb
        if volumes[i]>vma*vt:
            if taker_delta[i]>0 and closes[i]>=closes[i-1]:out[i]=1
            elif taker_delta[i]<0 and closes[i]<=closes[i-1]:out[i]=-1
    return out