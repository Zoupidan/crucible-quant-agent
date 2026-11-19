def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);mult=float(p['spike_mult']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        avg=sum(abs(taker_delta[j]) for j in range(i-lb,i))/lb
        if avg>0 and taker_delta[i]>avg*mult and closes[i]<closes[i-1]:out[i]=-1
        elif avg>0 and taker_delta[i]<-avg*mult and closes[i]>closes[i-1]:out[i]=1
    return out