def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lb']);imp=float(p['impulse']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        bp=sum(cvd_norm[i-lb+1:i+1])/lb
        vol_chg=volumes[i]/volumes[i-lb]-1
        if vol_chg>0.5 and bp>imp and taker_delta[i]>0:out[i]=1
        if vol_chg>0.5 and bp<-imp and taker_delta[i]<0:out[i]=-1
    return out