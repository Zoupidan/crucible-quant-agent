def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);tx=float(p['taker_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        td=sum(taker_delta[i-lb:i+1]);cn=sum(cvd_norm[i-lb:i+1])
        if td<-tx and cn>0.01 and closes[i]<min(closes[i-lb:i]):out[i]=1
        elif td>tx and cn<-0.01 and closes[i]>max(closes[i-lb:i]):out[i]=-1
    return out