def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);vol_ratio=float(p['vol_ratio']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        vol_ma=sum(volumes[i-lb:i])/lb
        if volumes[i]<vol_ma*vol_ratio and abs(taker_delta[i])<abs(sum(taker_delta[i-lb:i])/lb):
            if closes[i]>closes[i-1]:out[i]=1
            else:out[i]=-1
    return out