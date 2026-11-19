def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lb']);thr=float(p['taker_thr'])
    out=[0]*len(closes)
    for i in range(lb,len(closes)):
        avg=sum(abs(taker_delta[j]) for j in range(i-lb,i))/lb
        if avg>0 and abs(taker_delta[i])>avg*thr:
            if taker_delta[i]>0 and cvd_norm[i]>0.01:out[i]=1
            elif taker_delta[i]<0 and cvd_norm[i]<-0.01:out[i]=-1
    return out