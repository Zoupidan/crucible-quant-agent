def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);k=float(p['thrust']);cthr=float(p['cvd_thr'])
    out=[0]*len(closes)
    for i in range(lb,len(closes)):
        ch=(closes[i]-closes[i-lb])/closes[i-lb]
        td=sum(taker_delta[i-lb:i+1]);cv=sum(cvd_norm[i-lb:i+1])
        if ch>k and td>0 and cv>cthr:out[i]=1
        elif ch<-k and td<0 and cv<-cthr:out[i]=-1
    return out