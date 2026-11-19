def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);bb_std=float(p['bb_std']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        avg=sum(closes[i-lb:i])/lb
        std=sum((c-avg)**2 for c in closes[i-lb:i])/lb
        dev=(std**0.5)/avg
        if dev<bb_std and closes[i]>closes[i-1]*1.005:
            out[i]=1
        elif dev<bb_std and closes[i]<closes[i-1]*0.995:
            out[i]=-1
    return out