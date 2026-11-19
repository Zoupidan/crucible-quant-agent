def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lb']);th=float(p['thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        d=sum(taker_delta[i-lb+1:i+1])/lb
        if closes[i]>max(closes[i-lb:i]) and d<-th:out[i]=-1
        elif closes[i]<min(closes[i-lb:i]) and d>th:out[i]=1
    return out