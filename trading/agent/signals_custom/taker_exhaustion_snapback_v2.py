def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);ratio=float(p['exhaustion_ratio']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        avg_vol=sum(volumes[i-lb:i])/lb
        if volumes[i]>avg_vol*ratio and taker_delta[i]>sum(taker_delta[i-lb:i])/lb*2:
            if highs[i]-lows[i]>0 and closes[i]==min(closes[i-lb:i+1]):
                out[i]=1
            elif highs[i]-lows[i]>0 and closes[i]==max(closes[i-lb:i+1]):
                out[i]=-1
    return out