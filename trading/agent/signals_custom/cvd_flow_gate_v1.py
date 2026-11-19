def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['cvd_lookback']);thr=float(p['cvd_threshold']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        cd=sum(taker_delta[i-lb:i])
        cv=cvd_norm[i]
        if abs(cd)>thr and abs(cv)>thr*0.5:
            if cd>0 and cv>0:out[i]=1
            elif cd<0 and cv<0:out[i]=-1
    return out