def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);mult=float(p['mult']);ct=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        base=sum(abs(closes[j]-closes[j-1]) for j in range(i-lb+1,i+1))/lb
        move=abs(closes[i]-closes[i-1])
        if base<=0:continue
        cvd=cvd_norm[i]
        if move>base*mult and closes[i]>closes[i-1] and cvd>ct:out[i]=1
        elif move>base*mult and closes[i]<closes[i-1] and cvd<-ct:out[i]=-1
    return out