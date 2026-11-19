def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lb']);cv_thr=float(p['cv_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        cvd=cvd_norm[i]
        chg=sum(taker_delta[i-lb+1:i+1])
        if closes[i]>max(closes[i-lb:i]) and cvd<-cv_thr and chg>0:out[i]=-1
        if closes[i]<min(closes[i-lb:i]) and cvd>cv_thr and chg<0:out[i]=1
    return out