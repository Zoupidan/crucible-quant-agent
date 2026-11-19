def signal(closes, highs, lows, volumes, taker_delta, cvd_norm, p):
    lb=int(p['lookback']);pr=float(p['press_ratio']);fr=float(p['flip_ratio']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        bp=0;sp=0
        for d in taker_delta[i-lb:i]:
            if d>0:bp+=1
            elif d<0:sp+=1
        if bp>=lb*pr and taker_delta[i]<-abs(taker_delta[i-1])*fr:out[i]=-1
        if sp>=lb*pr and taker_delta[i]>abs(taker_delta[i-1])*fr:out[i]=1
    return out