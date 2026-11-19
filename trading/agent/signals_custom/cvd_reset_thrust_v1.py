def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);th=float(p['cvd_thr']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        win=cvd_norm[i-lb:i];mn=min(win);mx=max(win)
        if mn<-th and cvd_norm[i]>-th*0.5:
            lowr=min(lows[i-lb:i])
            if lows[i]<=lowr*1.002 and closes[i]>lowr:out[i]=1
        elif mx>th and cvd_norm[i]<th*0.5:
            highr=max(highs[i-lb:i])
            if highs[i]>=highr*0.998 and closes[i]<highr:out[i]=-1
    return out