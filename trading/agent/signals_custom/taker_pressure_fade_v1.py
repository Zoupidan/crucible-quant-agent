def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']);tf=float(p['taker_frac']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        sub=taker_delta[i-lb:i];pos=sum(1 for x in sub if x>0)
        if pos==0 and taker_delta[i]>tf*volumes[i] and closes[i]>closes[i-1]:out[i]=-1
        elif pos==lb and taker_delta[i]<-tf*volumes[i] and closes[i]<closes[i-1]:out[i]=1
    return out