def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);wr=float(p['wick_ratio']);td=float(p['taker_thr'])
    out=[0]*len(closes)
    for i in range(lb,len(closes)):
        win=volumes[max(0,i-lb):i+1];vavg=sum(win)/len(win)
        lo=min(lows[i-lb:i+1]);hi=max(highs[i-lb:i+1])
        body=abs(closes[i]-closes[i-1])+1e-9
        upw=highs[i]-max(closes[i],closes[i-1]);dnw=min(closes[i],closes[i-1])-lows[i]
        if lows[i]<=lo*0.999 and dnw>body*wr and taker_delta[i]>td*vavg:out[i]=1
        elif highs[i]>=hi*1.001 and upw>body*wr and taker_delta[i]<-td*vavg:out[i]=-1
    return out