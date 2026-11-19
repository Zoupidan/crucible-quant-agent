def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);vt=float(p['vol_mult']);td=float(p['taker_thr'])
    out=[0]*len(closes)
    for i in range(lb,len(closes)):
        win=volumes[i-lb:i+1];vavg=sum(win)/len(win)
        if volumes[i]>vavg*vt and taker_delta[i]>td*vavg and closes[i]>max(highs[i-lb:i]):out[i]=1
        elif volumes[i]>vavg*vt and taker_delta[i]<-td*vavg and closes[i]<min(lows[i-lb:i]):out[i]=-1
    return out