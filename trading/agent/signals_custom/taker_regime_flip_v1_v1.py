def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['taker_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        td=sum(taker_delta[i-j] for j in range(1,lb+1))/lb
        if taker_delta[i]>thr*lb and td<0 and closes[i]>closes[i-1]:out[i]=1
        elif taker_delta[i]<-thr*lb and td>0 and closes[i]<closes[i-1]:out[i]=-1
    return out