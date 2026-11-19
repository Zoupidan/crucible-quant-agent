def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['swing_thr']);cf=int(p['confirm_bars']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        sl=min(lows[i-lb:i]);sh=max(highs[i-lb:i])
        if lows[i]<sl and closes[i]>sl and closes[i]>closes[i-1]:
            avg_t=sum(abs(taker_delta[j]) for j in range(i-cf,i))/max(cf,1)
            if avg_t>0 and taker_delta[i]>avg_t*thr:out[i]=1
        elif highs[i]>sh and closes[i]<sh and closes[i]<closes[i-1]:
            avg_t=sum(abs(taker_delta[j]) for j in range(i-cf,i))/max(cf,1)
            if avg_t>0 and taker_delta[i]<-avg_t*thr:out[i]=-1
    return out