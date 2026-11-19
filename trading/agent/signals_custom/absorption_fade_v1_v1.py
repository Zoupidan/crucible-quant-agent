def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); tm=float(p['delta_mult']); out=[0]*len(closes)
    for i in range(lb,len(closes)):
        va=sum(volumes[j] for j in range(i-lb,i))/lb
        if taker_delta[i]>va*tm and closes[i]<closes[i-1] and cvd_norm[i]<0: out[i]=-1
        elif taker_delta[i]<-va*tm and closes[i]>closes[i-1] and cvd_norm[i]>0: out[i]=1
    return out