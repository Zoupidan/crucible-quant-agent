def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']); tm=float(p['delta_thresh']); out=[0]*len(closes)
    for i in range(lb,len(closes)):
        net=sum(taker_delta[j] for j in range(i-lb,i))
        va=sum(volumes[j] for j in range(i-lb,i))/lb
        if net>va*tm and closes[i]<closes[i-lb]: out[i]=1
        elif net<-va*tm and closes[i]>closes[i-lb]: out[i]=-1
    return out