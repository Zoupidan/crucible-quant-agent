def signal(closes,highs,lows,volumes,taker_delta,cvd_norm,p):
    lb=int(p['lookback']);thr=float(p['taker_threshold']);wick_wr=float(p['wick_ratio']);out=[0]*len(closes)
    for i in range(lb,len(closes)):
        body=max(highs[i]-lows[i],1e-12)
        wick_up=max(highs[i]-closes[i],closes[i]-lows[i])
        if wick_up/body<wick_wr:continue
        avg_td=sum(abs(taker_delta[j]) for j in range(i-lb,i+1))/lb
        if avg_td<=0:continue
        ratio=taker_delta[i]/avg_td
        if ratio<-thr and closes[i]>closes[i-1]:out[i]=1
        elif ratio>thr and closes[i]<closes[i-1]:out[i]=-1
    return out