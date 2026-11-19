def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        td=taker_delta[i-lb:i]
        s=sum(td[:-1])
        if s<0 and taker_delta[i]>abs(s)*p['flip_ratio'] and closes[i]>closes[i-1]:
            out[i]=1
        elif s>0 and taker_delta[i]<-abs(s)*p['flip_ratio'] and closes[i]<closes[i-1]:
            out[i]=-1
    return out