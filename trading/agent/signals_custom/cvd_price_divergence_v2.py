def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['div_threshold']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        pc=(closes[i]-closes[i-lb])/closes[i-lb]
        cc=cvd_norm[i]-cvd_norm[i-lb]
        if pc>thr and cc<-thr:out[i]=-1
        elif pc<-thr and cc>thr:out[i]=1
    return out